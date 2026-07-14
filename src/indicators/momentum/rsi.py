"""Relative Strength Index momentum indicator implementation."""

from __future__ import annotations

from collections.abc import Sequence

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..moving_average.rma import RecursiveMovingAverage
from ..result import IndicatorResult
from .base import BaseMomentumIndicator


class RelativeStrengthIndex(BaseMomentumIndicator[IndicatorResult]):
    """Calculate RSI by applying Wilder RMAs to price gains and losses."""

    def __init__(
        self,
        period: int = 14,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[IndicatorResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize cache-free composed RMAs for gains and losses."""
        super().__init__(
            metadata=metadata
            if metadata is not None
            else IndicatorMetadata(
                name="rsi",
                display_name="Relative Strength Index",
                category=IndicatorCategory.MOMENTUM,
                description="Wilder-smoothed relative-strength momentum oscillator.",
                tags=("momentum", "rsi", "wilder"),
            ),
            period=period,
            config=config,
            cache=cache,
        )
        component_config = IndicatorConfig(cache_enabled=False)
        self._gain_rma = RecursiveMovingAverage(period, config=component_config)
        self._loss_rma = RecursiveMovingAverage(period, config=component_config)
        self._previous_price: float | None = None

    @property
    def stream_rsi(self) -> float | None:
        """Return the latest streamed RSI, if a gain/loss seed exists."""
        gain, loss = self._gain_rma.stream_rma, self._loss_rma.stream_rma
        return None if gain is None or loss is None else self._rsi(gain, loss)

    def update_price(self, value: float, *, use_cache: bool = True) -> IndicatorResult:
        """Update gain/loss RMAs from one streaming price in O(1) arithmetic."""
        self.initialize()
        price = self._validate_price(value)
        self._price_stream.append(price)
        if self._previous_price is not None:
            change = price - self._previous_price
            try:
                self._gain_rma.update_price(max(change, 0.0), use_cache=False)
            except NotEnoughBarsError:
                pass
            try:
                self._loss_rma.update_price(max(-change, 0.0), use_cache=False)
            except NotEnoughBarsError:
                pass
        self._previous_price = price
        if len(self._price_stream) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received "
                f"{len(self._price_stream)}."
            )
        rsi = self.stream_rsi
        if rsi is None:
            raise RuntimeError("RSI streaming state was not initialized.")
        result = IndicatorResult(values=rsi, bars_processed=len(self._price_stream))
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._price_stream)), result)
        self.on_stream_update(price, result)
        return result

    def on_reset(self) -> None:
        """Clear price, RMA, and previous-price state during reset."""
        super().on_reset()
        self._gain_rma.reset()
        self._loss_rma.reset()
        self._previous_price = None

    def _calculate(self, data: Sequence[float]) -> IndicatorResult:
        """Calculate complete RSI values from price changes in linear time."""
        gains = tuple(
            max(data[index] - data[index - 1], 0.0) for index in range(1, len(data))
        )
        losses = tuple(
            max(data[index - 1] - data[index], 0.0) for index in range(1, len(data))
        )
        gain_result = self._gain_rma.calculate(gains, use_cache=False)
        loss_result = self._loss_rma.calculate(losses, use_cache=False)
        if not isinstance(gain_result.values, tuple) or not isinstance(
            loss_result.values, tuple
        ):
            raise RuntimeError("RMA batch calculation did not return a series.")
        values = tuple(
            self._rsi(gain, loss)
            for gain, loss in zip(gain_result.values, loss_result.values, strict=True)
        )
        return IndicatorResult(values=values, bars_processed=len(data))

    @staticmethod
    def _rsi(avg_gain: float, avg_loss: float) -> float:
        """Return RSI with defined zero-gain and zero-loss edge behavior."""
        if avg_gain == 0.0 and avg_loss == 0.0:
            return 50.0
        if avg_loss == 0.0:
            return 100.0
        if avg_gain == 0.0:
            return 0.0
        return 100.0 - (100.0 / (1.0 + (avg_gain / avg_loss)))


RSI = RelativeStrengthIndex

__all__ = ["RSI", "RelativeStrengthIndex"]
