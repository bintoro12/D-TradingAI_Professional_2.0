"""Focused tests for SDS-103 ordered validation step 4."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from src.analysis.bbma.contracts import BBMAContextIdentity, Direction, SignalState
from src.analysis.bbma.detectors.momentum import MomentumContext, MomentumSignal
from src.analysis.bbma.validation import (
    ConfirmationPolicy,
    OptionalEvidencePolicy,
    PolicyValidationCode,
    PolicyValidator,
    ValidationPolicy,
    ValidationSeverity,
    ValidationStatus,
)

REFERENCE_TIME = datetime(2026, 7, 14, 12, 0, tzinfo=UTC)


def _identity(
    *,
    timestamp: datetime = REFERENCE_TIME,
    timeframe: str = "M15",
) -> BBMAContextIdentity:
    """Build one caller-aligned immutable identity."""
    return BBMAContextIdentity(
        "EURUSD",
        timeframe,
        timestamp,
        "rules-1.0.0",
    )


def _context(
    *,
    timestamp: datetime = REFERENCE_TIME,
    timeframe: str = "M15",
) -> MomentumContext:
    """Build a context carrying policy-relevant metadata only."""
    return MomentumContext(
        None,
        None,
        identity=_identity(timestamp=timestamp, timeframe=timeframe),
    )


def _signal(
    *evidence: str,
    rule_id: str = "momentum-v1",
) -> MomentumSignal:
    """Build one detected immutable signal."""
    return MomentumSignal(
        SignalState.DETECTED,
        Direction.BUY,
        (rule_id,),
        tuple(evidence),
    )


def _policy(
    *,
    maximum_age: timedelta = timedelta(minutes=15),
    allowed_timeframes: frozenset[str] = frozenset({"M15"}),
    confirmation_policies: tuple[ConfirmationPolicy, ...] = (),
) -> ValidationPolicy:
    """Build deterministic policy with an explicit reference time."""
    return ValidationPolicy(
        REFERENCE_TIME,
        maximum_age,
        allowed_timeframes,
        confirmation_policies,
    )


def test_policy_configuration_is_immutable_and_validated() -> None:
    """Policy contracts reject invalid boundaries and cannot be mutated."""
    policy = _policy()
    with pytest.raises(FrozenInstanceError):
        policy.maximum_age = timedelta(0)  # type: ignore[misc]
    with pytest.raises(ValueError, match="timezone-aware"):
        ValidationPolicy(
            datetime(2026, 7, 14),
            timedelta(minutes=1),
            frozenset({"M1"}),
        )
    with pytest.raises(ValueError, match="non-negative"):
        _policy(maximum_age=timedelta(seconds=-1))
    with pytest.raises(ValueError, match="allowed_timeframes"):
        _policy(allowed_timeframes=frozenset())


def test_confirmation_policy_validates_identifiers_overlap_and_uniqueness() -> None:
    """Confirmation declarations are nonblank, disjoint, and rule-unique."""
    with pytest.raises(ValueError, match="rule_id"):
        ConfirmationPolicy(" ")
    with pytest.raises(ValueError, match="must not overlap"):
        ConfirmationPolicy(
            "momentum-v1",
            frozenset({"ema.values"}),
            frozenset({"ema.values"}),
        )
    duplicate = ConfirmationPolicy("momentum-v1")
    with pytest.raises(ValueError, match="unique"):
        _policy(confirmation_policies=(duplicate, duplicate))


def test_exact_freshness_boundary_is_accepted() -> None:
    """Age equality follows the configured inclusive maximum boundary."""
    context = _context(timestamp=REFERENCE_TIME - timedelta(minutes=15))
    signal = _signal("momentum.values")
    result = PolicyValidator(_policy()).validate(context, (signal,))
    assert result.status is ValidationStatus.ACCEPTED
    assert result.accepted_signals == (signal,)
    assert result.accepted_signals[0] is signal


def test_stale_context_is_rejected() -> None:
    """Caller-reference age beyond the configured maximum rejects candidates."""
    context = _context(timestamp=REFERENCE_TIME - timedelta(minutes=16))
    signal = _signal("momentum.values")
    result = PolicyValidator(_policy()).validate(context, (signal,))
    assert result.status is ValidationStatus.REJECTED
    assert result.rejected_signals == (signal,)
    assert result.rejection_reasons == (PolicyValidationCode.CONTEXT_STALE,)


def test_future_context_is_rejected_without_system_clock() -> None:
    """A timestamp after the supplied reference is deterministically rejected."""
    context = _context(timestamp=REFERENCE_TIME + timedelta(seconds=1))
    result = PolicyValidator(_policy()).validate(context, ())
    assert result.status is ValidationStatus.REJECTED
    assert result.rejection_reasons == (PolicyValidationCode.CONTEXT_FROM_FUTURE,)


def test_allowed_and_disallowed_timeframes() -> None:
    """Timeframe membership is verified against immutable configured values."""
    signal = _signal("momentum.values")
    validator = PolicyValidator(_policy())
    accepted = validator.validate(_context(), (signal,))
    rejected = validator.validate(_context(timeframe="H1"), (signal,))
    assert accepted.status is ValidationStatus.ACCEPTED
    assert rejected.status is ValidationStatus.REJECTED
    assert rejected.rejection_reasons == (
        PolicyValidationCode.TIMEFRAME_NOT_ALLOWED,
    )


def test_mandatory_confirmation_present_is_accepted() -> None:
    """A detected signal carrying every mandatory evidence item remains eligible."""
    confirmation = ConfirmationPolicy(
        "momentum-v1",
        mandatory_evidence_ids=frozenset({"ema.values"}),
    )
    signal = _signal("momentum.values", "ema.values")
    result = PolicyValidator(
        _policy(confirmation_policies=(confirmation,))
    ).validate(_context(), (signal,))
    assert result.status is ValidationStatus.ACCEPTED
    assert result.accepted_signals == (signal,)


def test_missing_mandatory_confirmation_rejects_signal() -> None:
    """Missing required evidence rejects only the affected original signal."""
    confirmation = ConfirmationPolicy(
        "momentum-v1",
        mandatory_evidence_ids=frozenset({"ema.values"}),
    )
    signal = _signal("momentum.values")
    result = PolicyValidator(
        _policy(confirmation_policies=(confirmation,))
    ).validate(_context(), (signal,))
    assert result.status is ValidationStatus.REJECTED
    assert result.rejected_signals == (signal,)
    assert result.rejected_signals[0] is signal
    assert result.rejection_reasons == (
        PolicyValidationCode.MANDATORY_CONFIRMATION_MISSING,
    )


def test_optional_evidence_warn_policy_allows_degraded_signal() -> None:
    """Configured optional degradation warns while retaining the signal."""
    confirmation = ConfirmationPolicy(
        "momentum-v1",
        optional_evidence_ids=frozenset({"adx.values"}),
    )
    signal = _signal("momentum.values")
    result = PolicyValidator(
        _policy(confirmation_policies=(confirmation,))
    ).validate(_context(), (signal,))
    assert result.status is ValidationStatus.WARNING
    assert result.accepted_signals == (signal,)
    assert result.warnings == (PolicyValidationCode.OPTIONAL_EVIDENCE_UNAVAILABLE,)


def test_optional_evidence_reject_policy_rejects_degradation() -> None:
    """Optional evidence may reject only when immutable configuration requires it."""
    confirmation = ConfirmationPolicy(
        "momentum-v1",
        optional_evidence_ids=frozenset({"adx.values"}),
        optional_evidence_policy=OptionalEvidencePolicy.REJECT,
    )
    signal = _signal("momentum.values")
    result = PolicyValidator(
        _policy(confirmation_policies=(confirmation,))
    ).validate(_context(), (signal,))
    assert result.status is ValidationStatus.REJECTED
    assert result.rejected_signals == (signal,)
    assert result.rejection_reasons == (
        PolicyValidationCode.OPTIONAL_EVIDENCE_UNAVAILABLE,
    )


def test_available_optional_evidence_has_no_degradation() -> None:
    """Present optional evidence produces neither warning nor rejection."""
    confirmation = ConfirmationPolicy(
        "momentum-v1",
        optional_evidence_ids=frozenset({"adx.values"}),
    )
    signal = _signal("momentum.values", "adx.values")
    result = PolicyValidator(
        _policy(confirmation_policies=(confirmation,))
    ).validate(_context(), (signal,))
    assert result.status is ValidationStatus.ACCEPTED
    assert result.findings == ()


def test_unconfigured_rule_is_not_assigned_another_rules_requirements() -> None:
    """Rule-scoped confirmation never leaks to an unrelated detector signal."""
    confirmation = ConfirmationPolicy(
        "mhv-v1",
        mandatory_evidence_ids=frozenset({"ema.values"}),
    )
    signal = _signal("momentum.values")
    result = PolicyValidator(
        _policy(confirmation_policies=(confirmation,))
    ).validate(_context(), (signal,))
    assert result.status is ValidationStatus.ACCEPTED
    assert result.accepted_signals == (signal,)


def test_missing_identity_is_error_and_accepts_no_signal() -> None:
    """Step-4 validation cannot infer absent context metadata."""
    signal = _signal("momentum.values")
    result = PolicyValidator(_policy()).validate(
        MomentumContext(None, None),
        (signal,),
    )
    assert result.status is ValidationStatus.ERROR
    assert result.accepted_signals == ()


def test_policy_validation_is_repeatable_stateless_and_ordered() -> None:
    """Repeated calls preserve original signal and deterministic finding order."""
    confirmation = ConfirmationPolicy(
        "momentum-v1",
        mandatory_evidence_ids=frozenset({"ema.values"}),
        optional_evidence_ids=frozenset({"adx.values"}),
    )
    signal = _signal("momentum.values")
    validator = PolicyValidator(_policy(confirmation_policies=(confirmation,)))
    first = validator.validate(_context(timeframe="H1"), (signal,))
    second = validator.validate(_context(timeframe="H1"), (signal,))
    assert first == second
    assert first.rejected_signals[0] is signal
    assert tuple(finding.code for finding in first.findings) == (
        PolicyValidationCode.TIMEFRAME_NOT_ALLOWED,
        PolicyValidationCode.MANDATORY_CONFIRMATION_MISSING,
        PolicyValidationCode.OPTIONAL_EVIDENCE_UNAVAILABLE,
    )
    assert tuple(finding.severity for finding in first.findings) == (
        ValidationSeverity.REJECTION,
        ValidationSeverity.REJECTION,
        ValidationSeverity.WARNING,
    )
    assert validator.__dict__ == {"_policy": validator.policy}


def test_policy_layer_has_no_forbidden_dependencies() -> None:
    """Policy validation has no clock, detector, calculation, or external access."""
    paths = (
        Path("src/analysis/bbma/validation/policy.py"),
        Path("src/analysis/bbma/validation/policy_validator.py"),
    )
    source = "\n".join(path.read_text(encoding="utf-8") for path in paths)
    assert "datetime.now" not in source
    assert "calculate(" not in source
    for forbidden in (
        "ExtremeDetector",
        "MomentumDetector",
        "MHVDetector",
        "ReentryDetector",
        "filesystem",
        "random",
        "requests",
        "socket",
        "os.environ",
        "mt5",
    ):
        assert forbidden not in source
