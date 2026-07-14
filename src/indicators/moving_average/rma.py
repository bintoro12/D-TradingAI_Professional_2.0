"""Wilder's recursive moving-average indicator implementation."""

from __future__ import annotations

from collections.abc import Sequence
import math

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..result import IndicatorResult
from .base import BaseMovingAverage


class RecursiveMovingAverage(BaseMovingAverage[IndicatorResult]):
    """Calculate Wilder's recursive moving average.

    The first RMA is seeded with the arithmetic mean of the initial period.
    Each following value uses Wilder's recurrence, which makes the batch path
    O(n) and every warmed-up streaming update O(1).

    Args:
        period: Number of prices used for the initial RMA seed.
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
        """Initialize an RMA with its recursive streaming state."""
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="rma",
                    display_name="Wilder's Recursive Moving Average",
                    category=IndicatorCategory.TREND,
                    description="Wilder's recursively smoothed moving average.",
                    tags=("moving-average", "rma", "wilder", "trend"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._stream_rma: float | None = None

    @property
    def stream_rma(self) -> float | None:
        """Return the latest recursive stream value after its seed is available."""
        return self._stream_rma

    def update_price(
        self,
        value: float,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Apply a constant-time Wilder recurrence to one streaming price.

        Args:
            value: Latest numeric price.
            use_cache: Whether to store the streaming result in the cache.

        Returns:
            The latest RMA value once the stream is warmed up.

        Raises:
            NotEnoughBarsError: If fewer than ``required_bars`` were received.
        """
        self.initialize()
        price = self._validate_price(value)
        self._price_stream.append(price)

        stream_size = len(self._price_stream)
        if stream_size == self.period:
            self._stream_rma = math.fsum(self._price_stream) / self.period
        elif stream_size > self.period:
            if self._stream_rma is None:
                raise RuntimeError("RMA streaming state was not initialized.")
            self._stream_rma = math.fsum(
                (self._stream_rma * (self.period - 1), price)
            ) / self.period

        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        if self._stream_rma is None:
            raise RuntimeError("RMA streaming state was not initialized.")

        result = IndicatorResult(
            values=self._stream_rma,
            bars_processed=stream_size,
        )
        self._last_result = result

        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._price_stream)), result)

        self.on_stream_update(price, result)
        return result

    def on_reset(self) -> None:
        """Clear base and RMA-specific streaming state during reset."""
        super().on_reset()
        self._stream_rma = None

    def _calculate(self, data: Sequence[float]) -> IndicatorResult:
        """Calculate all complete RMA values from validated price data.

        Args:
            data: Validated price data with at least ``required_bars`` values.

        Returns:
            An immutable result containing the RMA seed and subsequent values.
        """
        rma = math.fsum(data[index] for index in range(self.period)) / self.period
        values: list[float] = [rma]

        for price in data[self.period :]:
            rma = math.fsum((rma * (self.period - 1), price)) / self.period
            values.append(rma)

        return IndicatorResult(
            values=tuple(values),
            bars_processed=len(data),
        )


RMA = RecursiveMovingAverage


__all__ = [
    "RMA",
    "RecursiveMovingAverage",
]
