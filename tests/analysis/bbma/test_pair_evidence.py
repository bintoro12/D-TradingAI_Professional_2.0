"""Tests for immutable detector-pair evidence alignment."""

from dataclasses import FrozenInstanceError

import pytest

from src.analysis.bbma.contracts import Direction, SignalState
from src.analysis.bbma.detector_registry import BBMADetectorId
from src.analysis.bbma.detector_result import BBMADetectorResult
from src.analysis.bbma.detectors.extreme import ExtremeSignal
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.execution_policy import (
    BBMAExecutionFailure,
    BBMAExecutionOutcome,
    BBMAPolicyExecutionResult,
)
from src.analysis.bbma.intelligence import (
    DetectorPair,
    DetectorPairEvidence,
    DetectorPairEvidenceError,
    DetectorPairEvidenceFactory,
)
from src.analysis.bbma.orchestrator import BBMADetectorExecution


def _extreme_result() -> ExtremeSignal:
    return ExtremeSignal(
        SignalState.NOT_DETECTED,
        Direction.NEUTRAL,
        ("extreme-v1",),
        ("context.reference_value",),
        ("NO_EXTREME",),
    )


def _momentum_result() -> MomentumSignal:
    return MomentumSignal(
        SignalState.NOT_DETECTED,
        Direction.NEUTRAL,
        ("momentum-v1",),
        ("momentum.values",),
        ("NO_MOMENTUM",),
    )


def _execution(
    identifier: BBMADetectorId,
    result: BBMADetectorResult,
) -> BBMAExecutionOutcome:
    return BBMAExecutionOutcome.succeeded(BBMADetectorExecution(identifier, result))


def _failure(identifier: BBMADetectorId) -> BBMAExecutionOutcome:
    return BBMAExecutionOutcome.failed(
        BBMAExecutionFailure(identifier, "DETECTOR_FAILURE", "detector failed")
    )


def _pair() -> DetectorPair:
    return DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM)


def test_evidence_is_frozen_slotted_exact_and_preserves_result_identity() -> None:
    first = _extreme_result()
    second = _momentum_result()
    evidence = DetectorPairEvidence(_pair(), first, second)
    assert DetectorPairEvidence.__slots__ == (
        "pair",
        "first_result",
        "second_result",
    )
    assert evidence.first_result is first
    assert evidence.second_result is second
    assert not hasattr(evidence, "__dict__")
    with pytest.raises(FrozenInstanceError):
        evidence.first_result = second


def test_evidence_equality_and_hashing_are_deterministic() -> None:
    first = _extreme_result()
    second = _momentum_result()
    evidence = DetectorPairEvidence(_pair(), first, second)
    equivalent = DetectorPairEvidence(_pair(), first, second)
    assert evidence == equivalent
    assert hash(evidence) == hash(equivalent)
    assert {evidence: "evidence"}[equivalent] == "evidence"


@pytest.mark.parametrize(
    ("pair", "first", "second", "message"),
    [
        (object(), _extreme_result(), _momentum_result(), "pair must be"),
        (_pair(), object(), _momentum_result(), "first_result must implement"),
        (_pair(), _extreme_result(), object(), "second_result must implement"),
    ],
)
def test_evidence_rejects_malformed_contracts(
    pair: object, first: object, second: object, message: str
) -> None:
    with pytest.raises(TypeError, match=message):
        DetectorPairEvidence(pair, first, second)


def test_factory_aligns_results_to_canonical_pair_and_preserves_identity() -> None:
    first = _extreme_result()
    second = _momentum_result()
    execution_result = BBMAPolicyExecutionResult(
        (
            _execution(BBMADetectorId.MOMENTUM, second),
            _execution(BBMADetectorId.EXTREME, first),
        )
    )
    before = repr(execution_result)
    evidence = DetectorPairEvidenceFactory().build(
        DetectorPair(BBMADetectorId.MOMENTUM, BBMADetectorId.EXTREME),
        execution_result,
    )
    assert evidence.pair == _pair()
    assert evidence.first_result is first
    assert evidence.second_result is second
    assert repr(execution_result) == before
    assert DetectorPairEvidenceFactory().build(_pair(), execution_result) == evidence


def test_factory_ignores_unrelated_outcomes() -> None:
    first = _extreme_result()
    second = _momentum_result()
    unrelated = _execution(BBMADetectorId.MHV, _extreme_result())
    execution_result = BBMAPolicyExecutionResult(
        (
            unrelated,
            _execution(BBMADetectorId.EXTREME, first),
            _execution(BBMADetectorId.MOMENTUM, second),
        )
    )
    evidence = DetectorPairEvidenceFactory().build(_pair(), execution_result)
    assert evidence.first_result is first
    assert evidence.second_result is second


@pytest.mark.parametrize(
    "identifier", [BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM]
)
def test_factory_rejects_duplicate_relevant_identifier(
    identifier: BBMADetectorId,
) -> None:
    result = (
        _extreme_result()
        if identifier is BBMADetectorId.EXTREME
        else _momentum_result()
    )
    duplicate = _execution(identifier, result)
    with pytest.raises(
        DetectorPairEvidenceError, match=f"Duplicate.*{identifier.value}"
    ):
        DetectorPairEvidenceFactory().build(
            _pair(), BBMAPolicyExecutionResult((duplicate, duplicate))
        )


@pytest.mark.parametrize(
    "missing", [BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM]
)
def test_factory_rejects_missing_relevant_result(missing: BBMADetectorId) -> None:
    present = (
        BBMADetectorId.MOMENTUM
        if missing is BBMADetectorId.EXTREME
        else BBMADetectorId.EXTREME
    )
    result = (
        _momentum_result()
        if present is BBMADetectorId.MOMENTUM
        else _extreme_result()
    )
    with pytest.raises(DetectorPairEvidenceError, match=f"Missing.*{missing.value}"):
        DetectorPairEvidenceFactory().build(
            _pair(), BBMAPolicyExecutionResult((_execution(present, result),))
        )


@pytest.mark.parametrize(
    "identifier", [BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM]
)
def test_factory_rejects_relevant_failure(identifier: BBMADetectorId) -> None:
    with pytest.raises(
        DetectorPairEvidenceError,
        match=f"{identifier.value} failed: DETECTOR_FAILURE: detector failed",
    ):
        DetectorPairEvidenceFactory().build(
            _pair(), BBMAPolicyExecutionResult((_failure(identifier),))
        )


def test_duplicate_precedes_failure_and_failure_precedes_missing() -> None:
    first_success = _execution(BBMADetectorId.EXTREME, _extreme_result())
    first_failure = _failure(BBMADetectorId.EXTREME)
    factory = DetectorPairEvidenceFactory()
    with pytest.raises(DetectorPairEvidenceError, match="Duplicate.*EXTREME"):
        factory.build(
            _pair(), BBMAPolicyExecutionResult((first_success, first_failure))
        )
    with pytest.raises(DetectorPairEvidenceError, match="MOMENTUM failed"):
        factory.build(
            _pair(), BBMAPolicyExecutionResult((_failure(BBMADetectorId.MOMENTUM),))
        )


@pytest.mark.parametrize(
    ("pair", "execution_result", "message"),
    [
        (object(), BBMAPolicyExecutionResult(()), "pair must be"),
        (_pair(), object(), "execution_result must be"),
    ],
)
def test_factory_rejects_invalid_public_inputs(
    pair: object, execution_result: object, message: str
) -> None:
    with pytest.raises(TypeError, match=message):
        DetectorPairEvidenceFactory().build(pair, execution_result)


def test_factory_is_frozen_slotted_stateless_and_invokes_no_detector() -> None:
    factory = DetectorPairEvidenceFactory()
    assert factory == DetectorPairEvidenceFactory()
    assert not hasattr(factory, "__dict__")
    with pytest.raises((FrozenInstanceError, TypeError)):
        factory.detector = object()
