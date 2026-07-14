"""Hull moving-average indicator implementation."""

from __future__ import annotations

import math
from collections.abc import Sequence

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..result import IndicatorResult
from .base import BaseMovingAverage
from .lwma import LinearWeightedMovingAverage


class HullMovingAverage(BaseMovingAverage[IndicatorResult]):
    """Calculate a low-lag Hull moving average through LWMA composition.

    HMA applies LWMAs to the full and half periods, doubles the shorter-period
    result, subtracts the full-period result, then smooths that difference with
    an LWMA whose period is the floor of the square root of ``period``.

    Args:
        period: Full LWMA period. It must be at least two.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
        metadata: Optional metadata override for specialised registrations.

    Raises:
        ValueError: If ``period`` is less than two.
    """

    def __init__(
        self,
        period: int = 14,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[IndicatorResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize composed LWMA stages for batch and streaming operation."""
        self._validate_period(period)
        if period < 2:
            raise ValueError("HMA period must be at least two.")

        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="hma",
                    display_name="Hull Moving Average",
                    category=IndicatorCategory.TREND,
                    description="Low-lag moving average composed from LWMAs.",
                    tags=("moving-average", "hma", "hull", "trend"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._half_period = period // 2
        self._root_period = math.isqrt(period)
        component_config = IndicatorConfig(cache_enabled=False)
        self._half_lwma = LinearWeightedMovingAverage(
            period=self._half_period,
            config=component_config,
        )
        self._full_lwma = LinearWeightedMovingAverage(
            period=period,
            config=component_config,
        )
        self._final_lwma = LinearWeightedMovingAverage(
            period=self._root_period,
            config=component_config,
        )

    @property
    def half_period(self) -> int:
        """Return the period of the first, short LWMA stage."""
        return self._half_period

    @property
    def root_period(self) -> int:
        """Return the period of the final square-root LWMA stage."""
        return self._root_period

    @property
    def required_bars(self) -> int:
        """Return the raw bars required for the first complete HMA value."""
        return max(
            self.period + self.root_period - 1,
            self.metadata.minimum_bars,
            self.config.warmup_bars,
        )

    @property
    def stream_hma(self) -> float | None:
        """Return the latest streaming HMA after all composed stages warm up."""
        return self._final_lwma.stream_lwma

    def update_price(
        self,
        value: float,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Process one price through the composed constant-time LWMA stages.

        Args:
            value: Latest numeric price.
            use_cache: Whether to store the completed HMA result in the cache.

        Returns:
            The latest HMA after the composed warmup completes.

        Raises:
            NotEnoughBarsError: If the stream has not reached warmup length.
        """
        self.initialize()
        price = self._validate_price(value)
        self._price_stream.append(price)
        self._update_component(self._half_lwma, price)
        self._update_component(self._full_lwma, price)

        half_value = self._half_lwma.stream_lwma
        full_value = self._full_lwma.stream_lwma
        if half_value is not None and full_value is not None:
            transformed_value = math.fsum((2.0 * half_value, -full_value))
            self._update_component(self._final_lwma, transformed_value)

        stream_size = len(self._price_stream)
        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        hma = self.stream_hma
        if hma is None:
            raise RuntimeError("HMA streaming state was not initialized.")

        result = IndicatorResult(values=hma, bars_processed=stream_size)
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._price_stream)), result)

        self.on_stream_update(price, result)
        return result

    def on_reset(self) -> None:
        """Reset the outer indicator and every composed LWMA stage."""
        super().on_reset()
        self._half_lwma.reset()
        self._full_lwma.reset()
        self._final_lwma.reset()

    def _calculate(self, data: Sequence[float]) -> IndicatorResult:
        """Calculate all complete HMA values by composing batch LWMAs.

        Args:
            data: Validated raw price data with at least ``required_bars`` bars.

        Returns:
            An immutable result containing one value per complete HMA window.
        """
        half_values = self._result_values(self._half_lwma.calculate(data))
        full_values = self._result_values(self._full_lwma.calculate(data))
        aligned_half_values = half_values[self.period - self.half_period :]
        transformed_values = tuple(
            math.fsum((2.0 * half_value, -full_value))
            for half_value, full_value in zip(
                aligned_half_values,
                full_values,
                strict=True,
            )
        )
        final_result = self._final_lwma.calculate(transformed_values)

        return IndicatorResult(
            values=self._result_values(final_result),
            bars_processed=len(data),
        )

    @staticmethod
    def _update_component(
        component: LinearWeightedMovingAverage,
        value: float,
    ) -> None:
        """Feed one value to a private LWMA while it completes warmup."""
        try:
            component.update_price(value, use_cache=False)
        except NotEnoughBarsError:
            return None

    @staticmethod
    def _result_values(result: IndicatorResult) -> tuple[float, ...]:
        """Extract the guaranteed series output from a batch LWMA result."""
        if not isinstance(result.values, tuple):
            raise RuntimeError("LWMA batch calculation did not return a series.")
        return result.values


HMA = HullMovingAverage


__all__ = ["HMA", "HullMovingAverage"]
