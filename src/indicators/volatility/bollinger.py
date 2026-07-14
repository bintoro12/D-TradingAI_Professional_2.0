"""Bollinger Bands volatility indicator implementation."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..moving_average.sma import SimpleMovingAverage
from ..result import IndicatorResult
from .base import BaseVolatilityIndicator, OHLCSeries


@dataclass(frozen=True, slots=True)
class BollingerBandsResult(IndicatorResult):
    """Contain all values calculated by a Bollinger Bands evaluation.

    ``values`` always mirrors ``middle_band`` to retain compatibility with the
    framework's standard result contract. Batch calculations store immutable
    series; streaming calculations store scalar values.
    """

    middle_band: float | tuple[float, ...] = 0.0
    upper_band: float | tuple[float, ...] = 0.0
    lower_band: float | tuple[float, ...] = 0.0
    band_width: float | tuple[float, ...] = 0.0
    percent_b: float | tuple[float, ...] = 0.5


class BollingerBands(BaseVolatilityIndicator[BollingerBandsResult]):
    """Calculate Bollinger Bands from SMA and rolling population deviation.

    The middle band is supplied by a composed
    :class:`~src.indicators.moving_average.sma.SimpleMovingAverage`. Upper and
    lower bands are offset from that middle by a configurable number of
    population standard deviations.

    Args:
        period: Number of close prices in each band window.
        standard_deviations: Number of standard deviations above and below the
            middle band.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
        metadata: Optional metadata override for specialised registrations.

    Raises:
        ValueError: If ``standard_deviations`` is negative or non-finite.
    """

    def __init__(
        self,
        period: int = 20,
        *,
        standard_deviations: float = 2.0,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[BollingerBandsResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize Bollinger Bands with cache-free composed SMA state."""
        if not math.isfinite(standard_deviations) or standard_deviations < 0.0:
            raise ValueError("standard_deviations must be finite and non-negative.")
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="bb",
                    display_name="Bollinger Bands",
                    category=IndicatorCategory.VOLATILITY,
                    description="SMA bands offset by rolling price volatility.",
                    tags=("bands", "bollinger", "sma", "volatility"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._standard_deviations = standard_deviations
        self._sma = SimpleMovingAverage(
            period=period,
            config=IndicatorConfig(cache_enabled=False),
        )
        self._rolling_closes: deque[float] = deque()
        self._rolling_sum = 0.0
        self._rolling_square_sum = 0.0

    @property
    def standard_deviations(self) -> float:
        """Return the standard-deviation multiplier used for the band offset."""
        return self._standard_deviations

    @property
    def stream_bands(self) -> BollingerBandsResult | None:
        """Return the most recent streaming band result, if available."""
        if isinstance(self.last_result, BollingerBandsResult):
            return self.last_result
        return None

    def update_bar(
        self,
        high: float,
        low: float,
        close: float,
        *,
        use_cache: bool = True,
    ) -> BollingerBandsResult:
        """Update the bands from one OHLC bar using rolling O(1) moments.

        Args:
            high: Current bar's high price.
            low: Current bar's low price.
            close: Current bar's closing price.
            use_cache: Whether to store the completed result in the cache.

        Returns:
            The latest scalar Bollinger Bands result after warmup.

        Raises:
            NotEnoughBarsError: If the stream has not reached warmup length.
        """
        self.initialize()
        bar = self._validate_bar((high, low, close))
        self._bar_stream.append(bar)
        self._update_rolling_moments(bar[2])

        try:
            self._sma.update_price(bar[2], use_cache=False)
        except NotEnoughBarsError:
            pass

        stream_size = len(self._bar_stream)
        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        middle = self._sma.stream_sma
        if middle is None:
            raise RuntimeError("Bollinger Bands streaming state was not initialized.")
        upper, lower, width, percent_b = self._band_values(middle, bar[2])
        result = BollingerBandsResult(
            values=middle,
            middle_band=middle,
            upper_band=upper,
            lower_band=lower,
            band_width=width,
            percent_b=percent_b,
            bars_processed=stream_size,
        )
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._bar_stream)), result)
        self.on_stream_update(bar, result)
        return result

    def on_reset(self) -> None:
        """Clear rolling moments and the composed SMA during reset."""
        super().on_reset()
        self._sma.reset()
        self._rolling_closes.clear()
        self._rolling_sum = 0.0
        self._rolling_square_sum = 0.0

    def _calculate(self, data: OHLCSeries) -> BollingerBandsResult:
        """Calculate complete Bollinger Band series in linear time.

        Args:
            data: Validated ordered ``(high, low, close)`` bars.

        Returns:
            Immutable middle, upper, lower, width, and percent-B series.
        """
        closes = tuple(bar[2] for bar in data)
        sma_result = self._sma.calculate(closes, use_cache=False)
        middle_bands = self._series_values(sma_result)

        rolling_sum = math.fsum(closes[: self.period])
        rolling_square_sum = math.fsum(
            close * close for close in closes[: self.period]
        )
        upper_bands: list[float] = []
        lower_bands: list[float] = []
        widths: list[float] = []
        percent_bs: list[float] = []

        for index, middle in enumerate(middle_bands):
            if index > 0:
                old_close = closes[index - 1]
                close = closes[index + self.period - 1]
                rolling_sum = math.fsum((rolling_sum, -old_close, close))
                rolling_square_sum = math.fsum(
                    (rolling_square_sum, -(old_close * old_close), close * close)
                )
            close = closes[index + self.period - 1]
            upper, lower, width, percent_b = self._band_values_from_moments(
                middle,
                close,
                rolling_sum,
                rolling_square_sum,
            )
            upper_bands.append(upper)
            lower_bands.append(lower)
            widths.append(width)
            percent_bs.append(percent_b)

        return BollingerBandsResult(
            values=middle_bands,
            middle_band=middle_bands,
            upper_band=tuple(upper_bands),
            lower_band=tuple(lower_bands),
            band_width=tuple(widths),
            percent_b=tuple(percent_bs),
            bars_processed=len(data),
        )

    def _update_rolling_moments(self, close: float) -> None:
        """Update bounded streaming close-price moments in constant time."""
        if len(self._rolling_closes) == self.period:
            old_close = self._rolling_closes.popleft()
            self._rolling_sum = math.fsum((self._rolling_sum, -old_close))
            self._rolling_square_sum = math.fsum(
                (self._rolling_square_sum, -(old_close * old_close))
            )
        self._rolling_closes.append(close)
        self._rolling_sum = math.fsum((self._rolling_sum, close))
        self._rolling_square_sum = math.fsum(
            (self._rolling_square_sum, close * close)
        )

    def _band_values(
        self,
        middle: float,
        close: float,
    ) -> tuple[float, float, float, float]:
        """Calculate scalar band values from current streaming moments."""
        return self._band_values_from_moments(
            middle,
            close,
            self._rolling_sum,
            self._rolling_square_sum,
        )

    def _band_values_from_moments(
        self,
        middle: float,
        close: float,
        rolling_sum: float,
        rolling_square_sum: float,
    ) -> tuple[float, float, float, float]:
        """Return bands, absolute width, and percent B from rolling moments."""
        variance = max(
            0.0,
            (rolling_square_sum / self.period) - (rolling_sum / self.period) ** 2,
        )
        deviation = math.sqrt(variance)
        offset = self.standard_deviations * deviation
        upper = middle + offset
        lower = middle - offset
        width = upper - lower
        percent_b = 0.5 if width == 0.0 else (close - lower) / width
        return upper, lower, width, percent_b

    @staticmethod
    def _series_values(result: IndicatorResult) -> tuple[float, ...]:
        """Extract the guaranteed tuple output from a batch SMA result."""
        if not isinstance(result.values, tuple):
            raise RuntimeError("SMA batch calculation did not return a series.")
        return result.values


BB = BollingerBands


__all__ = ["BB", "BollingerBands", "BollingerBandsResult"]
