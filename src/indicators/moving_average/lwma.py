"""Linear weighted moving-average indicator implementation."""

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


class LinearWeightedMovingAverage(BaseMovingAverage[IndicatorResult]):
    """Calculate a linear weighted moving average with recent-price emphasis.

    The newest price in each window receives weight ``period`` and the oldest
    receives weight one. Both the batch and streaming paths maintain rolling
    raw and weighted sums, avoiding repeated weighted-window allocation.

    Args:
        period: Number of prices in each weighted window.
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
        """Initialize an LWMA with rolling streaming state."""
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="lwma",
                    display_name="Linear Weighted Moving Average",
                    category=IndicatorCategory.TREND,
                    description="Linearly weighted moving average of prices.",
                    tags=("moving-average", "lwma", "trend"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._weight_total = period * (period + 1) / 2.0
        self._rolling_prices: deque[float] = deque()
        self._rolling_sum = 0.0
        self._weighted_sum = 0.0

    @property
    def weight_total(self) -> float:
        """Return the sum of all linear weights for the configured period."""
        return self._weight_total

    @property
    def stream_lwma(self) -> float | None:
        """Return the current streaming LWMA after the period has been reached."""
        if len(self._rolling_prices) < self.period:
            return None
        return self._weighted_sum / self._weight_total

    def update_price(
        self,
        value: float,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Apply a constant-time linear-weighted streaming update.

        Args:
            value: Latest numeric price.
            use_cache: Whether to store the streaming result in the cache.

        Returns:
            The latest LWMA value once the stream is warmed up.

        Raises:
            NotEnoughBarsError: If fewer than ``required_bars`` were received.
        """
        self.initialize()
        price = self._validate_price(value)
        self._price_stream.append(price)

        if len(self._rolling_prices) < self.period:
            self._rolling_prices.append(price)
            position = len(self._rolling_prices)
            self._rolling_sum = math.fsum((self._rolling_sum, price))
            self._weighted_sum = math.fsum(
                (self._weighted_sum, position * price)
            )
        else:
            oldest = self._rolling_prices.popleft()
            previous_sum = self._rolling_sum
            self._rolling_prices.append(price)
            self._rolling_sum = math.fsum((previous_sum, -oldest, price))
            self._weighted_sum = math.fsum(
                (self._weighted_sum, -previous_sum, self.period * price)
            )

        stream_size = len(self._price_stream)
        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        lwma = self.stream_lwma
        if lwma is None:
            raise RuntimeError("LWMA streaming state was not initialized.")

        result = IndicatorResult(values=lwma, bars_processed=stream_size)
        self._last_result = result

        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._price_stream)), result)

        self.on_stream_update(price, result)
        return result

    def on_reset(self) -> None:
        """Clear base and LWMA-specific streaming state during reset."""
        super().on_reset()
        self._rolling_prices.clear()
        self._rolling_sum = 0.0
        self._weighted_sum = 0.0

    def _calculate(self, data: Sequence[float]) -> IndicatorResult:
        """Calculate all complete LWMA windows in one rolling pass.

        Args:
            data: Validated price data with at least ``required_bars`` values.

        Returns:
            An immutable result containing one LWMA value per completed window.
        """
        rolling_sum = math.fsum(data[index] for index in range(self.period))
        weighted_sum = math.fsum(
            (index + 1) * data[index] for index in range(self.period)
        )
        values: list[float] = [weighted_sum / self._weight_total]

        for index in range(self.period, len(data)):
            oldest = data[index - self.period]
            previous_sum = rolling_sum
            rolling_sum = math.fsum((previous_sum, -oldest, data[index]))
            weighted_sum = math.fsum(
                (weighted_sum, -previous_sum, self.period * data[index])
            )
            values.append(weighted_sum / self._weight_total)

        return IndicatorResult(
            values=tuple(values),
            bars_processed=len(data),
        )


LWMA = LinearWeightedMovingAverage


__all__ = [
    "LWMA",
    "LinearWeightedMovingAverage",
]
