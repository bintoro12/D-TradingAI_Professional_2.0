"""Shared contracts and validation for volatility indicators."""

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

type OHLCBar = tuple[float, float, float]
type OHLCSeries = Sequence[OHLCBar]

ResultT = TypeVar("ResultT", bound=IndicatorResult)


class BaseVolatilityIndicator[ResultT: IndicatorResult](
    Indicator[OHLCSeries, ResultT],
    ABC,
):
    """Provide OHLC validation and lifecycle support for volatility indicators.

    Args:
        metadata: Immutable metadata that describes the concrete indicator.
        period: Positive number of bars in the indicator's smoothing window.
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
        """Initialize shared volatility-indicator state."""
        self._validate_period(period)
        super().__init__(metadata=metadata, config=config, cache=cache)
        self._period = period
        self._bar_stream: deque[OHLCBar] = deque()

    @property
    def period(self) -> int:
        """Return the configured smoothing period."""
        return self._period

    @property
    def required_bars(self) -> int:
        """Return the smallest raw-bar count needed for a result."""
        return max(
            self.period,
            self.metadata.minimum_bars,
            self.config.warmup_bars,
        )

    @property
    def stream_bars(self) -> tuple[OHLCBar, ...]:
        """Return an immutable snapshot of accepted streaming bars."""
        return tuple(self._bar_stream)

    @property
    def stream_bar_count(self) -> int:
        """Return the number of accepted streaming bars."""
        return len(self._bar_stream)

    def validate_input(self, data: OHLCSeries) -> OHLCSeries:
        """Validate a batch OHLC sequence.

        Args:
            data: Ordered ``(high, low, close)`` bars.

        Returns:
            The validated input sequence.

        Raises:
            InvalidPriceSeriesError: If an OHLC bar is malformed or non-finite.
            NotEnoughBarsError: If there are fewer than ``required_bars`` bars.
        """
        if len(data) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} bars; received {len(data)}."
            )
        for bar in data:
            self._validate_bar(bar)
        return data

    def reset_stream(self) -> None:
        """Discard bars retained exclusively for streaming calculations."""
        self._bar_stream.clear()

    def on_reset(self) -> None:
        """Clear retained OHLC bars during the shared reset lifecycle hook."""
        self.reset_stream()

    def on_stream_update(self, bar: OHLCBar, result: ResultT) -> None:
        """Run after a streaming OHLC bar produces a volatility result.

        Args:
            bar: Newly accepted validated OHLC bar.
            result: Volatility result produced from the stream.
        """
        return None

    @staticmethod
    def _validate_period(period: int) -> None:
        """Validate a positive integral smoothing period.

        Args:
            period: Candidate period value.

        Raises:
            ValueError: If ``period`` is not a positive integer.
        """
        if isinstance(period, bool) or not isinstance(period, int) or period < 1:
            raise ValueError("period must be a positive integer.")

    @classmethod
    def _validate_bar(cls, bar: object) -> OHLCBar:
        """Validate and normalize one ``(high, low, close)`` bar.

        Args:
            bar: Candidate OHLC bar.

        Returns:
            A normalized immutable OHLC bar.

        Raises:
            InvalidPriceSeriesError: If the bar is malformed or inconsistent.
        """
        if not isinstance(bar, tuple) or len(bar) != 3:
            raise InvalidPriceSeriesError(
                "each bar must be a (high, low, close) tuple."
            )
        high = cls._validate_price(bar[0], "high")
        low = cls._validate_price(bar[1], "low")
        close = cls._validate_price(bar[2], "close")
        if high < low:
            raise InvalidPriceSeriesError("high must be greater than or equal to low.")
        if close < low or close > high:
            raise InvalidPriceSeriesError("close must be between low and high.")
        return high, low, close

    @staticmethod
    def _validate_price(value: object, field_name: str) -> float:
        """Validate and normalize one finite OHLC price value."""
        if isinstance(value, bool) or not isinstance(value, Real):
            raise InvalidPriceSeriesError(f"{field_name} must be numeric.")
        price = float(value)
        if price != price or price in (float("inf"), float("-inf")):
            raise InvalidPriceSeriesError(f"{field_name} must be finite.")
        return price


__all__ = ["BaseVolatilityIndicator", "OHLCBar", "OHLCSeries", "ResultT"]
