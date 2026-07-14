"""Simple moving-average indicator implementation."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Sequence

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..result import IndicatorResult
from .base import BaseMovingAverage


class SimpleMovingAverage(BaseMovingAverage[IndicatorResult]):
    """Calculate a simple moving average using rolling, compensated sums.

    Batch calculation advances a single rolling window in O(n). Streaming
    updates retain one period-sized queue and update its sum in O(1), avoiding
    re-summing the complete window for every incoming price.

    Args:
        period: Number of prices in each arithmetic-mean window.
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
        """Initialize an SMA with rolling streaming state."""
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="sma",
                    display_name="Simple Moving Average",
                    category=IndicatorCategory.TREND,
                    description="Arithmetic mean of prices in a rolling window.",
                    tags=("moving-average", "sma", "trend"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._rolling_prices: deque[float] = deque()
        self._rolling_sum = 0.0
        self._rolling_compensation = 0.0

    @property
    def stream_sma(self) -> float | None:
        """Return the current streaming SMA after the period has been reached."""
        if len(self._rolling_prices) < self.period:
            return None
        return self._rolling_sum / self.period

    def update_price(
        self,
        value: float,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Apply an O(1) rolling-sum update for one streaming price.

        Args:
            value: Latest numeric price.
            use_cache: Whether to store the streaming result in the cache.

        Returns:
            The latest SMA value once the stream is warmed up.

        Raises:
            NotEnoughBarsError: If fewer than ``required_bars`` were received.
        """
        self.initialize()
        price = self._validate_price(value)
        self._price_stream.append(price)

        if len(self._rolling_prices) == self.period:
            removed = self._rolling_prices.popleft()
            self._add_to_rolling_sum(-removed)

        self._rolling_prices.append(price)
        self._add_to_rolling_sum(price)

        stream_size = len(self._price_stream)
        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        sma = self.stream_sma
        if sma is None:
            raise RuntimeError("SMA streaming state was not initialized.")

        result = IndicatorResult(values=sma, bars_processed=stream_size)
        self._last_result = result

        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._price_stream)), result)

        self.on_stream_update(price, result)
        return result

    def on_reset(self) -> None:
        """Clear base and SMA-specific streaming state during reset."""
        super().on_reset()
        self._rolling_prices.clear()
        self._rolling_sum = 0.0
        self._rolling_compensation = 0.0

    def _calculate(self, data: Sequence[float]) -> IndicatorResult:
        """Calculate all complete SMA windows in a single pass.

        Args:
            data: Validated price data with at least ``required_bars`` values.

        Returns:
            An immutable result containing one SMA value per completed window.
        """
        rolling_sum = math.fsum(data[index] for index in range(self.period))
        compensation = 0.0
        values: list[float] = [rolling_sum / self.period]

        for index in range(self.period, len(data)):
            rolling_sum, compensation = self._compensated_add(
                rolling_sum,
                compensation,
                -data[index - self.period],
            )
            rolling_sum, compensation = self._compensated_add(
                rolling_sum,
                compensation,
                data[index],
            )
            values.append(rolling_sum / self.period)

        return IndicatorResult(
            values=tuple(values),
            bars_processed=len(data),
        )

    def _add_to_rolling_sum(self, value: float) -> None:
        """Apply a compensated value change to the streaming rolling sum."""
        self._rolling_sum, self._rolling_compensation = self._compensated_add(
            self._rolling_sum,
            self._rolling_compensation,
            value,
        )

    @staticmethod
    def _compensated_add(
        total: float,
        compensation: float,
        value: float,
    ) -> tuple[float, float]:
        """Return a Kahan-compensated floating-point addition result."""
        adjusted_value = value - compensation
        updated_total = total + adjusted_value
        updated_compensation = (updated_total - total) - adjusted_value
        return updated_total, updated_compensation


SMA = SimpleMovingAverage


__all__ = [
    "SMA",
    "SimpleMovingAverage",
]
