"""Tests for deterministic BBMA execution-policy contracts."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from src.analysis.bbma.contracts import Direction, SignalState
from src.analysis.bbma.detector_registry import BBMADetectorId
from src.analysis.bbma.detectors.extreme import ExtremeSignal
from src.analysis.bbma.execution_policy import (
    BBMAExecutionFailure,
    BBMAExecutionMode,
    BBMAExecutionOutcome,
    BBMAExecutionPolicy,
    BBMAFailureMode,
)
from src.analysis.bbma.orchestrator import BBMADetectorExecution


def _execution() -> BBMADetectorExecution:
    signal = ExtremeSignal(
        state=SignalState.NOT_DETECTED,
        direction=Direction.NEUTRAL,
        rule_ids=("extreme-v1",),
        evidence_ids=("context.reference_value",),
        reasons=("NO_EXTREME",),
    )
    return BBMADetectorExecution(BBMADetectorId.EXTREME, signal)


def test_default_policy_preserves_existing_sequential_fail_fast_behavior() -> None:
    policy = BBMAExecutionPolicy()
    assert policy.execution_mode is BBMAExecutionMode.SEQUENTIAL
    assert policy.failure_mode is BBMAFailureMode.FAIL_FAST
    assert not policy.should_continue_after_failure()


def test_continue_failure_policy_is_explicit_and_deterministic() -> None:
    policy = BBMAExecutionPolicy(failure_mode=BBMAFailureMode.CONTINUE)
    assert policy.should_continue_after_failure()
    assert policy == BBMAExecutionPolicy(failure_mode=BBMAFailureMode.CONTINUE)
    assert repr(policy) == repr(
        BBMAExecutionPolicy(failure_mode=BBMAFailureMode.CONTINUE)
    )


def test_policy_and_outcome_contracts_are_frozen_and_slotted() -> None:
    policy = BBMAExecutionPolicy()
    outcome = BBMAExecutionOutcome.succeeded(_execution())
    assert not hasattr(policy, "__dict__")
    assert not hasattr(outcome, "__dict__")
    with pytest.raises(FrozenInstanceError):
        policy.failure_mode = BBMAFailureMode.CONTINUE  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        outcome.execution = None  # type: ignore[misc]


def test_success_outcome_preserves_execution_and_result_identity() -> None:
    execution = _execution()
    outcome = BBMAExecutionOutcome.succeeded(execution)
    assert outcome.execution is execution
    assert outcome.execution.result is execution.result
    assert outcome.failure is None


def test_failure_outcome_preserves_stable_failure_identity() -> None:
    failure = BBMAExecutionFailure(
        BBMADetectorId.MOMENTUM,
        "IndicatorUnavailableError",
        "momentum result unavailable",
    )
    outcome = BBMAExecutionOutcome.failed(failure)
    assert outcome.failure is failure
    assert outcome.execution is None


def test_outcome_requires_exactly_one_partition() -> None:
    execution = _execution()
    failure = BBMAExecutionFailure(
        BBMADetectorId.EXTREME, "DetectorError", "detector failed"
    )
    with pytest.raises(ValueError, match="exactly one execution or failure"):
        BBMAExecutionOutcome()
    with pytest.raises(ValueError, match="exactly one execution or failure"):
        BBMAExecutionOutcome(execution=execution, failure=failure)


@pytest.mark.parametrize("field", ["error_type", "message"])
def test_failure_metadata_rejects_blank_values(field: str) -> None:
    values = {
        "identifier": BBMADetectorId.MHV,
        "error_type": "DetectorError",
        "message": "detector failed",
    }
    values[field] = "  "
    with pytest.raises(ValueError, match=rf"{field} must not be blank"):
        BBMAExecutionFailure(**values)  # type: ignore[arg-type]


def test_policy_rejects_malformed_modes_deterministically() -> None:
    with pytest.raises(TypeError, match="execution_mode must be"):
        BBMAExecutionPolicy(execution_mode="SEQUENTIAL")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="failure_mode must be"):
        BBMAExecutionPolicy(failure_mode="FAIL_FAST")  # type: ignore[arg-type]
