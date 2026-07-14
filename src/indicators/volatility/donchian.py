"""Donchian Channel volatility indicator implementation."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..result import IndicatorResult
from .base import BaseVolatilityIndicator, OHLCSeries


@dataclass(frozen=True, slots=True)
class DonchianChannelResult(IndicatorResult):
    """Contain Donchian upper, lower, middle, and absolute-width values."""

    upper_channel: float | tuple[float, ...] = 0.0
    lower_channel: float | tuple[float, ...] = 0.0
    middle_channel: float | tuple[float, ...] = 0.0
    channel_width: float | tuple[float, ...] = 0.0


class DonchianChannel(BaseVolatilityIndicator[DonchianChannelResult]):
    """Calculate highest-high and lowest-low channels over a rolling period.

    Args:
        period: Number of OHLC bars included in each channel window.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
        metadata: Optional metadata override for specialised registrations.
    """

    def __init__(
        self,
        period: int = 20,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[DonchianChannelResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize bounded monotonic deques for streaming extrema."""
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="dc",
                    display_name="Donchian Channel",
                    category=IndicatorCategory.VOLATILITY,
                    description="Rolling highest-high and lowest-low price channel.",
                    tags=("breakout", "channel", "donchian", "volatility"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._maxima: deque[tuple[int, float]] = deque()
        self._minima: deque[tuple[int, float]] = deque()
        self._stream_count = 0

    @property
    def stream_channel(self) -> DonchianChannelResult | None:
        """Return the latest streaming Donchian result, if available."""
        result = self.last_result
        return result if isinstance(result, DonchianChannelResult) else None

    def update_bar(
        self,
        high: float,
        low: float,
        close: float,
        *,
        use_cache: bool = True,
    ) -> DonchianChannelResult:
        """Update channel extrema from one OHLC observation in amortized O(1).

        Args:
            high: Current bar's high price.
            low: Current bar's low price.
            close: Current bar's closing price.
            use_cache: Whether to store the completed result in the cache.

        Returns:
            The latest scalar channel after warmup completes.

        Raises:
            NotEnoughBarsError: If the stream has not reached warmup length.
        """
        self.initialize()
        bar = self._validate_bar((high, low, close))
        index = self._stream_count
        self._stream_count += 1
        self._append_extrema(index, bar[0], bar[1])
        self._bar_stream.append(bar)
        if len(self._bar_stream) > self.period:
            self._bar_stream.popleft()

        if self._stream_count < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self.required_bars} "
                f"streaming bars; received {self._stream_count}."
            )
        upper = self._maxima[0][1]
        lower = self._minima[0][1]
        result = self._channel_result(upper, lower, self._stream_count)
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            cache_key = (
                f"{self._cache_key(tuple(self._bar_stream))}:{self._stream_count}"
            )
            self.cache.put(cache_key, result)
        self.on_stream_update(bar, result)
        return result

    def on_reset(self) -> None:
        """Clear bounded extrema state during the reset lifecycle hook."""
        super().on_reset()
        self._maxima.clear()
        self._minima.clear()
        self._stream_count = 0

    def _calculate(self, data: OHLCSeries) -> DonchianChannelResult:
        """Calculate complete channel series with monotonic sliding extrema."""
        maxima: deque[tuple[int, float]] = deque()
        minima: deque[tuple[int, float]] = deque()
        upper_values: list[float] = []
        lower_values: list[float] = []

        for index, (high, low, _) in enumerate(data):
            self._append_to_extrema(maxima, minima, index, high, low)
            if index >= self.period - 1:
                self._discard_expired(maxima, minima, index)
                upper_values.append(maxima[0][1])
                lower_values.append(minima[0][1])

        upper = tuple(upper_values)
        lower = tuple(lower_values)
        middle = tuple(
            (high + low) / 2.0 for high, low in zip(upper, lower, strict=True)
        )
        width = tuple(high - low for high, low in zip(upper, lower, strict=True))
        return DonchianChannelResult(
            values=middle,
            upper_channel=upper,
            lower_channel=lower,
            middle_channel=middle,
            channel_width=width,
            bars_processed=len(data),
        )

    def _append_extrema(self, index: int, high: float, low: float) -> None:
        """Append one streaming observation and discard expired extrema."""
        self._append_to_extrema(self._maxima, self._minima, index, high, low)
        self._discard_expired(self._maxima, self._minima, index)

    def _discard_expired(
        self,
        maxima: deque[tuple[int, float]],
        minima: deque[tuple[int, float]],
        index: int,
    ) -> None:
        """Discard extrema that precede the current rolling window."""
        first_index = index - self.period + 1
        while maxima and maxima[0][0] < first_index:
            maxima.popleft()
        while minima and minima[0][0] < first_index:
            minima.popleft()

    @staticmethod
    def _append_to_extrema(
        maxima: deque[tuple[int, float]],
        minima: deque[tuple[int, float]],
        index: int,
        high: float,
        low: float,
    ) -> None:
        """Maintain descending highs and ascending lows in monotonic deques."""
        while maxima and maxima[-1][1] <= high:
            maxima.pop()
        while minima and minima[-1][1] >= low:
            minima.pop()
        maxima.append((index, high))
        minima.append((index, low))

    @staticmethod
    def _channel_result(
        upper: float,
        lower: float,
        bars_processed: int,
    ) -> DonchianChannelResult:
        """Build one scalar result from current channel extrema."""
        middle = (upper + lower) / 2.0
        return DonchianChannelResult(
            values=middle,
            upper_channel=upper,
            lower_channel=lower,
            middle_channel=middle,
            channel_width=upper - lower,
            bars_processed=bars_processed,
        )


DC = DonchianChannel

__all__ = ["DC", "DonchianChannel", "DonchianChannelResult"]
