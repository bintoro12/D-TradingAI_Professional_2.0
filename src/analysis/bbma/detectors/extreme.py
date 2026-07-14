"""Independent BBMA Extreme setup detector.

The detector consumes completed indicator results and an engine-supplied price
reference. It does not calculate indicators, inspect raw candles, call other
detectors, or assign a trade score.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite

from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


class Direction(StrEnum):
    """Represent the directional interpretation of a BBMA setup."""

    BUY = "buy"
    SELL = "sell"
    NEUTRAL = "neutral"


class SignalState(StrEnum):
    """Represent the availability and detection state of one setup."""

    DETECTED = "detected"
    NOT_DETECTED = "not_detected"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class ExtremeDetectorConfig:
    """Configure deterministic, domain-approved Extreme predicates.

    The default relations provide a neutral mechanical interpretation of an
    outer-band extreme: a buy candidate is at or below the lower band and a
    sell candidate is at or above the upper band. Whether an EMA relationship
    is required is explicitly configurable and must be domain approved by the
    strategy owner.

    Args:
        rule_set_id: Versioned identifier for the approved predicate set.
        band_tolerance: Non-negative allowed distance beyond an outer band.
        require_ema_confirmation: Whether buy/sell candidates must also be on
            their respective side of the supplied EMA result.
    """

    rule_set_id: str
    band_tolerance: float = 0.0
    require_ema_confirmation: bool = False

    def __post_init__(self) -> None:
        """Validate deterministic configuration boundaries."""
        if not self.rule_set_id.strip():
            raise ValueError("rule_set_id must not be blank.")
        if not isfinite(self.band_tolerance) or self.band_tolerance < 0.0:
            raise ValueError("band_tolerance must be finite and non-negative.")


@dataclass(frozen=True, slots=True)
class ExtremeContext:
    """Provide the stable indicator-result inputs required by Extreme detection.

    Args:
        reference_value: Engine-supplied scalar reference aligned with the
            supplied results. It is not a raw candle and is not transformed by
            this detector.
        bollinger_bands: Completed Bollinger Bands indicator result.
        ema: Completed EMA indicator result when EMA confirmation is required.
    """

    reference_value: float
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None = None

    def __post_init__(self) -> None:
        """Validate the finite scalar reference without modifying inputs."""
        if not isfinite(self.reference_value):
            raise ValueError("reference_value must be finite.")


@dataclass(frozen=True, slots=True)
class ExtremeSignal:
    """Return the immutable outcome of one independent Extreme evaluation.

    Args:
        state: Detection availability and outcome.
        direction: Setup direction, neutral when not actionable.
        rule_ids: Stable identifiers for predicates evaluated by this detector.
        evidence_ids: Stable references to context and indicator-result fields.
        reasons: Stable diagnostic codes in deterministic order.
    """

    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Enforce stable result-contract invariants."""
        if self.state is SignalState.DETECTED and self.direction is Direction.NEUTRAL:
            raise ValueError(
                "detected Extreme signals require a non-neutral direction."
            )
        if (
            self.state is not SignalState.DETECTED
            and self.direction is not Direction.NEUTRAL
        ):
            raise ValueError("non-detected Extreme signals require neutral direction.")
        if not self.rule_ids:
            raise ValueError("Extreme signals require at least one rule identifier.")


class ExtremeDetector:
    """Detect configured outer-band extremes from completed indicator results.

    Evaluation is O(1), side-effect free, and deterministic. The detector is
    intentionally independent: it neither invokes other BBMA detectors nor
    validates, scores, or executes its result.

    Args:
        config: Immutable, domain-approved detection configuration.
    """

    def __init__(self, config: ExtremeDetectorConfig) -> None:
        """Initialize an Extreme detector with immutable configuration."""
        self._config = config

    @property
    def config(self) -> ExtremeDetectorConfig:
        """Return the immutable detection configuration."""
        return self._config

    def detect(self, context: ExtremeContext) -> ExtremeSignal:
        """Evaluate one completed BBMA context.

        Args:
            context: Engine-supplied indicator-result context.

        Returns:
            A detected, non-detected, or unavailable immutable Extreme signal.
        """
        bands = context.bollinger_bands
        if bands is None:
            return self._unavailable("MISSING_BOLLINGER_BANDS")

        lower_band = self._latest_value(bands.lower_band)
        upper_band = self._latest_value(bands.upper_band)
        if lower_band is None or upper_band is None:
            return self._unavailable("UNAVAILABLE_BOLLINGER_BAND_VALUE")
        if upper_band < lower_band:
            return self._unavailable("INVALID_BOLLINGER_BAND_ORDER")

        ema_value: float | None = None
        if self.config.require_ema_confirmation:
            if context.ema is None:
                return self._unavailable("MISSING_EMA")
            ema_value = self._latest_value(context.ema.values)
            if ema_value is None:
                return self._unavailable("UNAVAILABLE_EMA_VALUE")

        reference = context.reference_value
        buy_match = reference <= lower_band + self.config.band_tolerance
        sell_match = reference >= upper_band - self.config.band_tolerance
        if ema_value is not None:
            buy_match = buy_match and reference <= ema_value
            sell_match = sell_match and reference >= ema_value

        if buy_match and sell_match:
            return self._unavailable("DIRECTION_CONFLICT")
        if buy_match:
            return self._detected(Direction.BUY)
        if sell_match:
            return self._detected(Direction.SELL)
        return ExtremeSignal(
            state=SignalState.NOT_DETECTED,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(ema_value is not None),
            reasons=("NO_EXTREME",),
        )

    def __repr__(self) -> str:
        """Return a concise, configuration-aware developer representation."""
        return f"ExtremeDetector(rule_set_id={self.config.rule_set_id!r})"

    def _detected(self, direction: Direction) -> ExtremeSignal:
        """Build a detected signal with stable evidence and reason codes."""
        return ExtremeSignal(
            state=SignalState.DETECTED,
            direction=direction,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(self.config.require_ema_confirmation),
            reasons=("EXTREME_DETECTED",),
        )

    def _unavailable(self, reason: str) -> ExtremeSignal:
        """Build an unavailable signal without attempting a fallback calculation."""
        return ExtremeSignal(
            state=SignalState.UNAVAILABLE,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=(),
            reasons=(reason,),
        )

    @staticmethod
    def _latest_value(value: object) -> float | None:
        """Return the latest finite scalar from an indicator result field."""
        if isinstance(value, float):
            return value if isfinite(value) else None
        if isinstance(value, tuple) and value:
            latest = value[-1]
            if isinstance(latest, float) and isfinite(latest):
                return latest
        return None

    @staticmethod
    def _evidence_ids(ema_required: bool) -> tuple[str, ...]:
        """Return deterministic references to the consumed result fields."""
        identifiers = (
            "context.reference_value",
            "bollinger_bands.lower_band",
            "bollinger_bands.upper_band",
        )
        return identifiers + (("ema.values",) if ema_required else ())


__all__ = [
    "Direction",
    "ExtremeContext",
    "ExtremeDetector",
    "ExtremeDetectorConfig",
    "ExtremeSignal",
    "SignalState",
]
