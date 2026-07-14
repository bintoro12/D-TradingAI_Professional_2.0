"""SuperTrend volatility indicator implementation."""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..result import IndicatorResult
from .atr import AverageTrueRange
from .base import BaseVolatilityIndicator, OHLCSeries


@dataclass(frozen=True, slots=True)
class SuperTrendResult(IndicatorResult):
    """Contain all bands, SuperTrend values, and direction states."""

    basic_upper_band: float | tuple[float, ...] = 0.0
    basic_lower_band: float | tuple[float, ...] = 0.0
    final_upper_band: float | tuple[float, ...] = 0.0
    final_lower_band: float | tuple[float, ...] = 0.0
    supertrend: float | tuple[float, ...] = 0.0
    direction: int | tuple[int, ...] = 0


class SuperTrend(BaseVolatilityIndicator[SuperTrendResult]):
    """Calculate ATR-offset trend bands with a deterministic reversal state machine.

    Args:
        atr_period: ATR period used for the volatility offset.
        multiplier: Positive ATR multiplier used for both basic bands.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
        metadata: Optional metadata override for specialised registrations.
    """

    def __init__(
        self,
        atr_period: int = 10,
        *,
        multiplier: float = 3.0,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[SuperTrendResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize SuperTrend with a cache-free composed ATR component."""
        self._validate_period(atr_period)
        if not math.isfinite(multiplier) or multiplier <= 0.0:
            raise ValueError("multiplier must be finite and positive.")
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="supertrend",
                    display_name="SuperTrend",
                    category=IndicatorCategory.VOLATILITY,
                    description=(
                        "ATR-based trend-following support and resistance line."
                    ),
                    tags=("atr", "supertrend", "trend", "volatility"),
                    is_overlay=True,
                )
            ),
            period=atr_period,
            config=config,
            cache=cache,
        )
        self._atr_period = atr_period
        self._multiplier = multiplier
        self._atr = AverageTrueRange(
            period=atr_period,
            config=IndicatorConfig(cache_enabled=False),
        )
        self._previous_close: float | None = None
        self._final_upper: float | None = None
        self._final_lower: float | None = None
        self._supertrend: float | None = None

    @property
    def atr_period(self) -> int:
        """Return the ATR period used by this SuperTrend."""
        return self._atr_period

    @property
    def multiplier(self) -> float:
        """Return the positive ATR multiplier used by this SuperTrend."""
        return self._multiplier

    @property
    def stream_supertrend(self) -> SuperTrendResult | None:
        """Return the latest streaming SuperTrend result, if available."""
        result = self.last_result
        return result if isinstance(result, SuperTrendResult) else None

    def update_bar(
        self, high: float, low: float, close: float, *, use_cache: bool = True
    ) -> SuperTrendResult:
        """Update ATR and SuperTrend state from one OHLC observation.

        Raises:
            NotEnoughBarsError: If the stream has not reached warmup length.
        """
        self.initialize()
        bar = self._validate_bar((high, low, close))
        self._bar_stream.append(bar)
        try:
            self._atr.update_bar(*bar, use_cache=False)
        except NotEnoughBarsError:
            pass
        size = len(self._bar_stream)
        if size < self.required_bars:
            self._previous_close = close
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self.required_bars} "
                f"streaming bars; received {size}."
            )
        atr = self._atr.stream_atr
        if atr is None:
            raise RuntimeError("SuperTrend ATR state was not initialized.")
        result = self._advance(bar, atr, self._previous_close, size)
        self._previous_close = close
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._bar_stream)), result)
        self.on_stream_update(bar, result)
        return result

    def on_reset(self) -> None:
        """Clear ATR and all SuperTrend state-machine values."""
        super().on_reset()
        self._atr.reset()
        self._previous_close = None
        self._final_upper = None
        self._final_lower = None
        self._supertrend = None

    def _calculate(self, data: OHLCSeries) -> SuperTrendResult:
        """Calculate complete SuperTrend series in linear time."""
        atr_values = self._series(self._atr.calculate(data, use_cache=False))
        start = self.atr_period - 1
        basic_upper: list[float] = []
        basic_lower: list[float] = []
        final_upper: list[float] = []
        final_lower: list[float] = []
        lines: list[float] = []
        directions: list[int] = []
        previous_close: float | None = None
        self._reset_state_machine()
        for index, atr in enumerate(atr_values, start=start):
            bar = data[index]
            result = self._advance(bar, atr, previous_close, index + 1)
            basic_upper.append(self._basic_bands(bar, atr)[0])
            basic_lower.append(self._basic_bands(bar, atr)[1])
            assert isinstance(result.final_upper_band, float)
            assert isinstance(result.final_lower_band, float)
            assert isinstance(result.supertrend, float)
            assert isinstance(result.direction, int)
            final_upper.append(result.final_upper_band)
            final_lower.append(result.final_lower_band)
            lines.append(result.supertrend)
            directions.append(result.direction)
            previous_close = bar[2]
        self._reset_state_machine()
        line_values = tuple(lines)
        return SuperTrendResult(
            values=line_values,
            basic_upper_band=tuple(basic_upper),
            basic_lower_band=tuple(basic_lower),
            final_upper_band=tuple(final_upper),
            final_lower_band=tuple(final_lower),
            supertrend=line_values,
            direction=tuple(directions),
            bars_processed=len(data),
        )

    def _advance(
        self,
        bar: tuple[float, float, float],
        atr: float,
        previous_close: float | None,
        bars_processed: int,
    ) -> SuperTrendResult:
        """Advance final-band and line state for one ATR-warmed bar."""
        basic_upper, basic_lower = self._basic_bands(bar, atr)
        close = bar[2]
        if (
            self._final_upper is None
            or self._final_lower is None
            or self._supertrend is None
        ):
            final_upper, final_lower, line = basic_upper, basic_lower, basic_upper
        else:
            if previous_close is None:
                raise RuntimeError("SuperTrend previous close was not initialized.")
            final_upper = (
                basic_upper
                if basic_upper < self._final_upper or previous_close > self._final_upper
                else self._final_upper
            )
            final_lower = (
                basic_lower
                if basic_lower > self._final_lower or previous_close < self._final_lower
                else self._final_lower
            )
            if self._supertrend == self._final_upper:
                line = final_upper if close <= final_upper else final_lower
            else:
                line = final_lower if close >= final_lower else final_upper
        self._final_upper, self._final_lower, self._supertrend = (
            final_upper,
            final_lower,
            line,
        )
        direction = 1 if line == final_lower else -1
        return SuperTrendResult(
            values=line,
            basic_upper_band=basic_upper,
            basic_lower_band=basic_lower,
            final_upper_band=final_upper,
            final_lower_band=final_lower,
            supertrend=line,
            direction=direction,
            bars_processed=bars_processed,
        )

    def _basic_bands(
        self, bar: tuple[float, float, float], atr: float
    ) -> tuple[float, float]:
        """Return basic upper and lower bands for one bar and ATR value."""
        midpoint = (bar[0] + bar[1]) / 2.0
        offset = self.multiplier * atr
        return midpoint + offset, midpoint - offset

    def _reset_state_machine(self) -> None:
        """Clear internal final-band state without resetting composed ATR data."""
        self._final_upper = self._final_lower = self._supertrend = None

    @staticmethod
    def _series(result: IndicatorResult) -> tuple[float, ...]:
        """Extract tuple output from a batch ATR result."""
        if not isinstance(result.values, tuple):
            raise RuntimeError("ATR batch calculation did not return a series.")
        return result.values


ST = SuperTrend

__all__ = ["ST", "SuperTrend", "SuperTrendResult"]
