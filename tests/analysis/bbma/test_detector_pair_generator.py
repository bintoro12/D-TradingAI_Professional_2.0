"""Tests for deterministic detector-pair generation."""

from dataclasses import FrozenInstanceError
from itertools import permutations

import pytest

from src.analysis.bbma.detector_registry import BBMADetectorId
from src.analysis.bbma.intelligence import (
    DetectorAgreement,
    DetectorConflict,
    DetectorConfluence,
    DetectorPair,
    DetectorPairGenerator,
)


def test_generator_is_frozen_slotted_stateless_and_deterministic() -> None:
    generator = DetectorPairGenerator()
    assert generator == DetectorPairGenerator()
    assert hash(generator) == hash(DetectorPairGenerator())
    assert not hasattr(generator, "__dict__")
    with pytest.raises((FrozenInstanceError, TypeError)):
        generator.state = ()


@pytest.mark.parametrize(
    ("detector_ids", "expected_count"),
    [
        ((), 0),
        ((BBMADetectorId.EXTREME,), 0),
        ((BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM), 1),
        (
            (
                BBMADetectorId.EXTREME,
                BBMADetectorId.MOMENTUM,
                BBMADetectorId.MHV,
            ),
            3,
        ),
        (tuple(BBMADetectorId), 6),
    ],
)
def test_generator_produces_exact_combinatorial_pair_count(
    detector_ids: tuple[BBMADetectorId, ...], expected_count: int
) -> None:
    pairs = DetectorPairGenerator().generate(detector_ids)
    assert len(pairs) == expected_count
    assert len(pairs) == len(detector_ids) * (len(detector_ids) - 1) // 2
    assert len(set(pairs)) == len(pairs)


def test_two_detectors_produce_one_canonical_pair() -> None:
    result = DetectorPairGenerator().generate(
        (BBMADetectorId.REENTRY, BBMADetectorId.EXTREME)
    )
    assert result == (
        DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.REENTRY),
    )


def test_three_detectors_produce_pairs_in_canonical_order() -> None:
    result = DetectorPairGenerator().generate(
        (
            BBMADetectorId.REENTRY,
            BBMADetectorId.EXTREME,
            BBMADetectorId.MOMENTUM,
        )
    )
    assert result == (
        DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM),
        DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.REENTRY),
        DetectorPair(BBMADetectorId.MOMENTUM, BBMADetectorId.REENTRY),
    )


def test_every_input_permutation_produces_identical_output() -> None:
    generator = DetectorPairGenerator()
    expected = generator.generate(tuple(BBMADetectorId))
    for permutation in permutations(BBMADetectorId):
        assert generator.generate(permutation) == expected
        assert tuple(hash(pair) for pair in generator.generate(permutation)) == tuple(
            hash(pair) for pair in expected
        )


def test_duplicate_detector_identifiers_are_rejected() -> None:
    with pytest.raises(ValueError, match="must not contain duplicates"):
        DetectorPairGenerator().generate(
            (
                BBMADetectorId.EXTREME,
                BBMADetectorId.MOMENTUM,
                BBMADetectorId.EXTREME,
            )
        )


@pytest.mark.parametrize("invalid", [[], "EXTREME", None])
def test_non_tuple_input_is_rejected(invalid: object) -> None:
    with pytest.raises(TypeError, match="must be a tuple"):
        DetectorPairGenerator().generate(invalid)


def test_foreign_tuple_member_is_rejected() -> None:
    with pytest.raises(TypeError, match="must contain BBMADetectorId"):
        DetectorPairGenerator().generate((BBMADetectorId.EXTREME, "MOMENTUM"))


def test_existing_intelligence_contracts_remain_compatible() -> None:
    pair = DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.MHV)
    agreement = DetectorAgreement((pair.first, pair.second))
    conflict = DetectorConflict((BBMADetectorId.MOMENTUM,))
    confluence = DetectorConfluence((agreement,), (conflict,))
    assert pair == DetectorPair(BBMADetectorId.MHV, BBMADetectorId.EXTREME)
    assert confluence.agreements == (agreement,)
    assert confluence.conflicts == (conflict,)
