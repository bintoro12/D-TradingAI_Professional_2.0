"""Independent BBMA MHV setup detector.

The detector consumes one completed candle and completed indicator results. It
does not calculate indicators, inspect candle history, call another detector,
validate signals, or assign a score.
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
from src.analysis.bbma.detector_protocol import MHVDetectorContext
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


@dataclass(frozen=True, slots=True)
class MHVDetectorConfig:
    """Configure deterministic, domain-approved MHV rejection predicates.

    A configured candidate must cross an outer Bollinger band, close back
    inside it, satisfy the corresponding wick ratio, and stay within the body
    ratio limit. Optional EMA confirmation compares the completed candle close
    with the completed EMA value. These mechanics remain disabled until a
    strategy owner explicitly approves and enables the rule set.

    Args:
        rule_set_id: Versioned identifier for the configured predicate set.
        enabled: Whether evaluation of this rule set is enabled.
        semantics_approved: Whether a strategy owner approved these semantics.
        minimum_wick_ratio: Inclusive minimum directional wick-to-range ratio.
        maximum_body_ratio: Inclusive maximum body-to-range ratio.
        doji_ratio: Inclusive body-to-range ratio treated as a neutral doji.
        band_tolerance: Non-negative tolerance applied to outer-band crossings.
        require_ema_confirmation: Require close to be on the directional EMA side.
    """

    rule_set_id: str
    enabled: bool = False
    semantics_approved: bool = False
    minimum_wick_ratio: float = 0.25
    maximum_body_ratio: float = 0.5
    doji_ratio: float = 0.0
    band_tolerance: float = 0.0
    require_ema_confirmation: bool = False

    def __post_init__(self) -> None:
        """Validate finite configuration boundaries."""
        if not self.rule_set_id.strip():
            raise ValueError("rule_set_id must not be blank.")
        for name, value in (
            ("minimum_wick_ratio", self.minimum_wick_ratio),
            ("maximum_body_ratio", self.maximum_body_ratio),
            ("doji_ratio", self.doji_ratio),
        ):
            if not isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be finite and within [0, 1].")
        if not isfinite(self.band_tolerance) or self.band_tolerance < 0.0:
            raise ValueError("band_tolerance must be finite and non-negative.")
        if self.doji_ratio > self.maximum_body_ratio:
            raise ValueError("doji_ratio must not exceed maximum_body_ratio.")


@dataclass(frozen=True, slots=True)
class MHVContext:
    """Provide one completed candle and aligned completed indicator results.

    OHLC fields are immutable engine-supplied values for one completed candle;
    the detector neither reconstructs candles nor reads candle history.
    """

    open: float
    high: float
    low: float
    close: float
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None = None
    identity: BBMAContextIdentity | None = None


@dataclass(frozen=True, slots=True)
class MHVSignal:
    """Return the immutable outcome of one independent MHV evaluation."""

    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    reasons: tuple[str, ...] = ()
    contract_version: str = BBMA_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Enforce the frozen BBMA signal invariants."""
        validate_signal_contract(
            contract_version=self.contract_version,
            state=self.state,
            direction=self.direction,
            rule_ids=self.rule_ids,
        )

    def to_dict(self) -> BBMASignalPayload:
        """Serialize using the established detector signal payload contract."""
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
        cls, payload: BBMASignalPayload | LegacyBBMASignalPayload
    ) -> MHVSignal:
        """Deserialize a payload while reapplying signal invariants."""
        return cls(
            state=SignalState(payload["state"]),
            direction=Direction(payload["direction"]),
            rule_ids=tuple(payload["rule_ids"]),
            evidence_ids=tuple(payload["evidence_ids"]),
            reasons=tuple(payload["reasons"]),
            contract_version=payload_contract_version(payload),
        )


class MHVDetector:
    """Detect configured MHV rejection setups from completed inputs only.

    Evaluation is deterministic, stateless, side-effect free, and O(1) for one
    completed context.
    """

    def __init__(self, config: MHVDetectorConfig) -> None:
        """Initialize an MHV detector with immutable configuration."""
        self._config = config

    @property
    def config(self) -> MHVDetectorConfig:
        """Return the immutable MHV configuration."""
        return self._config

    def detect(self, context: MHVDetectorContext) -> MHVSignal:
        """Evaluate one completed candle and its aligned indicator results."""
        if not self.config.enabled:
            return self._unavailable("MHV_DISABLED")
        if not self.config.semantics_approved:
            return self._unavailable("MHV_SEMANTICS_UNAPPROVED")

        candle = (context.open, context.high, context.low, context.close)
        if not all(isinstance(value, float) and isfinite(value) for value in candle):
            return self._unavailable(ReasonCode.INVALID_CANDLE_VALUE)
        if context.high < context.low:
            return self._unavailable(ReasonCode.INVALID_CANDLE_RANGE)
        if not context.low <= context.open <= context.high or not (
            context.low <= context.close <= context.high
        ):
            return self._unavailable(ReasonCode.INVALID_CANDLE_ORDER)

        candle_range = context.high - context.low
        if candle_range == 0.0:
            return self._unavailable(ReasonCode.ZERO_CANDLE_RANGE)

        bands = self._bands(context.bollinger_bands)
        if bands is None:
            return self._unavailable(ReasonCode.MISSING_OR_INVALID_BOLLINGER_RESULT)
        lower_band, middle_band, upper_band = bands
        if not lower_band <= middle_band <= upper_band:
            return self._unavailable(ReasonCode.INVALID_BOLLINGER_BAND_ORDER)

        ema_value: float | None = None
        if self.config.require_ema_confirmation:
            ema_value = self._result_value(context.ema)
            if ema_value is None:
                return self._unavailable(ReasonCode.MISSING_OR_INVALID_EMA_RESULT)

        body_ratio = abs(context.close - context.open) / candle_range
        if body_ratio <= self.config.doji_ratio:
            return self._not_detected(ReasonCode.DOJI_CANDLE)
        if body_ratio > self.config.maximum_body_ratio:
            return self._not_detected("BODY_RATIO_EXCEEDED")

        lower_wick_ratio = (
            min(context.open, context.close) - context.low
        ) / candle_range
        upper_wick_ratio = (
            context.high - max(context.open, context.close)
        ) / candle_range
        bullish = (
            context.low <= lower_band + self.config.band_tolerance
            and context.close >= lower_band
            and lower_wick_ratio >= self.config.minimum_wick_ratio
            and context.close >= middle_band
        )
        bearish = (
            context.high >= upper_band - self.config.band_tolerance
            and context.close <= upper_band
            and upper_wick_ratio >= self.config.minimum_wick_ratio
            and context.close <= middle_band
        )
        if ema_value is not None:
            bullish = bullish and context.close >= ema_value
            bearish = bearish and context.close <= ema_value

        if bullish and bearish:
            return self._unavailable(ReasonCode.DIRECTION_CONFLICT)
        if bullish:
            return self._detected(Direction.BUY)
        if bearish:
            return self._detected(Direction.SELL)
        return self._not_detected("NO_MHV")

    def __repr__(self) -> str:
        """Return a concise, configuration-aware developer representation."""
        return f"MHVDetector(rule_set_id={self.config.rule_set_id!r})"

    def _detected(self, direction: Direction) -> MHVSignal:
        """Build a detected signal with deterministic evidence ordering."""
        return MHVSignal(
            state=SignalState.DETECTED,
            direction=direction,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(),
            reasons=("MHV_DETECTED",),
        )

    def _not_detected(self, reason: str) -> MHVSignal:
        """Build a neutral, available no-signal result."""
        return MHVSignal(
            state=SignalState.NOT_DETECTED,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=self._evidence_ids(),
            reasons=(reason,),
        )

    def _unavailable(self, reason: str) -> MHVSignal:
        """Build an unavailable result without fallback calculations."""
        return MHVSignal(
            state=SignalState.UNAVAILABLE,
            direction=Direction.NEUTRAL,
            rule_ids=(self.config.rule_set_id,),
            evidence_ids=(),
            reasons=(reason,),
        )

    def _evidence_ids(self) -> tuple[str, ...]:
        """Return stable references to every consumed input field."""
        identifiers = (
            EvidenceId.CANDLE_OPEN,
            EvidenceId.CANDLE_HIGH,
            EvidenceId.CANDLE_LOW,
            EvidenceId.CANDLE_CLOSE,
            EvidenceId.BOLLINGER_LOWER,
            EvidenceId.BOLLINGER_MIDDLE,
            EvidenceId.BOLLINGER_UPPER,
        )
        if self.config.require_ema_confirmation:
            return identifiers + (EvidenceId.EMA_VALUES,)
        return identifiers

    @staticmethod
    def _bands(
        result: BollingerBandsResult | None,
    ) -> tuple[float, float, float] | None:
        """Return finite latest lower, middle, and upper band values."""
        if not isinstance(result, BollingerBandsResult) or not result.succeeded:
            return None
        lower = MHVDetector._latest_value(result.lower_band)
        middle = MHVDetector._latest_value(result.middle_band)
        upper = MHVDetector._latest_value(result.upper_band)
        if lower is None or middle is None or upper is None:
            return None
        return lower, middle, upper

    @staticmethod
    def _result_value(result: IndicatorResult | None) -> float | None:
        """Return the latest finite value from a successful completed result."""
        if not isinstance(result, IndicatorResult) or not result.succeeded:
            return None
        return MHVDetector._latest_value(result.values)

    @staticmethod
    def _latest_value(value: object) -> float | None:
        """Return a finite scalar or final tuple value without calculation."""
        if isinstance(value, float):
            return value if isfinite(value) else None
        if isinstance(value, tuple) and value:
            latest = value[-1]
            if isinstance(latest, float) and isfinite(latest):
                return latest
        return None


__all__ = [
    "MHVContext",
    "MHVDetector",
    "MHVDetectorConfig",
    "MHVSignal",
]
