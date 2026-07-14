"""Abstract foundation for moving-average indicators."""

from __future__ import annotations

from abc import ABC
from collections import deque
from collections.abc import Sequence
from numbers import Real
from typing import TypeVar

from ..base import Indicator as BaseIndicator
from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from ..metadata import IndicatorMetadata
from ..result import IndicatorResult


ResultT = TypeVar("ResultT", bound=IndicatorResult)


class BaseMovingAverage(BaseIndicator[Sequence[float], ResultT], ABC):
    """Provide shared lifecycle, validation, and streaming support for MAs.

    This class deliberately contains no moving-average formula. Concrete
    implementations such as SMA, EMA, WMA, HMA, and RMA implement the
    calculation template inherited from :class:`BaseIndicator` while using the
    protected helpers supplied here.

    Args:
        metadata: Immutable metadata that describes the concrete indicator.
        period: Positive number of bars in the moving-average window.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
    """

    def __init__(
        self,
        *,
        metadata: IndicatorMetadata,
        period: int,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[ResultT] | None = None,
    ) -> None:
        """Initialize common moving-average state."""
        self._validate_period(period)
        super().__init__(metadata=metadata, config=config, cache=cache)
        self._period = period
        self._price_stream: deque[float] = deque()

    @property
    def period(self) -> int:
        """Return the moving-average window length."""
        return self._period

    @property
    def required_bars(self) -> int:
        """Return the smallest valid calculation input length."""
        return max(
            self._period,
            self.metadata.minimum_bars,
            self.config.warmup_bars,
        )

    @property
    def stream_values(self) -> tuple[float, ...]:
        """Return a stable snapshot of prices received through streaming input."""
        return tuple(self._price_stream)

    @property
    def stream_value_count(self) -> int:
        """Return the number of prices retained for streaming calculations."""
        return len(self._price_stream)

    def validate_input(self, data: Sequence[float]) -> Sequence[float]:
        """Validate that a calculation input is a sufficiently long price series.

        Args:
            data: Ordered numeric prices supplied to a calculation.

        Returns:
            The validated input sequence.

        Raises:
            InvalidPriceSeriesError: If data is not a numeric price sequence.
            NotEnoughBarsError: If data has fewer than :attr:`required_bars`.
        """
        self._validate_price_series(data)

        if len(data) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} bars; received {len(data)}."
            )

        return data

    def update_price(
        self,
        value: float,
        *,
        use_cache: bool = True,
    ) -> ResultT:
        """Process one streaming price after enough values have accumulated.

        Args:
            value: Latest numeric price.
            use_cache: Whether the calculation may use the result cache.

        Returns:
            The moving-average result for the accumulated price stream.

        Raises:
            InvalidPriceSeriesError: If ``value`` is not a finite numeric price.
            NotEnoughBarsError: If the stream has not reached its warmup length.
        """
        price = self._validate_price(value)
        self._price_stream.append(price)

        if len(self._price_stream) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received "
                f"{len(self._price_stream)}."
            )

        result = self.calculate(tuple(self._price_stream), use_cache=use_cache)
        self.on_stream_update(price, result)
        return result

    def reset_stream(self) -> None:
        """Discard prices retained exclusively for streaming calculations."""
        self._price_stream.clear()

    def on_reset(self) -> None:
        """Clear moving-average streaming state during a lifecycle reset."""
        self.reset_stream()

    def on_stream_update(self, value: float, result: ResultT) -> None:
        """Run after a streaming price produces a moving-average result.

        Args:
            value: Newly accepted stream price.
            result: Result calculated from the complete retained stream.
        """

    @staticmethod
    def _validate_period(period: int) -> None:
        """Validate a moving-average period before storing it."""
        if isinstance(period, bool) or not isinstance(period, int) or period < 1:
            raise ValueError("period must be a positive integer.")

    @classmethod
    def _validate_price_series(cls, values: Sequence[float]) -> None:
        """Validate every value in a candidate price series."""
        if isinstance(values, (str, bytes)):
            raise InvalidPriceSeriesError("prices must be a numeric sequence.")

        for value in values:
            cls._validate_price(value)

    @staticmethod
    def _validate_price(value: object) -> float:
        """Validate and normalize one finite numeric price."""
        if isinstance(value, bool) or not isinstance(value, Real):
            raise InvalidPriceSeriesError("prices must be numeric values.")

        price = float(value)
        if price != price or price in (float("inf"), float("-inf")):
            raise InvalidPriceSeriesError("prices must be finite values.")

        return price

    def _window(self, values: Sequence[float]) -> tuple[float, ...]:
        """Return the newest period-sized window from validated values.

        Args:
            values: Validated price sequence with enough values.

        Returns:
            A tuple containing the newest :attr:`period` prices.
        """
        if len(values) < self._period:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self._period} bars; "
                f"received {len(values)}."
            )

        return tuple(float(value) for value in values[-self._period :])

    def _stream_window(self) -> tuple[float, ...]:
        """Return the newest period-sized window from retained stream prices."""
        return self._window(tuple(self._price_stream))

    def _is_warmed_up(self, values: Sequence[float]) -> bool:
        """Return whether a sequence has enough values for calculation."""
        return len(values) >= self.required_bars


__all__ = [
    "BaseMovingAverage",
    "ResultT",
]
