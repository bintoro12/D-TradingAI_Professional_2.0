"""Immutable detector-specific projections of the unified BBMA context."""

from __future__ import annotations

from dataclasses import dataclass

from src.analysis.bbma.context import BBMAContext
from src.analysis.bbma.contracts import Direction
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


def _require_context(context: object) -> BBMAContext:
    """Return a unified context or reject the view-boundary violation."""
    if not isinstance(context, BBMAContext):
        raise TypeError("context must be a BBMAContext.")
    return context


@dataclass(frozen=True, slots=True)
class ExtremeContextView:
    """Expose exactly the unified inputs read by ``ExtremeDetector``."""

    reference_value: float
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None

    @classmethod
    def from_context(cls, context: BBMAContext) -> ExtremeContextView:
        """Project an Extreme view without copying borrowed result contracts."""
        source = _require_context(context)
        return cls(source.reference_value, source.bollinger_bands, source.ema)


@dataclass(frozen=True, slots=True)
class MomentumContextView:
    """Expose exactly the unified inputs read by ``MomentumDetector``."""

    momentum: IndicatorResult | None
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None

    @classmethod
    def from_context(cls, context: BBMAContext) -> MomentumContextView:
        """Project a Momentum view while preserving result identity."""
        source = _require_context(context)
        return cls(source.momentum, source.bollinger_bands, source.ema)


@dataclass(frozen=True, slots=True)
class MHVContextView:
    """Expose exactly the candle and indicator inputs read by ``MHVDetector``."""

    open: float
    high: float
    low: float
    close: float
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None

    @classmethod
    def from_context(cls, context: BBMAContext) -> MHVContextView:
        """Project an MHV view without recalculating candle or indicator data."""
        source = _require_context(context)
        candle = source.candle
        return cls(
            candle.open,
            candle.high,
            candle.low,
            candle.close,
            source.bollinger_bands,
            source.ema,
        )


@dataclass(frozen=True, slots=True)
class ReentryContextView:
    """Expose Reentry inputs, including caller-owned prior-state metadata."""

    open: float
    high: float
    low: float
    close: float
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None
    prior_direction: Direction | None
    prior_state_id: str | None
    prior_context_age: int | None

    @classmethod
    def from_context(
        cls,
        context: BBMAContext,
        *,
        prior_direction: Direction | None,
        prior_state_id: str | None,
        prior_context_age: int | None,
    ) -> ReentryContextView:
        """Project Reentry data without inferring or validating prior state."""
        source = _require_context(context)
        candle = source.candle
        return cls(
            candle.open,
            candle.high,
            candle.low,
            candle.close,
            source.bollinger_bands,
            source.ema,
            prior_direction,
            prior_state_id,
            prior_context_age,
        )


@dataclass(frozen=True, slots=True)
class BBMADetectorContextViews:
    """Contain deterministic detector projections of one unified context."""

    extreme: ExtremeContextView
    momentum: MomentumContextView
    mhv: MHVContextView
    reentry: ReentryContextView

    @classmethod
    def from_context(
        cls,
        context: BBMAContext,
        *,
        prior_direction: Direction | None,
        prior_state_id: str | None,
        prior_context_age: int | None,
    ) -> BBMADetectorContextViews:
        """Create all views without executing detectors or transforming inputs."""
        source = _require_context(context)
        return cls(
            extreme=ExtremeContextView.from_context(source),
            momentum=MomentumContextView.from_context(source),
            mhv=MHVContextView.from_context(source),
            reentry=ReentryContextView.from_context(
                source,
                prior_direction=prior_direction,
                prior_state_id=prior_state_id,
                prior_context_age=prior_context_age,
            ),
        )


__all__ = [
    "BBMADetectorContextViews",
    "ExtremeContextView",
    "MHVContextView",
    "MomentumContextView",
    "ReentryContextView",
]
