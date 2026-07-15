"""Focused tests for SDS-103 ordered validation orchestration."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, dataclass
from datetime import UTC, datetime, timedelta

import pytest

from src.analysis.bbma.contracts import (
    BBMA_CONTRACT_VERSION,
    BBMAContext,
    BBMAContextIdentity,
    BBMASignal,
    Direction,
    SignalState,
)
from src.analysis.bbma.detectors.momentum import MomentumContext, MomentumSignal
from src.analysis.bbma.validation import (
    ConfirmationPolicy,
    ConflictMode,
    ConflictPolicy,
    ConflictResolver,
    ContextValidator,
    ContractValidator,
    OptionalEvidencePolicy,
    PolicyValidator,
    SignalValidationPolicy,
    SignalValidator,
    ValidationCode,
    ValidationFinding,
    ValidationOrchestrator,
    ValidationPolicy,
    ValidationResult,
    ValidationSeverity,
    ValidationStatus,
)

REFERENCE_TIME = datetime(2026, 7, 14, 12, 0, tzinfo=UTC)


def _context(
    *,
    identity: BBMAContextIdentity | None = None,
) -> MomentumContext:
    """Build a metadata-only immutable BBMA context."""
    return MomentumContext(
        None,
        None,
        identity=identity
        or BBMAContextIdentity(
            "EURUSD",
            "M15",
            REFERENCE_TIME,
            "rules-1.0.0",
        ),
    )


def _signal(
    rule_id: str,
    direction: Direction,
    *,
    state: SignalState = SignalState.DETECTED,
    evidence: tuple[str, ...] = ("momentum.values",),
) -> MomentumSignal:
    """Build one canonical immutable detector signal."""
    return MomentumSignal(state, direction, (rule_id,), evidence)


def _orchestrator(
    *,
    conflict_policy: ConflictPolicy | None = None,
    confirmation_policies: tuple[ConfirmationPolicy, ...] = (),
    expected_identity: BBMAContextIdentity | None = None,
) -> ValidationOrchestrator:
    """Build the production component composition with immutable policies."""
    validation_policy = ValidationPolicy(
        REFERENCE_TIME,
        timedelta(minutes=15),
        frozenset({"M15"}),
        confirmation_policies,
    )
    return ValidationOrchestrator(
        ContractValidator(),
        ContextValidator(expected_identity),
        SignalValidator(
            SignalValidationPolicy(
                frozenset({"momentum.values", "optional.confirmation"})
            )
        ),
        PolicyValidator(validation_policy),
        ConflictResolver(conflict_policy or ConflictPolicy()),
    )


@dataclass(frozen=True, slots=True)
class _MalformedSignal:
    """Expose invalid state/direction combinations for structural tests."""

    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()
    contract_version: str = BBMA_CONTRACT_VERSION


def test_successful_pipeline_preserves_identity_and_is_repeatable() -> None:
    """One valid direction flows unchanged through every validation stage."""
    signal = _signal("momentum-v1", Direction.BUY)
    orchestrator = _orchestrator()
    first = orchestrator.validate(_context(), (signal,))
    second = orchestrator.validate(_context(), (signal,))
    assert first == second
    assert first.status is ValidationStatus.ACCEPTED
    assert first.accepted_signals == (signal,)
    assert first.accepted_signals[0] is signal
    assert first.findings == ()


@pytest.mark.parametrize(
    ("dependency_index", "invalid_dependency"),
    [
        (0, object()),
        (1, None),
        (2, "signal-validator"),
        (3, 1),
        (4, object()),
    ],
)
def test_malformed_orchestrator_construction_fails_immediately(
    dependency_index: int,
    invalid_dependency: object,
) -> None:
    """Every injected dependency is type-checked during construction."""
    valid = _orchestrator()
    dependencies: list[object] = [
        valid.contract_validator,
        valid.context_validator,
        valid.signal_validator,
        valid.policy_validator,
        valid.conflict_resolver,
    ]
    dependencies[dependency_index] = invalid_dependency
    with pytest.raises(ValueError):
        ValidationOrchestrator(*dependencies)  # type: ignore[arg-type]


def test_duplicate_rule_ids_fail_before_policy_and_conflict_resolution() -> None:
    """One rule id cannot identify two signals in a validation batch."""
    events: list[str] = []
    buy = _signal("duplicate", Direction.BUY)
    sell = _signal("duplicate", Direction.SELL)
    result = _recording_orchestrator(events).validate(_context(), (buy, sell))
    assert result == ValidationResult(
        ValidationStatus.ERROR,
        findings=(
            ValidationFinding(
                "DUPLICATE_RULE_ID",
                ValidationSeverity.ERROR,
                "duplicate",
            ),
        ),
    )
    assert events == []


def test_duplicate_rule_id_permutations_produce_the_same_error() -> None:
    """Duplicate failure is independent of ambiguous signal ordering."""
    buy = _signal("duplicate", Direction.BUY)
    sell = _signal("duplicate", Direction.SELL)
    orchestrator = _orchestrator()
    assert orchestrator.validate(_context(), (buy, sell)) == orchestrator.validate(
        _context(),
        (sell, buy),
    )


@pytest.mark.parametrize(
    "signals",
    [
        (),
        (
            _signal(
                "neutral",
                Direction.NEUTRAL,
                state=SignalState.NOT_DETECTED,
            ),
        ),
    ],
)
def test_empty_and_neutral_only_inputs_are_accepted(
    signals: tuple[BBMASignal, ...],
) -> None:
    """Non-actionable valid inputs produce an empty accepted partition."""
    result = _orchestrator().validate(_context(), signals)
    assert result.status is ValidationStatus.ACCEPTED
    assert result.accepted_signals == ()
    assert result.rejected_signals == ()


def test_unavailable_only_preserves_warning_without_accepting_signal() -> None:
    """Availability remains a warning and never becomes a detection."""
    signal = _signal(
        "unavailable",
        Direction.NEUTRAL,
        state=SignalState.UNAVAILABLE,
        evidence=(),
    )
    result = _orchestrator().validate(_context(), (signal,))
    assert result.status is ValidationStatus.WARNING
    assert result.accepted_signals == ()
    assert result.rejected_signals == ()
    assert result.warnings == (ValidationCode.SIGNAL_UNAVAILABLE,)


def test_orchestration_defers_conflict_while_standalone_behavior_is_unchanged() -> None:
    """SignalValidator defaults remain compatible while Step 5 uses priority."""
    buy = _signal("buy", Direction.BUY)
    sell = _signal("sell", Direction.SELL)
    standalone = SignalValidator(
        SignalValidationPolicy(frozenset({"momentum.values"}))
    ).validate((buy, sell))
    assert standalone.status is ValidationStatus.REJECTED
    assert standalone.accepted_signals == ()

    orchestrated = _orchestrator(
        conflict_policy=ConflictPolicy(ConflictMode.PRIORITY, ("buy", "sell"))
    ).validate(_context(), (sell, buy))
    assert orchestrated.accepted_signals == (buy,)
    assert orchestrated.accepted_signals[0] is buy
    assert orchestrated.rejected_signals == (sell,)


def test_policy_warning_precedes_conflict_finding_and_is_preserved() -> None:
    """Stage findings remain grouped in policy-then-conflict order."""
    buy = _signal("buy", Direction.BUY)
    sell = _signal("sell", Direction.SELL)
    confirmation = ConfirmationPolicy(
        "buy",
        optional_evidence_ids=frozenset({"optional.confirmation"}),
        optional_evidence_policy=OptionalEvidencePolicy.WARN,
    )
    result = _orchestrator(confirmation_policies=(confirmation,)).validate(
        _context(),
        (sell, buy),
    )
    assert result.status is ValidationStatus.REJECTED
    assert tuple(finding.code for finding in result.findings) == (
        "OPTIONAL_EVIDENCE_UNAVAILABLE",
        ValidationCode.DIRECTION_CONFLICT,
        ValidationCode.DIRECTION_CONFLICT,
    )
    assert result.warnings == ("OPTIONAL_EVIDENCE_UNAVAILABLE",)
    assert tuple(finding.subject_id for finding in result.findings[1:]) == (
        "buy",
        "sell",
    )


def test_context_errors_precede_canonical_signal_errors_and_fail_fast() -> None:
    """All structural facts are collected before semantic stages are skipped."""
    expected = BBMAContextIdentity(
        "GBPUSD",
        "H1",
        REFERENCE_TIME + timedelta(minutes=1),
        "rules-2.0.0",
    )
    malformed_a = _MalformedSignal(SignalState.DETECTED, Direction.NEUTRAL, ("a",))
    malformed_z = _MalformedSignal(SignalState.DETECTED, Direction.NEUTRAL, ("z",))
    orchestrator = _orchestrator(expected_identity=expected)
    result = orchestrator.validate(_context(), (malformed_z, malformed_a))
    assert result.status is ValidationStatus.ERROR
    assert result.accepted_signals == ()
    assert result.rejected_signals == (malformed_a, malformed_z)
    context_codes = tuple(finding.code for finding in result.findings[:4])
    assert context_codes == tuple(sorted(context_codes))
    assert tuple(finding.subject_id for finding in result.findings[4:]) == ("a", "z")


class _RecordingContract(ContractValidator):
    def __init__(self, events: list[str], *, fail: bool = False) -> None:
        self.events = events
        self.fail = fail

    def validate(self, signal: BBMASignal) -> tuple[ValidationFinding, ...]:
        self.events.append("contract")
        if self.fail:
            return (
                ValidationFinding(
                    "STRUCTURAL",
                    ValidationSeverity.ERROR,
                    signal.rule_ids[0],
                ),
            )
        return ()


class _RecordingContext(ContextValidator):
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def validate(self, context: BBMAContext) -> tuple[ValidationFinding, ...]:
        self.events.append("context")
        return ()


class _RecordingSignal(SignalValidator):
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def validate(
        self,
        signals: tuple[BBMASignal, ...],
        *,
        validate_contracts: bool = True,
        resolve_conflicts: bool = True,
    ) -> ValidationResult:
        self.events.append("signal")
        assert validate_contracts is False
        assert resolve_conflicts is False
        return ValidationResult(ValidationStatus.ACCEPTED, accepted_signals=signals)


class _RecordingPolicy(PolicyValidator):
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def validate(
        self, context: BBMAContext, signals: tuple[BBMASignal, ...]
    ) -> ValidationResult:
        self.events.append("policy")
        return ValidationResult(ValidationStatus.ACCEPTED, accepted_signals=signals)


class _RecordingConflict(ConflictResolver):
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def resolve(self, result: ValidationResult) -> ValidationResult:
        self.events.append("conflict")
        return result


def _recording_orchestrator(
    events: list[str], *, structural_failure: bool = False
) -> ValidationOrchestrator:
    return ValidationOrchestrator(
        _RecordingContract(events, fail=structural_failure),
        _RecordingContext(events),
        _RecordingSignal(events),
        _RecordingPolicy(events),
        _RecordingConflict(events),
    )


def test_execution_order_is_exact_and_components_remain_independent() -> None:
    """The orchestrator invokes each injected validator once in SDS order."""
    events: list[str] = []
    signal = _signal("buy", Direction.BUY)
    result = _recording_orchestrator(events).validate(_context(), (signal,))
    assert events == ["contract", "context", "signal", "policy", "conflict"]
    assert result.accepted_signals[0] is signal


def test_structural_error_prevents_signal_policy_and_conflict_execution() -> None:
    """Structural errors collect context facts and stop semantic processing."""
    events: list[str] = []
    signal = _signal("buy", Direction.BUY)
    result = _recording_orchestrator(events, structural_failure=True).validate(
        _context(), (signal,)
    )
    assert events == ["contract", "context"]
    assert result.status is ValidationStatus.ERROR
    assert result.accepted_signals == ()
    assert result.rejected_signals[0] is signal


def test_orchestrator_is_frozen_and_slotted() -> None:
    """The entry point retains no mutable orchestration state or cache."""
    orchestrator = _orchestrator()
    assert not hasattr(orchestrator, "__dict__")
    with pytest.raises(FrozenInstanceError):
        orchestrator.signal_validator = orchestrator.signal_validator  # type: ignore[misc]
