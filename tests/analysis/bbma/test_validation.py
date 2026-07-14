"""Focused tests for the SDS-103 BBMA validation core."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.analysis.bbma.contracts import (
    BBMA_CONTRACT_VERSION,
    BBMAContextIdentity,
    Direction,
    SignalState,
)
from src.analysis.bbma.detectors.momentum import MomentumContext, MomentumSignal
from src.analysis.bbma.validation import (
    ContextValidator,
    ContractValidator,
    SignalValidationPolicy,
    SignalValidator,
    ValidationCode,
    ValidationFinding,
    ValidationResult,
    ValidationSeverity,
    ValidationStatus,
)


@dataclass(frozen=True, slots=True)
class _Signal:
    """Construct contract edge cases that production signals prevent."""

    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()
    contract_version: str = BBMA_CONTRACT_VERSION


def _identity(
    *,
    instrument: str = "EURUSD",
    timeframe: str = "M15",
    hour: int = 12,
    configuration: str = "rules-1.0.0",
) -> BBMAContextIdentity:
    """Build deterministic context identity metadata."""
    return BBMAContextIdentity(
        instrument,
        timeframe,
        datetime(2026, 7, 14, hour, tzinfo=UTC),
        configuration,
    )


def _signal(
    direction: Direction = Direction.BUY,
    *,
    state: SignalState = SignalState.DETECTED,
    rule_id: str = "momentum-v1",
    evidence: tuple[str, ...] = ("momentum.values",),
) -> MomentumSignal:
    """Build one immutable canonical signal."""
    return MomentumSignal(state, direction, (rule_id,), evidence)


def _validator(*evidence: str) -> SignalValidator:
    """Build a validator with immutable allowed evidence."""
    return SignalValidator(SignalValidationPolicy(frozenset(evidence)))


def test_validation_primitives_and_results_are_immutable() -> None:
    """Findings, policies, and results cannot be mutated after construction."""
    finding = ValidationFinding("WARNING_CODE", ValidationSeverity.WARNING)
    result = ValidationResult(ValidationStatus.WARNING, findings=(finding,))
    policy = SignalValidationPolicy(frozenset({"momentum.values"}))
    with pytest.raises(FrozenInstanceError):
        finding.code = "CHANGED"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        result.status = ValidationStatus.ACCEPTED  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        policy.allowed_evidence_ids = frozenset()  # type: ignore[misc]


def test_every_valid_validation_status_combination() -> None:
    """Each public status accepts its required consistent partition and findings."""
    accepted = _signal(rule_id="accepted-v1")
    rejected = _signal(rule_id="rejected-v1")
    warning = ValidationFinding("WARNING", ValidationSeverity.WARNING)
    rejection = ValidationFinding("REJECTION", ValidationSeverity.REJECTION)
    error = ValidationFinding("ERROR", ValidationSeverity.ERROR)
    results = (
        ValidationResult(
            ValidationStatus.ACCEPTED,
            accepted_signals=(accepted,),
        ),
        ValidationResult(
            ValidationStatus.WARNING,
            accepted_signals=(accepted,),
            findings=(warning,),
        ),
        ValidationResult(
            ValidationStatus.REJECTED,
            accepted_signals=(accepted,),
            rejected_signals=(rejected,),
            findings=(rejection,),
        ),
        ValidationResult(
            ValidationStatus.ERROR,
            rejected_signals=(rejected,),
            findings=(error,),
        ),
    )
    assert tuple(result.status for result in results) == (
        ValidationStatus.ACCEPTED,
        ValidationStatus.WARNING,
        ValidationStatus.REJECTED,
        ValidationStatus.ERROR,
    )
    assert results[2].accepted_signals == (accepted,)
    assert results[2].rejected_signals == (rejected,)


def test_accepted_rejects_error_finding_and_rejected_signal() -> None:
    """Accepted results cannot contain error facts or rejected partitions."""
    signal = _signal()
    with pytest.raises(ValueError, match="accepted results"):
        ValidationResult(
            ValidationStatus.ACCEPTED,
            findings=(ValidationFinding("ERROR", ValidationSeverity.ERROR),),
        )
    with pytest.raises(ValueError, match="accepted results"):
        ValidationResult(
            ValidationStatus.ACCEPTED,
            rejected_signals=(signal,),
        )


def test_warning_requires_warning_and_rejects_errors() -> None:
    """Warning results require warning facts and prohibit error facts."""
    with pytest.raises(ValueError, match="require a warning"):
        ValidationResult(ValidationStatus.WARNING)
    with pytest.raises(ValueError, match="cannot contain errors"):
        ValidationResult(
            ValidationStatus.WARNING,
            findings=(
                ValidationFinding("WARNING", ValidationSeverity.WARNING),
                ValidationFinding("ERROR", ValidationSeverity.ERROR),
            ),
        )


def test_rejected_requires_rejection_or_error_finding() -> None:
    """Rejected status cannot exist without a rejection-level fact."""
    with pytest.raises(ValueError, match="rejection or error"):
        ValidationResult(
            ValidationStatus.REJECTED,
            findings=(ValidationFinding("WARNING", ValidationSeverity.WARNING),),
        )


def test_error_requires_error_and_rejects_accepted_signal() -> None:
    """Error status requires an error fact and prohibits accepted signals."""
    signal = _signal()
    with pytest.raises(ValueError, match="require an error"):
        ValidationResult(ValidationStatus.ERROR)
    with pytest.raises(ValueError, match="no accepted signals"):
        ValidationResult(
            ValidationStatus.ERROR,
            accepted_signals=(signal,),
            findings=(ValidationFinding("ERROR", ValidationSeverity.ERROR),),
        )


def test_result_rejects_overlapping_signal_identity() -> None:
    """The same object cannot appear in accepted and rejected partitions."""
    signal = _signal()
    with pytest.raises(ValueError, match="both accepted and rejected"):
        ValidationResult(
            ValidationStatus.REJECTED,
            accepted_signals=(signal,),
            rejected_signals=(signal,),
            findings=(
                ValidationFinding("REJECTED", ValidationSeverity.REJECTION),
            ),
        )


def test_valid_results_are_immutable_ordered_and_deterministic() -> None:
    """Valid construction preserves tuple order and repeated logical equality."""
    first_signal = _signal(rule_id="first-v1")
    second_signal = _signal(rule_id="second-v1")
    finding = ValidationFinding("REJECTED", ValidationSeverity.REJECTION)
    first = ValidationResult(
        ValidationStatus.REJECTED,
        rejected_signals=(first_signal, second_signal),
        findings=(finding,),
    )
    second = ValidationResult(
        ValidationStatus.REJECTED,
        rejected_signals=(first_signal, second_signal),
        findings=(finding,),
    )
    assert first == second
    assert first.rejected_signals == (first_signal, second_signal)
    assert first.rejected_signals[0] is first_signal
    with pytest.raises(FrozenInstanceError):
        first.status = ValidationStatus.ACCEPTED  # type: ignore[misc]


def test_contract_validator_accepts_valid_signal_without_transformation() -> None:
    """A valid signal is verified without replacement or mutation."""
    signal = _signal()
    assert ContractValidator().validate(signal) == ()
    assert signal.direction is Direction.BUY


@pytest.mark.parametrize(
    ("signal", "code"),
    [
        (
            _Signal(
                SignalState.DETECTED,
                Direction.BUY,
                ("rules-v1",),
                contract_version="2.0.0",
            ),
            ValidationCode.CONTRACT_VERSION_INVALID,
        ),
        (
            _Signal(SignalState.DETECTED, Direction.NEUTRAL, ("rules-v1",)),
            ValidationCode.INVALID_SIGNAL_STATE,
        ),
        (
            _Signal(SignalState.NOT_DETECTED, Direction.NEUTRAL, ()),
            ValidationCode.MISSING_RULE_ID,
        ),
    ],
)
def test_contract_validator_reports_invalid_contracts(
    signal: _Signal, code: str
) -> None:
    """Malformed contracts return stable errors rather than raising."""
    findings = ContractValidator().validate(signal)
    assert tuple(finding.code for finding in findings) == (code,)
    assert findings[0].severity is ValidationSeverity.ERROR


def test_context_validator_requires_identity() -> None:
    """A legacy context without identity is an explicit validation error."""
    context = MomentumContext(None, None)
    findings = ContextValidator().validate(context)
    assert tuple(finding.code for finding in findings) == (
        ValidationCode.MISSING_CONTEXT_IDENTITY,
    )


def test_context_validator_accepts_matching_identity_deterministically() -> None:
    """Matching caller-supplied identity produces no findings repeatedly."""
    identity = _identity()
    context = MomentumContext(None, None, identity=identity)
    validator = ContextValidator(identity)
    assert validator.validate(context) == validator.validate(context) == ()


def test_context_validator_reports_alignment_in_stable_order() -> None:
    """Instrument, timeframe, timestamp, and configuration mismatches are ordered."""
    expected = _identity()
    actual = _identity(
        instrument="GBPUSD",
        timeframe="H1",
        hour=13,
        configuration="rules-2.0.0",
    )
    findings = ContextValidator(expected).validate(
        MomentumContext(None, None, identity=actual)
    )
    assert tuple(finding.code for finding in findings) == (
        ValidationCode.CONTEXT_INSTRUMENT_MISMATCH,
        ValidationCode.CONTEXT_TIMEFRAME_MISMATCH,
        ValidationCode.CONTEXT_TIMESTAMP_MISMATCH,
        ValidationCode.CONTEXT_CONFIGURATION_MISMATCH,
    )


def test_signal_validator_accepts_one_valid_direction_and_preserves_identity() -> None:
    """A valid detected signal is accepted as the exact original object."""
    signal = _signal()
    result = _validator("momentum.values").validate((signal,))
    assert result.status is ValidationStatus.ACCEPTED
    assert result.accepted_signals == (signal,)
    assert result.accepted_signals[0] is signal
    assert result.rejected_signals == ()


def test_signal_validator_accepts_neutral_no_detection() -> None:
    """No detected signals is an accepted empty neutral candidate."""
    signal = _signal(Direction.NEUTRAL, state=SignalState.NOT_DETECTED)
    result = _validator("momentum.values").validate((signal,))
    assert result.status is ValidationStatus.ACCEPTED
    assert result.accepted_signals == result.rejected_signals == ()


def test_signal_validator_marks_unavailable_as_warning() -> None:
    """Unavailable evidence is not treated as a detection or rejection."""
    signal = _signal(
        Direction.NEUTRAL,
        state=SignalState.UNAVAILABLE,
        evidence=(),
    )
    result = _validator().validate((signal,))
    assert result.status is ValidationStatus.WARNING
    assert result.warnings == (ValidationCode.SIGNAL_UNAVAILABLE,)
    assert result.accepted_signals == result.rejected_signals == ()


def test_signal_validator_rejects_evidence_outside_context() -> None:
    """Evidence absent from the supplied context policy rejects that signal."""
    signal = _signal(evidence=("unknown.result",))
    result = _validator("momentum.values").validate((signal,))
    assert result.status is ValidationStatus.REJECTED
    assert result.rejected_signals == (signal,)
    assert result.rejection_reasons == (ValidationCode.EVIDENCE_OUTSIDE_CONTEXT,)


def test_signal_validator_rejects_opposing_directions_without_priority() -> None:
    """Default conflict policy rejects both signals and preserves evidence."""
    buy = _signal(rule_id="buy-v1")
    sell = _signal(Direction.SELL, rule_id="sell-v1")
    result = _validator("momentum.values").validate((buy, sell))
    assert result.status is ValidationStatus.REJECTED
    assert result.accepted_signals == ()
    assert result.rejected_signals == (buy, sell)
    assert result.rejection_reasons == (
        ValidationCode.DIRECTION_CONFLICT,
        ValidationCode.DIRECTION_CONFLICT,
    )


def test_signal_validator_contract_error_invalidates_all_acceptance() -> None:
    """A malformed contract yields ERROR and no accepted signals."""
    valid = _signal()
    invalid = _Signal(
        SignalState.DETECTED,
        Direction.BUY,
        ("invalid-v1",),
        ("momentum.values",),
        contract_version="bad",
    )
    result = _validator("momentum.values").validate((valid, invalid))
    assert result.status is ValidationStatus.ERROR
    assert result.accepted_signals == ()
    assert result.rejected_signals == (invalid,)
    assert result.errors == (ValidationCode.CONTRACT_VERSION_INVALID,)


def test_signal_validation_is_repeatable_stateless_and_non_mutating() -> None:
    """Repeated verification returns equal output and retains only policy state."""
    signal = _signal()
    validator = _validator("momentum.values")
    first = validator.validate((signal,))
    second = validator.validate((signal,))
    assert first == second
    assert first.accepted_signals[0] is signal
    assert validator.__dict__ == {
        "_policy": validator.policy,
        "_contract_validator": validator.__dict__["_contract_validator"],
    }


def test_validation_package_has_no_forbidden_dependencies() -> None:
    """Validation imports contracts only and has no calculation or external access."""
    root = Path("src/analysis/bbma/validation")
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(root.glob("*.py"))
    )
    assert "calculate(" not in source
    for detector in (
        "ExtremeDetector",
        "MomentumDetector",
        "MHVDetector",
        "ReentryDetector",
    ):
        assert detector not in source
    for forbidden in (
        "filesystem",
        "datetime.now",
        "random",
        "requests",
        "socket",
        "os.environ",
        "mt5",
    ):
        assert forbidden not in source
