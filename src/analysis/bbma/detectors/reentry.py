"""Independent BBMA Reentry setup detector.

The detector consumes a completed candle, completed Bollinger Band and EMA
results, and an explicit prior-state reference. It does not calculate
indicators, reconstruct history, call detectors, validate, or score signals.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from src.analysis.bbma.contracts import (
    BBMA_CONTRACT_VERSION,
    BBMAContextIdentity,
    BBMASignalPayload,
    Direction,
    EvidenceId,
    LegacyBBMASignalPayload,
    ReasonCode,
    SignalState,
    payload_contract_version,
    validate_signal_contract,
)
from src.analysis.bbma.detector_protocol import ReentryDetectorContext
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


class LegacyReentrySignalPayload(LegacyBBMASignalPayload):
    """Accept the Reentry extension from a pre-versioning payload."""

    prior_state_id: str | None


class ReentrySignalPayload(BBMASignalPayload):
    """Extend the established signal payload with its prior-state reference."""

    prior_state_id: str | None


@dataclass(frozen=True, slots=True)
class ReentryDetectorConfig:
    """Configure deterministic, domain-approved Reentry predicates.

    Args:
        rule_set_id: Versioned identifier for the approved predicate set.
        enabled: Whether this rule set is enabled.
        semantics_approved: Whether the strategy owner approved its semantics.
        maximum_context_age: Inclusive maximum age of the supplied prior state.
        touch_tolerance: Non-negative tolerance for an EMA touch.
        minimum_body_ratio: Inclusive directional body-to-range confirmation.
        doji_ratio: Inclusive body-to-range ratio treated as a neutral doji.
    """

    rule_set_id: str
    enabled: bool = False
    semantics_approved: bool = False
    maximum_context_age: int = 1
    touch_tolerance: float = 0.0
    minimum_body_ratio: float = 0.0
    doji_ratio: float = 0.0

    def __post_init__(self) -> None:
        """Validate immutable configuration boundaries."""
        if not self.rule_set_id.strip():
            raise ValueError("rule_set_id must not be blank.")
        if self.maximum_context_age < 0:
            raise ValueError("maximum_context_age must be non-negative.")
        if not isfinite(self.touch_tolerance) or self.touch_tolerance < 0.0:
            raise ValueError("touch_tolerance must be finite and non-negative.")
        for name, value in (
            ("minimum_body_ratio", self.minimum_body_ratio),
            ("doji_ratio", self.doji_ratio),
        ):
            if not isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be finite and within [0, 1].")
        if self.doji_ratio > self.minimum_body_ratio:
            raise ValueError("doji_ratio must not exceed minimum_body_ratio.")


@dataclass(frozen=True, slots=True)
class ReentryContext:
    """Provide completed inputs and an explicit approved prior-state reference."""

    open: float
    high: float
    low: float
    close: float
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None
    prior_direction: Direction | None
    prior_state_id: str | None
    prior_context_age: int | None
    identity: BBMAContextIdentity | None = None


@dataclass(frozen=True, slots=True)
class ReentrySignal:
    """Return one immutable Reentry outcome with its prior-state reference."""

    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    prior_state_id: str | None
    reasons: tuple[str, ...] = ()
    contract_version: str = BBMA_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Enforce established signal and Reentry reference invariants."""
        validate_signal_contract(
            contract_version=self.contract_version,
            state=self.state,
            direction=self.direction,
            rule_ids=self.rule_ids,
        )
        if self.state is SignalState.DETECTED and not self.prior_state_id:
            raise ValueError(
                "detected Reentry signals require a prior-state reference."
            )

    def to_dict(self) -> ReentrySignalPayload:
        """Serialize to the established fields plus the prior-state reference."""
        return {
            "contract_version": self.contract_version,
            "state": self.state.value,
            "direction": self.direction.value,
            "rule_ids": list(self.rule_ids),
            "evidence_ids": list(self.evidence_ids),
            "prior_state_id": self.prior_state_id,
            "reasons": list(self.reasons),
        }

    @classmethod
    def from_dict(
        cls, payload: ReentrySignalPayload | LegacyReentrySignalPayload
    ) -> ReentrySignal:
        """Deserialize a payload while reapplying all invariants."""
        return cls(
            state=SignalState(payload["state"]),
            direction=Direction(payload["direction"]),
            rule_ids=tuple(payload["rule_ids"]),
            evidence_ids=tuple(payload["evidence_ids"]),
            prior_state_id=payload["prior_state_id"],
            reasons=tuple(payload["reasons"]),
            contract_version=payload_contract_version(payload),
        )


class ReentryDetector:
    """Detect configured Reentry setups in deterministic constant time."""

    def __init__(self, config: ReentryDetectorConfig) -> None:
        """Initialize the stateless detector with immutable configuration."""
        self._config = config

    @property
    def config(self) -> ReentryDetectorConfig:
        """Return the immutable Reentry configuration."""
        return self._config

    def detect(self, context: ReentryDetectorContext) -> ReentrySignal:
        """Evaluate a completed candle against supplied context and confirmation."""
        if not self.config.enabled:
            return self._unavailable("REENTRY_DISABLED")
        if not self.config.semantics_approved:
            return self._unavailable("REENTRY_SEMANTICS_UNAPPROVED")
        if context.prior_direction is None or not context.prior_state_id:
            return self._unavailable("MISSING_PRIOR_STATE")
        if context.prior_direction is Direction.NEUTRAL:
            return self._unavailable(
                ReasonCode.DIRECTION_CONFLICT, context.prior_state_id
            )
        if context.prior_context_age is None or context.prior_context_age < 0:
            return self._unavailable("INVALID_PRIOR_CONTEXT_AGE")
        if context.prior_context_age > self.config.maximum_context_age:
            return self._not_detected(context, "PRIOR_CONTEXT_EXPIRED")

        candle = (context.open, context.high, context.low, context.close)
        if not all(isinstance(value, float) and isfinite(value) for value in candle):
            return self._unavailable(
                ReasonCode.INVALID_CANDLE_VALUE, context.prior_state_id
            )
        if context.high < context.low:
            return self._unavailable(
                ReasonCode.INVALID_CANDLE_RANGE, context.prior_state_id
            )
        if not context.low <= context.open <= context.high or not (
            context.low <= context.close <= context.high
        ):
            return self._unavailable(
                ReasonCode.INVALID_CANDLE_ORDER, context.prior_state_id
            )
        candle_range = context.high - context.low
        if candle_range == 0.0:
            return self._unavailable(
                ReasonCode.ZERO_CANDLE_RANGE, context.prior_state_id
            )

        bands = self._bands(context.bollinger_bands)
        if bands is None:
            return self._unavailable(
                ReasonCode.MISSING_OR_INVALID_BOLLINGER_RESULT,
                context.prior_state_id,
            )
        lower_band, middle_band, upper_band = bands
        if not lower_band <= middle_band <= upper_band:
            return self._unavailable(
                ReasonCode.INVALID_BOLLINGER_BAND_ORDER, context.prior_state_id
            )
        ema_value = self._result_value(context.ema)
        if ema_value is None:
            return self._unavailable(
                ReasonCode.MISSING_OR_INVALID_EMA_RESULT, context.prior_state_id
            )

        body_ratio = abs(context.close - context.open) / candle_range
        if body_ratio <= self.config.doji_ratio:
            return self._not_detected(context, ReasonCode.DOJI_CANDLE)
        if body_ratio < self.config.minimum_body_ratio:
            return self._not_detected(context, "NO_REENTRY_CONFIRMATION")

        bullish_context = (
            context.prior_direction is Direction.BUY
            and lower_band <= ema_value <= middle_band
            and context.low >= lower_band
        )
        bearish_context = (
            context.prior_direction is Direction.SELL
            and middle_band <= ema_value <= upper_band
            and context.high <= upper_band
        )
        bullish_touch = (
            context.low <= ema_value + self.config.touch_tolerance
            and context.high >= ema_value
        )
        bearish_touch = (
            context.high >= ema_value - self.config.touch_tolerance
            and context.low <= ema_value
        )
        bullish_confirmation = (
            context.close > context.open and context.close >= ema_value
        )
        bearish_confirmation = (
            context.close < context.open and context.close <= ema_value
        )

        bullish = bullish_context and bullish_touch and bullish_confirmation
        bearish = bearish_context and bearish_touch and bearish_confirmation
        if bullish and bearish:
            return self._unavailable(
                ReasonCode.DIRECTION_CONFLICT, context.prior_state_id
            )
        if bullish:
            return self._detected(context, Direction.BUY)
        if bearish:
            return self._detected(context, Direction.SELL)
        if not bullish_context and not bearish_context:
            return self._not_detected(context, "NO_REENTRY_CONTEXT")
        if not bullish_touch and not bearish_touch:
            return self._not_detected(context, "NO_REENTRY_TOUCH")
        return self._not_detected(context, "NO_REENTRY_CONFIRMATION")

    def __repr__(self) -> str:
        """Return a concise developer representation."""
        return f"ReentryDetector(rule_set_id={self.config.rule_set_id!r})"

    def _detected(
        self, context: ReentryDetectorContext, direction: Direction
    ) -> ReentrySignal:
        """Build a detected signal with its explicit prior-state reference."""
        return ReentrySignal(
            state=SignalState.DETECTED,
            direction=direction,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(),
            prior_state_id=context.prior_state_id,
            reasons=("REENTRY_DETECTED",),
        )

    def _not_detected(
        self, context: ReentryDetectorContext, reason: str
    ) -> ReentrySignal:
        """Build an available neutral result with stable evidence."""
        return ReentrySignal(
            state=SignalState.NOT_DETECTED,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(),
            prior_state_id=context.prior_state_id,
            reasons=(reason,),
        )

    def _unavailable(
        self, reason: str, prior_state_id: str | None = None
    ) -> ReentrySignal:
        """Build an unavailable result without fallback calculation."""
        return ReentrySignal(
            state=SignalState.UNAVAILABLE,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=(),
            prior_state_id=prior_state_id,
            reasons=(reason,),
        )

    @staticmethod
    def _evidence_ids() -> tuple[str, ...]:
        """Return deterministic references to all consumed fields."""
        return (
            "prior_state.id",
            "prior_state.direction",
            "prior_state.age",
            EvidenceId.CANDLE_OPEN,
            EvidenceId.CANDLE_HIGH,
            EvidenceId.CANDLE_LOW,
            EvidenceId.CANDLE_CLOSE,
            EvidenceId.BOLLINGER_LOWER,
            EvidenceId.BOLLINGER_MIDDLE,
            EvidenceId.BOLLINGER_UPPER,
            EvidenceId.EMA_VALUES,
        )

    @staticmethod
    def _bands(
        result: BollingerBandsResult | None,
    ) -> tuple[float, float, float] | None:
        """Return latest finite ordered-band candidates from a completed result."""
        if not isinstance(result, BollingerBandsResult) or not result.succeeded:
            return None
        lower = ReentryDetector._latest_value(result.lower_band)
        middle = ReentryDetector._latest_value(result.middle_band)
        upper = ReentryDetector._latest_value(result.upper_band)
        if lower is None or middle is None or upper is None:
            return None
        return lower, middle, upper

    @staticmethod
    def _result_value(result: IndicatorResult | None) -> float | None:
        """Return the latest finite value from a successful completed result."""
        if not isinstance(result, IndicatorResult) or not result.succeeded:
            return None
        return ReentryDetector._latest_value(result.values)

    @staticmethod
    def _latest_value(value: object) -> float | None:
        """Return a finite scalar or final tuple item without calculation."""
        if isinstance(value, float):
            return value if isfinite(value) else None
        if isinstance(value, tuple) and value:
            latest = value[-1]
            if isinstance(latest, float) and isfinite(latest):
                return latest
        return None


__all__ = [
    "ReentryContext",
    "ReentryDetector",
    "ReentryDetectorConfig",
    "ReentrySignal",
    "ReentrySignalPayload",
]
