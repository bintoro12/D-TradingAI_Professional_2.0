"""Tests for immutable rule sets and explicit rule registration."""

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
    RelationshipClassifier,
    RelationshipKind,
    RelationshipRule,
    RelationshipRuleRegistry,
    RelationshipRuleSet,
)


def _evidence() -> DetectorPairEvidence:
    pair = DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM)
    return DetectorPairEvidence(
        pair,
        ExtremeSignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("extreme-v1",),
            ("context.reference_value",),
            ("NO_EXTREME",),
        ),
        MomentumSignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("momentum-v1",),
            ("momentum.values",),
            ("NO_MOMENTUM",),
        ),
    )


@dataclass(slots=True)
class _TypedRule:
    name: str
    matched: bool
    result: DetectorRelationship
    calls: list[str]

    def matches(self, evidence: DetectorPairEvidence, /) -> bool:
        self.calls.append(f"{self.name}.matches")
        return self.matched

    def classify(self, evidence: DetectorPairEvidence, /) -> DetectorRelationship:
        self.calls.append(f"{self.name}.classify")
        return self.result


def _rule(
    name: str = "rule",
    *,
    matched: bool = True,
    kind: RelationshipKind = RelationshipKind.AGREEMENT,
    calls: list[str] | None = None,
) -> _TypedRule:
    evidence = _evidence()
    return _TypedRule(
        name,
        matched,
        DetectorRelationship(evidence.pair, kind),
        [] if calls is None else calls,
    )


def test_empty_rule_set_is_frozen_slotted_and_deterministic() -> None:
    rule_set = RelationshipRuleSet(())
    assert rule_set.is_empty()
    assert len(rule_set) == 0
    assert tuple(rule_set) == ()
    assert not hasattr(rule_set, "__dict__")
    with pytest.raises(FrozenInstanceError):
        rule_set.rules = ()


def test_rule_set_rejects_mutable_rule_container() -> None:
    with pytest.raises(TypeError, match="rules must be a tuple"):
        RelationshipRuleSet([])


def test_nonempty_rule_set_preserves_order_duplicates_and_invokes_nothing() -> None:
    calls: list[str] = []
    first = _rule("first", calls=calls)
    second = _rule("second", calls=calls)
    rules: tuple[RelationshipRule, ...] = (first, second, first)
    rule_set = RelationshipRuleSet(rules)
    assert rule_set.rules is rules
    assert tuple(rule_set) == rules
    assert tuple(rule_set) == rules
    assert len(rule_set) == 3
    assert not rule_set.is_empty()
    assert rule_set.rules[0] is rule_set.rules[2]
    assert calls == []


def test_empty_registry_builds_empty_immutable_snapshot() -> None:
    registry = RelationshipRuleRegistry()
    assert registry.is_empty()
    assert len(registry) == 0
    snapshot = registry.build()
    assert isinstance(snapshot, RelationshipRuleSet)
    assert snapshot == RelationshipRuleSet(())


def test_registry_preserves_registration_order_and_duplicates_without_invocation(
) -> None:
    calls: list[str] = []
    first = _rule("first", calls=calls)
    second = _rule("second", calls=calls)
    registry = RelationshipRuleRegistry()
    registry.register(first)
    registry.register(second)
    registry.register(first)
    assert len(registry) == 3
    assert not registry.is_empty()
    assert registry.build().rules == (first, second, first)
    assert calls == []


def test_built_snapshot_is_detached_from_later_registration() -> None:
    first = _rule("first")
    second = _rule("second")
    registry = RelationshipRuleRegistry()
    registry.register(first)
    earlier = registry.build()
    registry.register(second)
    later = registry.build()
    assert earlier.rules == (first,)
    assert later.rules == (first, second)


def test_repeated_build_without_registration_is_deterministic() -> None:
    registry = RelationshipRuleRegistry()
    registry.register(_rule())
    first = registry.build()
    second = registry.build()
    assert first == second
    assert first.rules == second.rules


def test_separate_registries_do_not_share_mutable_state() -> None:
    first = RelationshipRuleRegistry()
    second = RelationshipRuleRegistry()
    first.register(_rule())
    assert len(first) == 1
    assert second.is_empty()
    assert second.build() == RelationshipRuleSet(())


def test_rule_set_tuple_integrates_with_existing_first_match_classifier() -> None:
    evidence = _evidence()
    calls: list[str] = []
    first = _TypedRule(
        "first",
        False,
        DetectorRelationship(evidence.pair, RelationshipKind.CONFLICT),
        calls,
    )
    expected = DetectorRelationship(evidence.pair, RelationshipKind.AGREEMENT)
    second = _TypedRule("second", True, expected, calls)
    later = _TypedRule("later", True, first.result, calls)
    rule_set = RelationshipRuleSet((first, second, later))
    actual = RelationshipClassifier(rules=rule_set.rules).classify(evidence)
    assert actual is expected
    assert calls == ["first.matches", "second.matches", "second.classify"]


def test_tuple_based_classifier_construction_remains_compatible() -> None:
    evidence = _evidence()
    expected = DetectorRelationship(evidence.pair, RelationshipKind.CONFLICT)
    rule = _TypedRule("rule", True, expected, [])
    assert RelationshipClassifier(rules=(rule,)).classify(evidence) is expected


def test_new_and_existing_public_exports_are_available() -> None:
    required = {
        "DetectorPairEvidence",
        "DetectorRelationship",
        "RelationshipClassificationError",
        "RelationshipClassifier",
        "RelationshipKind",
        "RelationshipRule",
        "RelationshipRuleRegistry",
        "RelationshipRuleSet",
    }
    assert required <= set(intelligence.__all__)
    assert intelligence.RelationshipRuleRegistry is RelationshipRuleRegistry
    assert intelligence.RelationshipRuleSet is RelationshipRuleSet
