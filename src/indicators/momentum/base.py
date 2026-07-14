"""Shared contracts and validation for momentum indicators."""

from __future__ import annotations

from abc import ABC
from collections import deque
from collections.abc import Sequence
from numbers import Real
from typing import TypeVar

from ..base import Indicator
from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from ..metadata import IndicatorMetadata
from ..result import IndicatorResult

ResultT = TypeVar("ResultT", bound=IndicatorResult)


class BaseMomentumIndicator[ResultT: IndicatorResult](
    Indicator[Sequence[float], ResultT], ABC
):
    """Provide price validation and stream lifecycle support for momentum indicators."""

    def __init__(
        self,
        *,
        metadata: IndicatorMetadata,
        period: int,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[ResultT] | None = None,
    ) -> None:
        """Initialize common momentum-indicator state."""
        self._validate_period(period)
        super().__init__(metadata=metadata, config=config, cache=cache)
        self._period = period
        self._price_stream: deque[float] = deque()

    @property
    def period(self) -> int:
        """Return the configured momentum period."""
        return self._period

    @property
    def required_bars(self) -> int:
        """Return raw bars required for a period of price changes."""
        return max(self.period + 1, self.metadata.minimum_bars, self.config.warmup_bars)

    @property
    def stream_prices(self) -> tuple[float, ...]:
        """Return an immutable snapshot of streaming prices."""
        return tuple(self._price_stream)

    def validate_input(self, data: Sequence[float]) -> Sequence[float]:
        """Validate a sufficiently long, finite numeric price sequence."""
        if len(data) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self.required_bars} "
                f"bars; received {len(data)}."
            )
        for value in data:
            self._validate_price(value)
        return data

    def on_reset(self) -> None:
        """Clear retained streaming prices during reset."""
        self._price_stream.clear()

    def on_stream_update(self, price: float, result: ResultT) -> None:
        """Run after a streaming price produces a momentum result."""
        return None

    @staticmethod
    def _validate_period(period: int) -> None:
        """Validate a positive integral momentum period."""
        if isinstance(period, bool) or not isinstance(period, int) or period < 1:
            raise ValueError("period must be a positive integer.")

    @staticmethod
    def _validate_price(value: object) -> float:
        """Validate and normalize one finite numeric price."""
        if isinstance(value, bool) or not isinstance(value, Real):
            raise InvalidPriceSeriesError("prices must be numeric values.")
        price = float(value)
        if price != price or price in (float("inf"), float("-inf")):
            raise InvalidPriceSeriesError("prices must be finite values.")
        return price


__all__ = ["BaseMomentumIndicator", "ResultT"]
