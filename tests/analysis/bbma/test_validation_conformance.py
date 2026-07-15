"""SDS-103 validation conformance tests for the external envelope."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from inspect import getsource

from src.analysis.bbma.contracts import (
    BBMAContext,
    BBMAContextIdentity,
    BBMASignal,
    Direction,
    SignalState,
)
from src.analysis.bbma.detectors.extreme import ExtremeSignal
from src.analysis.bbma.detectors.mhv import MHVSignal
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.detectors.reentry import ReentrySignal
from src.analysis.bbma.validation.base import ValidationFinding, ValidationSeverity
from src.analysis.bbma.validation.conflict_policy import ConflictPolicy
from src.analysis.bbma.validation.conflict_resolver import ConflictResolver
from src.analysis.bbma.validation.context_validator import ContextValidator
from src.analysis.bbma.validation.contract_validator import ContractValidator
from src.analysis.bbma.validation.orchestrator import ValidationOrchestrator
from src.analysis.bbma.validation.policy import ValidationPolicy
from src.analysis.bbma.validation.policy_validator import PolicyValidator
from src.analysis.bbma.validation.result import ValidationResult, ValidationStatus
from src.analysis.bbma.validation.serialization import ValidationResultEnvelope
from src.analysis.bbma.validation.signal_validator import (
    SignalValidationPolicy,
    SignalValidator,
)

REFERENCE_TIME = datetime(2026, 7, 15, 12, 0, tzinfo=UTC)


def _signals() -> tuple[
    ExtremeSignal, MomentumSignal, MHVSignal, ReentrySignal
]:
    common = (SignalState.DETECTED, Direction.BUY)
    return (
        ExtremeSignal(*common, ("extreme-v1",), ("bollinger.lower",)),
        MomentumSignal(*common, ("momentum-v1",), ("momentum.values",)),
        MHVSignal(*common, ("mhv-v1",), ("candle.close",)),
        ReentrySignal(
            *common,
            ("reentry-v1",),
            ("ema.values",),
            "prior-1",
        ),
    )


@dataclass(frozen=True, slots=True)
class _Context:
    identity: BBMAContextIdentity


@dataclass(frozen=True, slots=True)
class _MalformedSignal:
    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    reasons: tuple[str, ...] = ()
    contract_version: str = "invalid"


class _ForbiddenPolicy(PolicyValidator):
    def __init__(self) -> None:
        pass

    def validate(
        self, context: BBMAContext, signals: tuple[BBMASignal, ...]
    ) -> ValidationResult:
        raise AssertionError("policy must not run after fail-fast")


def _context() -> _Context:
    return _Context(
        BBMAContextIdentity(
            "EURUSD",
            "M15",
            REFERENCE_TIME,
            "rules-1.0.0",
        )
    )


def _orchestrator(*, forbidden_policy: bool = False) -> ValidationOrchestrator:
    return ValidationOrchestrator(
        ContractValidator(),
        ContextValidator(),
        SignalValidator(
            SignalValidationPolicy(
                frozenset(signal for item in _signals() for signal in item.evidence_ids)
            )
        ),
        _ForbiddenPolicy()
        if forbidden_policy
        else PolicyValidator(
            ValidationPolicy(
                REFERENCE_TIME,
                timedelta(minutes=15),
                frozenset({"M15"}),
            )
        ),
        ConflictResolver(ConflictPolicy()),
    )


def test_all_stable_signal_type_discriminators_round_trip() -> None:
    """The envelope restores every frozen detector signal contract."""
    signals = _signals()
    envelope = ValidationResultEnvelope(
        ValidationResult(ValidationStatus.ACCEPTED, accepted_signals=signals)
    )
    payload = envelope.to_dict()
    result_payload = payload["result"]
    assert isinstance(result_payload, dict)
    assert [
        entry["signal_type"] for entry in result_payload["accepted_signals"]
    ] == ["EXTREME", "MOMENTUM", "MHV", "REENTRY"]
    assert ValidationResultEnvelope.from_dict(payload) == envelope


def test_every_result_status_has_a_conformant_round_trip() -> None:
    """Envelope reconstruction delegates consistency to ValidationResult."""
    signal = _signals()[0]
    warning = ValidationFinding("DEGRADED", ValidationSeverity.WARNING, "extreme-v1")
    rejection = ValidationFinding(
        "RULE_REJECTED", ValidationSeverity.REJECTION, "extreme-v1"
    )
    error = ValidationFinding("INVALID", ValidationSeverity.ERROR, "extreme-v1")
    results = (
        ValidationResult(ValidationStatus.ACCEPTED, accepted_signals=(signal,)),
        ValidationResult(
            ValidationStatus.WARNING,
            accepted_signals=(signal,),
            findings=(warning,),
        ),
        ValidationResult(
            ValidationStatus.REJECTED,
            rejected_signals=(signal,),
            findings=(rejection,),
        ),
        ValidationResult(ValidationStatus.ERROR, findings=(error,)),
    )
    for result in results:
        assert ValidationResultEnvelope.from_json(
            ValidationResultEnvelope(result).to_json()
        ).result == result


def test_canonical_json_is_repeatable_and_contains_no_derived_fields() -> None:
    """Only authoritative findings are serialized in canonical JSON."""
    finding = ValidationFinding("UNKNOWN_AUDIT_CODE", ValidationSeverity.ERROR, "x")
    envelope = ValidationResultEnvelope(
        ValidationResult(ValidationStatus.ERROR, findings=(finding,))
    )
    first = envelope.to_json()
    second = envelope.to_json()
    assert first == second
    assert '"warnings"' not in first
    assert '"errors"' not in first
    assert '"rejection_reasons"' not in first
    restored = ValidationResultEnvelope.from_json(first).result
    assert restored.errors == ("UNKNOWN_AUDIT_CODE",)


def test_deserialization_reapplies_invalid_state_verification() -> None:
    """An inconsistent status and finding payload cannot become a result."""
    payload = ValidationResultEnvelope(
        ValidationResult(ValidationStatus.ACCEPTED)
    ).to_dict()
    result = payload["result"]
    assert isinstance(result, dict)
    result["status"] = "error"
    try:
        ValidationResultEnvelope.from_dict(payload)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid validation state was accepted")


def test_public_orchestrator_accepts_mixed_detector_batch_canonically() -> None:
    """All detector contracts flow through the public SDS-103 entry point."""
    extreme, momentum, mhv, reentry = _signals()
    result = _orchestrator().validate(
        _context(),
        (reentry, momentum, extreme, mhv),
    )
    assert result.status is ValidationStatus.ACCEPTED
    assert result.accepted_signals == (extreme, mhv, momentum, reentry)
    assert _orchestrator().validate(
        _context(),
        (mhv, extreme, reentry, momentum),
    ) == result


def test_public_orchestrator_structural_error_is_fail_fast() -> None:
    """Contract errors stop before the policy and conflict stages."""
    malformed = _MalformedSignal(
        SignalState.DETECTED,
        Direction.BUY,
        ("broken-v1",),
        (),
    )
    result = _orchestrator(forbidden_policy=True).validate(_context(), (malformed,))
    assert result.status is ValidationStatus.ERROR
    assert result.errors == ("CONTRACT_VERSION_INVALID",)


def test_public_orchestrator_duplicate_rule_ids_are_permutation_stable() -> None:
    """Duplicate ownership fails before policy without an ordering tie-break."""
    first = MomentumSignal(
        SignalState.DETECTED,
        Direction.BUY,
        ("duplicate",),
        ("momentum.values",),
    )
    second = MHVSignal(
        SignalState.DETECTED,
        Direction.BUY,
        ("duplicate",),
        ("candle.close",),
    )
    orchestrator = _orchestrator(forbidden_policy=True)
    forward = orchestrator.validate(_context(), (first, second))
    reverse = orchestrator.validate(_context(), (second, first))
    assert forward == reverse
    assert forward.status is ValidationStatus.ERROR
    assert forward.errors == ("DUPLICATE_RULE_ID",)


def test_public_orchestrator_preserves_prohibited_dependency_boundary() -> None:
    """The public pipeline contains no detector, candle, or indicator dependency."""
    source = getsource(ValidationOrchestrator)
    for forbidden in ("Detector", "raw_candle", "Indicator"):
        assert forbidden not in source
