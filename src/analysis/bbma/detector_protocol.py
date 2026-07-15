"""Strongly typed callable and input protocols for independent BBMA detectors."""

from __future__ import annotations

from typing import Protocol, TypeVar, runtime_checkable

from src.analysis.bbma.contracts import Direction
from src.analysis.bbma.detector_result import BBMADetectorResult
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


class ExtremeDetectorContext(Protocol):
    """Describe only the inputs read by the Extreme detector."""

    @property
    def reference_value(self) -> float: ...

    @property
    def bollinger_bands(self) -> BollingerBandsResult | None: ...

    @property
    def ema(self) -> IndicatorResult | None: ...


class MomentumDetectorContext(Protocol):
    """Describe only the inputs read by the Momentum detector."""

    @property
    def momentum(self) -> IndicatorResult | None: ...

    @property
    def bollinger_bands(self) -> BollingerBandsResult | None: ...

    @property
    def ema(self) -> IndicatorResult | None: ...


class MHVDetectorContext(Protocol):
    """Describe only the inputs read by the MHV detector."""

    @property
    def open(self) -> float: ...

    @property
    def high(self) -> float: ...

    @property
    def low(self) -> float: ...

    @property
    def close(self) -> float: ...

    @property
    def bollinger_bands(self) -> BollingerBandsResult | None: ...

    @property
    def ema(self) -> IndicatorResult | None: ...


class ReentryDetectorContext(MHVDetectorContext, Protocol):
    """Describe the market and prior-state inputs read by Reentry detection."""

    @property
    def prior_direction(self) -> Direction | None: ...

    @property
    def prior_state_id(self) -> str | None: ...

    @property
    def prior_context_age(self) -> int | None: ...


ContextT_contra = TypeVar("ContextT_contra", contravariant=True)
SignalT_co = TypeVar("SignalT_co", bound=BBMADetectorResult, covariant=True)


@runtime_checkable
class BBMADetector(Protocol[ContextT_contra, SignalT_co]):
    """Define the common stateless invocation contract of a BBMA detector."""

    def detect(self, context: ContextT_contra) -> SignalT_co:
        """Evaluate one compatible context and return one immutable signal."""
        ...


__all__ = [
    "BBMADetector",
    "ExtremeDetectorContext",
    "MHVDetectorContext",
    "MomentumDetectorContext",
    "ReentryDetectorContext",
]
