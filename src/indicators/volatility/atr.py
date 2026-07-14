"""Average True Range volatility indicator implementation."""

from __future__ import annotations

import math

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..moving_average.rma import RecursiveMovingAverage
from ..result import IndicatorResult
from .base import BaseVolatilityIndicator, OHLCBar, OHLCSeries


class AverageTrueRange(BaseVolatilityIndicator[IndicatorResult]):
    """Calculate Average True Range with Wilder smoothing via RMA composition.

    True range is the greatest of the current high-low spread and the gaps from
    the previous close. Its resulting series is smoothed by
    :class:`RecursiveMovingAverage`, which supplies Wilder's recurrence without
    duplicating that algorithm.

    Args:
        period: Number of true-range values in Wilder's smoothing period.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
        metadata: Optional metadata override for specialised registrations.
    """

    def __init__(
        self,
        period: int = 14,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[IndicatorResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize ATR with an internal cache-free Wilder RMA component."""
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="atr",
                    display_name="Average True Range",
                    category=IndicatorCategory.VOLATILITY,
                    description="Wilder-smoothed range-based market volatility.",
                    tags=("atr", "range", "volatility", "wilder"),
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._rma = RecursiveMovingAverage(
            period=period,
            config=IndicatorConfig(cache_enabled=False),
        )
        self._previous_close: float | None = None

    @property
    def stream_atr(self) -> float | None:
        """Return the latest streamed ATR after Wilder warmup completes."""
        return self._rma.stream_rma

    def update_bar(
        self,
        high: float,
        low: float,
        close: float,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Process one OHLC bar through true-range and Wilder RMA stages.

        Args:
            high: Current bar's high price.
            low: Current bar's low price.
            close: Current bar's closing price.
            use_cache: Whether to store the completed result in the cache.

        Returns:
            The latest ATR after warmup completes.

        Raises:
            NotEnoughBarsError: If the stream has not reached warmup length.
        """
        self.initialize()
        bar = self._validate_bar((high, low, close))
        true_range = self._true_range(bar, self._previous_close)
        self._bar_stream.append(bar)
        self._previous_close = bar[2]

        try:
            self._rma.update_price(true_range, use_cache=False)
        except NotEnoughBarsError:
            pass

        stream_size = len(self._bar_stream)
        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        atr = self.stream_atr
        if atr is None:
            raise RuntimeError("ATR streaming state was not initialized.")
        result = IndicatorResult(values=atr, bars_processed=stream_size)
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._bar_stream)), result)
        self.on_stream_update(bar, result)
        return result

    def on_reset(self) -> None:
        """Reset retained OHLC state and the composed Wilder RMA."""
        super().on_reset()
        self._rma.reset()
        self._previous_close = None

    def _calculate(self, data: OHLCSeries) -> IndicatorResult:
        """Calculate all complete ATR values in linear time.

        Args:
            data: Validated ordered ``(high, low, close)`` bars.

        Returns:
            An immutable ATR series aligned with complete Wilder windows.
        """
        previous_close: float | None = None
        true_ranges: list[float] = []
        for bar in data:
            true_ranges.append(self._true_range(bar, previous_close))
            previous_close = bar[2]

        rma_result = self._rma.calculate(tuple(true_ranges), use_cache=False)
        if not isinstance(rma_result.values, tuple):
            raise RuntimeError("RMA batch calculation did not return a series.")
        return IndicatorResult(values=rma_result.values, bars_processed=len(data))

    @staticmethod
    def _true_range(bar: OHLCBar, previous_close: float | None) -> float:
        """Return the true range for one validated OHLC bar.

        Args:
            bar: Validated ``(high, low, close)`` bar.
            previous_close: Previous closing price, if one exists.

        Returns:
            The first bar's high-low spread or the standard maximum range.
        """
        high, low, _ = bar
        if previous_close is None:
            return high - low
        return max(
            high - low,
            math.fabs(high - previous_close),
            math.fabs(low - previous_close),
        )


ATR = AverageTrueRange


__all__ = ["ATR", "AverageTrueRange"]
