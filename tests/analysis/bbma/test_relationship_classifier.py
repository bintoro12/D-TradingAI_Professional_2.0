"""Tests for the typed first-match relationship classifier foundation."""

from dataclasses import FrozenInstanceError, dataclass

import pytest

import src.analysis.bbma.intelligence as intelligence
from src.analysis.bbma.contracts import Direction, SignalState
from src.analysis.bbma.detector_registry import BBMADetectorId
from src.analysis.bbma.detectors.extreme import ExtremeSignal
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.intelligence import (
    DetectorPair,
    DetectorPairEvidence,
    DetectorRelationship,
    RelationshipClassificationError,
    RelationshipClassifier,
    RelationshipKind,
    RelationshipRule,
)


def _evidence() -> DetectorPairEvidence:
    pair = DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM)
    first = ExtremeSignal(
        SignalState.NOT_DETECTED,
        Direction.NEUTRAL,
        ("extreme-v1",),
        ("context.reference_value",),
        ("NO_EXTREME",),
    )
    second = MomentumSignal(
        SignalState.NOT_DETECTED,
        Direction.NEUTRAL,
        ("momentum-v1",),
        ("momentum.values",),
        ("NO_MOMENTUM",),
    )
    return DetectorPairEvidence(pair, first, second)


@dataclass(slots=True)
class _TypedRule:
    name: str
    matched: bool
    result: DetectorRelationship
    events: list[str]

    def matches(self, evidence: DetectorPairEvidence, /) -> bool:
        self.events.append(f"{self.name}.matches")
        return self.matched

    def classify(self, evidence: DetectorPairEvidence, /) -> DetectorRelationship:
        self.events.append(f"{self.name}.classify")
        return self.result


@dataclass(frozen=True, slots=True)
class _MatchesErrorRule:
    error: RuntimeError

    def matches(self, evidence: DetectorPairEvidence, /) -> bool:
        raise self.error

    def classify(self, evidence: DetectorPairEvidence, /) -> DetectorRelationship:
        raise AssertionError("classify must not be called")


@dataclass(frozen=True, slots=True)
class _ClassifyErrorRule:
    error: RuntimeError

    def matches(self, evidence: DetectorPairEvidence, /) -> bool:
        return True

    def classify(self, evidence: DetectorPairEvidence, /) -> DetectorRelationship:
        raise self.error


def _as_rule(rule: RelationshipRule) -> RelationshipRule:
    return rule


def test_classifier_is_frozen_slotted_and_retains_immutable_rule_tuple() -> None:
    evidence = _evidence()
    result = DetectorRelationship(evidence.pair, RelationshipKind.AGREEMENT)
    rule = _TypedRule("rule", True, result, [])
    rules: tuple[RelationshipRule, ...] = (rule,)
    classifier = RelationshipClassifier(rules)
    assert classifier.rules is rules
    assert not hasattr(classifier, "__dict__")
    with pytest.raises(FrozenInstanceError):
        classifier.rules = ()


def test_classifier_rejects_mutable_rule_container() -> None:
    with pytest.raises(TypeError, match="rules must be a tuple"):
        RelationshipClassifier([])


def test_first_matching_rule_wins_in_insertion_order() -> None:
    evidence = _evidence()
    agreement = DetectorRelationship(evidence.pair, RelationshipKind.AGREEMENT)
    conflict = DetectorRelationship(evidence.pair, RelationshipKind.CONFLICT)
    events: list[str] = []
    rules: tuple[RelationshipRule, ...] = (
        _TypedRule("first", False, conflict, events),
        _TypedRule("second", True, agreement, events),
        _TypedRule("third", True, conflict, events),
    )
    actual = RelationshipClassifier(rules).classify(evidence)
    assert actual is agreement
    assert events == ["first.matches", "second.matches", "second.classify"]


@pytest.mark.parametrize(
    "kind", [RelationshipKind.AGREEMENT, RelationshipKind.CONFLICT]
)
def test_classifier_returns_exact_matching_rule_result(kind: RelationshipKind) -> None:
    evidence = _evidence()
    expected = DetectorRelationship(evidence.pair, kind)
    rule = _TypedRule("matching", True, expected, [])
    assert RelationshipClassifier((rule,)).classify(evidence) is expected


def test_no_match_and_empty_rules_raise_deterministic_domain_error() -> None:
    evidence = _evidence()
    unmatched = _TypedRule(
        "unmatched",
        False,
        DetectorRelationship(evidence.pair, RelationshipKind.CONFLICT),
        [],
    )
    classifiers = (
        RelationshipClassifier((unmatched,)),
        RelationshipClassifier(()),
    )
    for classifier in classifiers:
        with pytest.raises(
            RelationshipClassificationError,
            match="EXTREME/MOMENTUM",
        ):
            classifier.classify(evidence)


def test_classification_is_repeatable_and_does_not_mutate_evidence() -> None:
    evidence = _evidence()
    before = repr(evidence)
    expected = DetectorRelationship(evidence.pair, RelationshipKind.AGREEMENT)
    classifier = RelationshipClassifier((_TypedRule("rule", True, expected, []),))
    assert classifier.classify(evidence) is expected
    assert classifier.classify(evidence) is expected
    assert repr(evidence) == before


def test_structural_rule_works_without_protocol_inheritance() -> None:
    evidence = _evidence()
    expected = DetectorRelationship(evidence.pair, RelationshipKind.AGREEMENT)
    concrete = _TypedRule("structural", True, expected, [])
    rule = _as_rule(concrete)
    assert RelationshipClassifier((rule,)).classify(evidence) is expected
    assert RelationshipRule not in type(concrete).__bases__


def test_matches_exception_propagates_unchanged() -> None:
    error = RuntimeError("matches failed")
    classifier = RelationshipClassifier((_MatchesErrorRule(error),))
    with pytest.raises(RuntimeError) as raised:
        classifier.classify(_evidence())
    assert raised.value is error


def test_classify_exception_propagates_unchanged() -> None:
    error = RuntimeError("classification failed")
    classifier = RelationshipClassifier((_ClassifyErrorRule(error),))
    with pytest.raises(RuntimeError) as raised:
        classifier.classify(_evidence())
    assert raised.value is error


def test_classifier_rejects_invalid_evidence() -> None:
    with pytest.raises(TypeError, match="evidence must be DetectorPairEvidence"):
        RelationshipClassifier(()).classify(object())


def test_public_exports_are_additive_and_backward_compatible() -> None:
    required = {
        "ConfluenceError",
        "DetectorPair",
        "DetectorPairEvidence",
        "DetectorRelationship",
        "RelationshipClassificationError",
        "RelationshipClassifier",
        "RelationshipKind",
        "RelationshipRule",
    }
    assert required <= set(intelligence.__all__)
    assert intelligence.RelationshipClassifier is RelationshipClassifier
    assert intelligence.RelationshipRule is RelationshipRule
