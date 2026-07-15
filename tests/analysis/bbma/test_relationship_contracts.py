"""Tests for immutable detector-relationship domain contracts."""

from dataclasses import FrozenInstanceError

import pytest

import src.analysis.bbma.intelligence as intelligence
from src.analysis.bbma.detector_registry import BBMADetectorId
from src.analysis.bbma.intelligence import (
    DetectorAgreement,
    DetectorConflict,
    DetectorConfluence,
    DetectorPair,
    DetectorPairGenerator,
    DetectorRelationship,
    RelationshipKind,
)


def _pair() -> DetectorPair:
    return DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM)


def test_relationship_kind_has_exact_unique_stable_members() -> None:
    assert set(RelationshipKind) == {
        RelationshipKind.AGREEMENT,
        RelationshipKind.CONFLICT,
    }
    assert {kind.value for kind in RelationshipKind} == {"agreement", "conflict"}
    assert len({kind.value for kind in RelationshipKind}) == len(RelationshipKind)
    assert RelationshipKind("agreement") is RelationshipKind.AGREEMENT
    assert RelationshipKind("conflict") is RelationshipKind.CONFLICT


def test_relationship_is_frozen_slotted_and_has_exact_two_fields() -> None:
    relationship = DetectorRelationship(_pair(), RelationshipKind.AGREEMENT)
    assert DetectorRelationship.__slots__ == ("pair", "kind")
    assert not hasattr(relationship, "__dict__")
    with pytest.raises(FrozenInstanceError):
        relationship.kind = RelationshipKind.CONFLICT


@pytest.mark.parametrize("kind", list(RelationshipKind))
def test_each_relationship_kind_is_constructible(kind: RelationshipKind) -> None:
    pair = _pair()
    relationship = DetectorRelationship(pair, kind)
    assert relationship.pair is pair
    assert relationship.kind is kind


def test_relationship_equality_hashing_and_collection_use_are_deterministic() -> None:
    agreement = DetectorRelationship(_pair(), RelationshipKind.AGREEMENT)
    equivalent = DetectorRelationship(
        DetectorPair(BBMADetectorId.MOMENTUM, BBMADetectorId.EXTREME),
        RelationshipKind.AGREEMENT,
    )
    conflict = DetectorRelationship(_pair(), RelationshipKind.CONFLICT)
    assert agreement == equivalent
    assert agreement != conflict
    assert hash(agreement) == hash(equivalent)
    assert len({agreement, equivalent, conflict}) == 2
    assert {agreement: "agreement"}[equivalent] == "agreement"


def test_invalid_pair_type_is_rejected_deterministically() -> None:
    with pytest.raises(TypeError, match="pair must be a DetectorPair"):
        DetectorRelationship(object(), RelationshipKind.AGREEMENT)


def test_invalid_kind_type_is_rejected_deterministically() -> None:
    with pytest.raises(TypeError, match="kind must be a RelationshipKind"):
        DetectorRelationship(_pair(), "agreement")


def test_relationship_contracts_are_exported_publicly() -> None:
    assert intelligence.DetectorRelationship is DetectorRelationship
    assert intelligence.RelationshipKind is RelationshipKind
    assert "DetectorRelationship" in intelligence.__all__
    assert "RelationshipKind" in intelligence.__all__


def test_existing_intelligence_contracts_remain_compatible() -> None:
    pair = _pair()
    assert DetectorPairGenerator().generate((pair.second, pair.first)) == (pair,)
    agreement = DetectorAgreement((pair.first, pair.second))
    conflict = DetectorConflict((BBMADetectorId.MHV, BBMADetectorId.REENTRY))
    confluence = DetectorConfluence((agreement,), (conflict,))
    assert confluence.agreements == (agreement,)
    assert confluence.conflicts == (conflict,)
