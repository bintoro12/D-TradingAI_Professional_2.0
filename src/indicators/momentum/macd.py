"""Moving Average Convergence Divergence momentum indicator."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..moving_average.ema import ExponentialMovingAverage
from ..result import IndicatorResult
from .base import BaseMomentumIndicator


@dataclass(frozen=True, slots=True)
class MACDResult(IndicatorResult):
    """Contain aligned MACD, signal, and histogram values.

    The ``values`` field is the MACD line for compatibility with the common
    indicator result contract.  The remaining fields expose every component
    without requiring consumers to recalculate any series.
    """

    macd_line: float | tuple[float, ...] = 0.0
    signal_line: float | tuple[float, ...] = 0.0
    histogram: float | tuple[float, ...] = 0.0


class MovingAverageConvergenceDivergence(BaseMomentumIndicator[MACDResult]):
    """Calculate MACD from composed fast, slow, and signal EMAs.

    The MACD line is the fast EMA less the slow EMA.  A third EMA smooths that
    line to produce the signal line, and the histogram is their difference.
    Batch calculation is linear in the number of prices; each update after
    warmup uses constant time and the three composed EMA instances.

    Args:
        fast_period: Period of the fast EMA.
        slow_period: Period of the slow EMA; it must exceed ``fast_period``.
        signal_period: Period of the EMA applied to the MACD line.
        config: Optional immutable runtime configuration.
        cache: Optional cache for MACD results.
        metadata: Optional metadata override for specialized registrations.
    """

    def __init__(
        self,
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[MACDResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize MACD and its cache-free EMA components.

        Raises:
            ValueError: If a period is invalid or fast is not less than slow.
        """
        self._validate_period(fast_period)
        self._validate_period(slow_period)
        self._validate_period(signal_period)
        if fast_period >= slow_period:
            raise ValueError("fast_period must be less than slow_period.")

        super().__init__(
            metadata=metadata
            if metadata is not None
            else IndicatorMetadata(
                name="macd",
                display_name="Moving Average Convergence Divergence",
                category=IndicatorCategory.MOMENTUM,
                description="EMA-based momentum oscillator with a signal line.",
                tags=("ema", "histogram", "macd", "momentum"),
            ),
            period=slow_period,
            config=config,
            cache=cache,
        )
        self._fast_period = fast_period
        self._slow_period = slow_period
        self._signal_period = signal_period
        component_config = IndicatorConfig(cache_enabled=False)
        self._fast_ema = ExponentialMovingAverage(fast_period, config=component_config)
        self._slow_ema = ExponentialMovingAverage(slow_period, config=component_config)
        self._signal_ema = ExponentialMovingAverage(
            signal_period,
            config=component_config,
        )

    @property
    def fast_period(self) -> int:
        """Return the fast EMA period."""
        return self._fast_period

    @property
    def slow_period(self) -> int:
        """Return the slow EMA period."""
        return self._slow_period

    @property
    def signal_period(self) -> int:
        """Return the signal EMA period."""
        return self._signal_period

    @property
    def required_bars(self) -> int:
        """Return bars needed to produce an aligned MACD signal value."""
        return max(
            self.slow_period + self.signal_period - 1,
            self.metadata.minimum_bars,
            self.config.warmup_bars,
        )

    @property
    def stream_macd(self) -> MACDResult | None:
        """Return the latest complete streaming MACD result, if available."""
        return self.last_result

    def update_price(self, value: float, *, use_cache: bool = True) -> MACDResult:
        """Apply one O(1) streaming MACD update.

        Args:
            value: Latest finite numeric price.
            use_cache: Whether to store the completed result in the cache.

        Returns:
            A scalar MACD result once all three EMA components are warmed up.

        Raises:
            NotEnoughBarsError: If the stream has not reached MACD warmup.
        """
        self.initialize()
        price = self._validate_price(value)
        self._price_stream.append(price)

        fast_result = self._update_component(self._fast_ema, price)
        slow_result = self._update_component(self._slow_ema, price)
        if fast_result is not None and slow_result is not None:
            macd_line = (
                self._scalar_value(fast_result) - self._scalar_value(slow_result)
            )
            self._update_component(self._signal_ema, macd_line)

        if len(self._price_stream) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self.required_bars} "
                f"streaming bars; received {len(self._price_stream)}."
            )

        fast_value = self._fast_ema.stream_ema
        slow_value = self._slow_ema.stream_ema
        signal_value = self._signal_ema.stream_ema
        if fast_value is None or slow_value is None or signal_value is None:
            raise RuntimeError("MACD streaming state was not initialized.")
        macd_line = fast_value - slow_value
        result = MACDResult(
            values=macd_line,
            macd_line=macd_line,
            signal_line=signal_value,
            histogram=macd_line - signal_value,
            bars_processed=len(self._price_stream),
        )
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._price_stream)), result)
        self.on_stream_update(price, result)
        return result

    def on_reset(self) -> None:
        """Clear retained price and EMA state during reset."""
        super().on_reset()
        self._fast_ema.reset()
        self._slow_ema.reset()
        self._signal_ema.reset()

    def on_close(self) -> None:
        """Close composed EMA components with the MACD lifecycle."""
        self._fast_ema.close()
        self._slow_ema.close()
        self._signal_ema.close()

    def _calculate(self, data: Sequence[float]) -> MACDResult:
        """Calculate aligned MACD components in linear time.

        Args:
            data: Validated price sequence containing sufficient observations.

        Returns:
            Immutable, equally sized MACD line, signal line, and histogram.
        """
        fast_values = self._series_values(
            self._fast_ema.calculate(data, use_cache=False)
        )
        slow_values = self._series_values(
            self._slow_ema.calculate(data, use_cache=False)
        )
        offset = self.slow_period - self.fast_period
        macd_values = tuple(
            fast_values[index + offset] - slow_value
            for index, slow_value in enumerate(slow_values)
        )
        signal_values = self._series_values(
            self._signal_ema.calculate(macd_values, use_cache=False)
        )
        aligned_macd = macd_values[self.signal_period - 1 :]
        histogram = tuple(
            macd_value - signal_value
            for macd_value, signal_value in zip(
                aligned_macd,
                signal_values,
                strict=True,
            )
        )
        return MACDResult(
            values=aligned_macd,
            macd_line=aligned_macd,
            signal_line=signal_values,
            histogram=histogram,
            bars_processed=len(data),
        )

    @staticmethod
    def _update_component(
        indicator: ExponentialMovingAverage,
        value: float,
    ) -> IndicatorResult | None:
        """Update one composed EMA and suppress its expected warmup error."""
        try:
            return indicator.update_price(value, use_cache=False)
        except NotEnoughBarsError:
            return None

    @staticmethod
    def _scalar_value(result: IndicatorResult) -> float:
        """Extract the scalar value emitted by a streaming EMA."""
        if not isinstance(result.values, float):
            raise RuntimeError("EMA streaming update did not return a scalar.")
        return result.values

    @staticmethod
    def _series_values(result: IndicatorResult) -> tuple[float, ...]:
        """Extract a batch EMA series while protecting the composition contract."""
        if not isinstance(result.values, tuple):
            raise RuntimeError("EMA batch calculation did not return a series.")
        return result.values


MACD = MovingAverageConvergenceDivergence


__all__ = ["MACD", "MACDResult", "MovingAverageConvergenceDivergence"]
