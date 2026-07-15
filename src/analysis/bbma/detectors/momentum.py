"""Independent BBMA Momentum setup detector.

The detector evaluates completed indicator results only. It does not calculate
indicators, access raw candles, invoke another detector, validate signals, or
produce a score.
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
from src.analysis.bbma.detector_protocol import MomentumDetectorContext
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult

type MomentumSignalPayload = BBMASignalPayload
type LegacyMomentumSignalPayload = LegacyBBMASignalPayload


@dataclass(frozen=True, slots=True)
class MomentumDetectorConfig:
    """Configure deterministic, domain-approved momentum predicates.

    A positive momentum result at or above ``bullish_threshold`` is a bullish
    candidate; a negative result at or below ``-bearish_threshold`` is bearish.
    EMA-to-middle-band confirmation is separately configurable because its
    strategy meaning requires domain approval.

    Args:
        rule_set_id: Versioned identifier for the approved predicate set.
        bullish_threshold: Non-negative bullish momentum threshold.
        bearish_threshold: Non-negative magnitude of the bearish threshold.
        require_ema_confirmation: Require EMA to be on the corresponding side
            of the completed Bollinger middle band.
    """

    rule_set_id: str
    bullish_threshold: float
    bearish_threshold: float
    require_ema_confirmation: bool = True

    def __post_init__(self) -> None:
        """Validate thresholds and the versioned rule-set identifier."""
        if not self.rule_set_id.strip():
            raise ValueError("rule_set_id must not be blank.")
        for name, value in (
            ("bullish_threshold", self.bullish_threshold),
            ("bearish_threshold", self.bearish_threshold),
        ):
            if not isfinite(value) or value < 0.0:
                raise ValueError(f"{name} must be finite and non-negative.")


@dataclass(frozen=True, slots=True)
class MomentumContext:
    """Provide stable completed indicator results for momentum detection.

    Args:
        momentum: Completed indicator result whose configured output represents
            the approved momentum measure.
        bollinger_bands: Completed Bollinger Bands result used for the middle
            band when EMA confirmation is enabled.
        ema: Completed EMA result when EMA confirmation is enabled.
    """

    momentum: IndicatorResult | None
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None = None
    identity: BBMAContextIdentity | None = None


@dataclass(frozen=True, slots=True)
class MomentumSignal:
    """Return the immutable outcome of one momentum evaluation.

    Args:
        state: Detection availability and outcome.
        direction: Setup direction, neutral unless the setup is detected.
        rule_ids: Stable identifiers for evaluated configuration rules.
        evidence_ids: Stable references to consumed indicator-result fields.
        reasons: Stable diagnostic codes in deterministic order.
    """

    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    reasons: tuple[str, ...] = ()
    contract_version: str = BBMA_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Enforce immutable signal-contract invariants."""
        validate_signal_contract(
            contract_version=self.contract_version,
            state=self.state,
            direction=self.direction,
            rule_ids=self.rule_ids,
        )

    def to_dict(self) -> MomentumSignalPayload:
        """Serialize the stable signal contract to JSON-compatible primitives."""
        return {
            "contract_version": self.contract_version,
            "state": self.state.value,
            "direction": self.direction.value,
            "rule_ids": list(self.rule_ids),
            "evidence_ids": list(self.evidence_ids),
            "reasons": list(self.reasons),
        }

    @classmethod
    def from_dict(
        cls, payload: MomentumSignalPayload | LegacyMomentumSignalPayload
    ) -> MomentumSignal:
        """Deserialize a signal payload while reapplying all invariants."""
        return cls(
            state=SignalState(payload["state"]),
            direction=Direction(payload["direction"]),
            rule_ids=tuple(payload["rule_ids"]),
            evidence_ids=tuple(payload["evidence_ids"]),
            reasons=tuple(payload["reasons"]),
            contract_version=payload_contract_version(payload),
        )


class MomentumDetector:
    """Detect configured momentum setups from completed indicator results.

    The detector operates in O(1) time for one completed context and retains no
    mutable market history. It is independent from every other BBMA component.

    Args:
        config: Immutable, domain-approved momentum configuration.
    """

    def __init__(self, config: MomentumDetectorConfig) -> None:
        """Initialize a detector with immutable configuration."""
        self._config = config

    @property
    def config(self) -> MomentumDetectorConfig:
        """Return the immutable momentum detection configuration."""
        return self._config

    def detect(self, context: MomentumDetectorContext) -> MomentumSignal:
        """Evaluate one completed indicator-result context.

        Args:
            context: Completed results selected and aligned by the BBMA engine.

        Returns:
            A deterministic detected, non-detected, or unavailable signal.
        """
        momentum_value = self._result_value(context.momentum)
        if momentum_value is None:
            return self._unavailable("MISSING_OR_INVALID_MOMENTUM_RESULT")

        ema_confirmed = True
        if self.config.require_ema_confirmation:
            middle_band = self._middle_band(context.bollinger_bands)
            ema_value = self._result_value(context.ema)
            if middle_band is None:
                return self._unavailable("MISSING_OR_INVALID_BOLLINGER_RESULT")
            if ema_value is None:
                return self._unavailable("MISSING_OR_INVALID_EMA_RESULT")
            bullish_confirmation = ema_value >= middle_band
            bearish_confirmation = ema_value <= middle_band
        else:
            bullish_confirmation = ema_confirmed
            bearish_confirmation = ema_confirmed

        bullish = (
            momentum_value >= self.config.bullish_threshold
            and bullish_confirmation
        )
        bearish = (
            momentum_value <= -self.config.bearish_threshold
            and bearish_confirmation
        )
        if bullish and bearish:
            return self._unavailable(ReasonCode.DIRECTION_CONFLICT)
        if bullish:
            return self._detected(Direction.BUY)
        if bearish:
            return self._detected(Direction.SELL)
        return MomentumSignal(
            state=SignalState.NOT_DETECTED,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(),
            reasons=("NO_MOMENTUM",),
        )

    def __repr__(self) -> str:
        """Return a concise developer representation."""
        return f"MomentumDetector(rule_set_id={self.config.rule_set_id!r})"

    def _detected(self, direction: Direction) -> MomentumSignal:
        """Build a detected signal with stable evidence and reason codes."""
        return MomentumSignal(
            state=SignalState.DETECTED,
            direction=direction,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(),
            reasons=("MOMENTUM_DETECTED",),
        )

    def _unavailable(self, reason: str) -> MomentumSignal:
        """Build an unavailable signal without computing fallback indicators."""
        return MomentumSignal(
            state=SignalState.UNAVAILABLE,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=(),
            reasons=(reason,),
        )

    def _evidence_ids(self) -> tuple[str, ...]:
        """Return deterministic references to consumed result fields."""
        identifiers = ("momentum.values",)
        if self.config.require_ema_confirmation:
            return identifiers + (EvidenceId.BOLLINGER_MIDDLE, EvidenceId.EMA_VALUES)
        return identifiers

    @staticmethod
    def _middle_band(result: BollingerBandsResult | None) -> float | None:
        """Return the latest finite middle-band value from a completed result."""
        if not isinstance(result, BollingerBandsResult):
            return None
        return MomentumDetector._latest_value(result.middle_band)

    @staticmethod
    def _result_value(result: IndicatorResult | None) -> float | None:
        """Return the latest finite scalar from a completed indicator result."""
        if not isinstance(result, IndicatorResult):
            return None
        return MomentumDetector._latest_value(result.values)

    @staticmethod
    def _latest_value(value: object) -> float | None:
        """Return a finite scalar or final finite tuple value without calculation."""
        if isinstance(value, float):
            return value if isfinite(value) else None
        if isinstance(value, tuple) and value:
            latest = value[-1]
            if isinstance(latest, float) and isfinite(latest):
                return latest
        return None


__all__ = [
    "Direction",
    "MomentumContext",
    "MomentumDetector",
    "MomentumDetectorConfig",
    "MomentumSignal",
    "MomentumSignalPayload",
    "SignalState",
]
