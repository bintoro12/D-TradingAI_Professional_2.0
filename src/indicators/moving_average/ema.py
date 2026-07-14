"""Exponential moving-average indicator implementation."""

from __future__ import annotations

from collections.abc import Sequence
from math import fsum

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..result import IndicatorResult
from .base import BaseMovingAverage


class ExponentialMovingAverage(BaseMovingAverage[IndicatorResult]):
    """Calculate a numerically stable exponential moving-average series.

    Batch calculations seed the recurrence with the arithmetic mean of the
    first period. Streaming updates retain only the latest EMA state after the
    warmup window has been reached, making each subsequent update O(1).

    Args:
        period: Number of prices used to initialize the EMA.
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
        """Initialize an EMA with a validated period and streaming state."""
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="ema",
                    display_name="Exponential Moving Average",
                    category=IndicatorCategory.TREND,
                    description="Exponentially weighted moving average.",
                    tags=("moving-average", "ema", "trend"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._alpha = 2.0 / (period + 1.0)
        self._stream_ema: float | None = None

    @property
    def alpha(self) -> float:
        """Return the exponential smoothing factor for the configured period."""
        return self._alpha

    @property
    def stream_ema(self) -> float | None:
        """Return the latest incremental EMA value, if the stream is warmed up."""
        return self._stream_ema

    def update_price(
        self,
        value: float,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Apply an O(1) EMA update for one streaming price.

        Args:
            value: Latest numeric price.
            use_cache: Whether to store the streaming result in the cache.

        Returns:
            The latest EMA value once the stream is warmed up.

        Raises:
            NotEnoughBarsError: If fewer than ``required_bars`` were received.
        """
        self.initialize()
        price = self._validate_price(value)
        self._price_stream.append(price)

        stream_size = len(self._price_stream)
        if stream_size == self.period:
            self._stream_ema = fsum(self._price_stream) / self.period
        elif stream_size > self.period:
            if self._stream_ema is None:
                raise RuntimeError("EMA streaming state was not initialized.")
            self._stream_ema += self._alpha * (price - self._stream_ema)

        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        if self._stream_ema is None:
            raise RuntimeError("EMA streaming state was not initialized.")

        result = IndicatorResult(
            values=self._stream_ema,
            bars_processed=stream_size,
        )
        self._last_result = result

        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._price_stream)), result)

        self.on_stream_update(price, result)
        return result

    def on_reset(self) -> None:
        """Clear base and EMA-specific streaming state during reset."""
        super().on_reset()
        self._stream_ema = None

    def _calculate(self, data: Sequence[float]) -> IndicatorResult:
        """Calculate an EMA series in one pass from validated price data.

        Args:
            data: Validated price data with at least ``required_bars`` values.

        Returns:
            An immutable result containing one EMA value per completed window.
        """
        seed = fsum(data[: self.period]) / self.period
        values: list[float] = [seed]
        ema = seed

        for price in data[self.period :]:
            ema += self._alpha * (price - ema)
            values.append(ema)

        return IndicatorResult(
            values=tuple(values),
            bars_processed=len(data),
        )


EMA = ExponentialMovingAverage


__all__ = [
    "EMA",
    "ExponentialMovingAverage",
]
