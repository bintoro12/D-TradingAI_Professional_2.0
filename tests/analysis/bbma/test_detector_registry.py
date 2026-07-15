"""Tests for the explicit immutable BBMA detector registry."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from unittest.mock import patch

import pytest

from src.analysis.bbma.detector_protocol import BBMADetector
from src.analysis.bbma.detector_registry import (
    BBMADetectorId,
    BBMADetectorRegistry,
    BBMADetectorRegistryEntry,
)
from src.analysis.bbma.detectors.extreme import (
    ExtremeDetector,
    ExtremeDetectorConfig,
)
from src.analysis.bbma.detectors.mhv import MHVDetector, MHVDetectorConfig
from src.analysis.bbma.detectors.momentum import (
    MomentumDetector,
    MomentumDetectorConfig,
)
from src.analysis.bbma.detectors.reentry import (
    ReentryDetector,
    ReentryDetectorConfig,
)


def _entries() -> tuple[BBMADetectorRegistryEntry, ...]:
    return (
        BBMADetectorRegistryEntry(
            BBMADetectorId.EXTREME,
            ExtremeDetector(ExtremeDetectorConfig("extreme-v1")),
        ),
        BBMADetectorRegistryEntry(
            BBMADetectorId.MOMENTUM,
            MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0)),
        ),
        BBMADetectorRegistryEntry(
            BBMADetectorId.MHV,
            MHVDetector(MHVDetectorConfig("mhv-v1")),
        ),
        BBMADetectorRegistryEntry(
            BBMADetectorId.REENTRY,
            ReentryDetector(ReentryDetectorConfig("reentry-v1")),
        ),
    )


def test_registry_construction_and_lookup_preserve_detector_identity() -> None:
    entries = _entries()
    registry = BBMADetectorRegistry(reversed(entries))
    assert len(registry) == 4
    for entry in entries:
        assert registry.lookup(entry.identifier) is entry
        assert registry.lookup(entry.identifier).detector is entry.detector


def test_registry_iteration_is_canonical_and_deterministic() -> None:
    first = BBMADetectorRegistry(reversed(_entries()))
    second = BBMADetectorRegistry(_entries())
    expected = tuple(sorted(BBMADetectorId, key=lambda item: item.value))
    assert tuple(entry.identifier for entry in first) == expected
    assert tuple(entry.identifier for entry in second) == expected


def test_duplicate_identifiers_are_rejected() -> None:
    entry = _entries()[0]
    duplicate = BBMADetectorRegistryEntry(
        BBMADetectorId.EXTREME,
        ExtremeDetector(ExtremeDetectorConfig("extreme-v2")),
    )
    with pytest.raises(ValueError, match="detector identifiers must be unique"):
        BBMADetectorRegistry((entry, duplicate))


def test_unknown_and_malformed_identifier_behavior_is_explicit() -> None:
    registry = BBMADetectorRegistry((_entries()[0],))
    with pytest.raises(KeyError) as missing:
        registry.lookup(BBMADetectorId.MOMENTUM)
    assert missing.value.args == (BBMADetectorId.MOMENTUM,)
    with pytest.raises(TypeError, match="identifier must be a BBMADetectorId"):
        registry.lookup("EXTREME")  # type: ignore[arg-type]


def test_registry_entries_and_registry_are_immutable_and_slotted() -> None:
    entry = _entries()[0]
    registry = BBMADetectorRegistry((entry,))
    assert not hasattr(entry, "__dict__")
    assert not hasattr(registry, "__dict__")
    with pytest.raises(FrozenInstanceError):
        entry.identifier = BBMADetectorId.MHV  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        registry._entries = ()  # type: ignore[misc]


def test_identifier_and_detector_type_must_match() -> None:
    with pytest.raises(TypeError, match="EXTREME requires ExtremeDetector"):
        BBMADetectorRegistryEntry(
            BBMADetectorId.EXTREME,
            MHVDetector(MHVDetectorConfig("mhv-v1")),
        )


def test_all_registered_detectors_conform_to_runtime_protocol() -> None:
    registry = BBMADetectorRegistry(_entries())
    assert all(isinstance(entry.detector, BBMADetector) for entry in registry)


def test_registry_construction_and_lookup_never_execute_detectors() -> None:
    with (
        patch.object(ExtremeDetector, "detect") as extreme,
        patch.object(MomentumDetector, "detect") as momentum,
        patch.object(MHVDetector, "detect") as mhv,
        patch.object(ReentryDetector, "detect") as reentry,
    ):
        registry = BBMADetectorRegistry(_entries())
        for identifier in BBMADetectorId:
            registry.lookup(identifier)
    for detect in (extreme, momentum, mhv, reentry):
        detect.assert_not_called()


def test_existing_detector_construction_and_public_api_remain_unchanged() -> None:
    extreme = ExtremeDetector(ExtremeDetectorConfig("extreme-v1"))
    entry = BBMADetectorRegistryEntry(BBMADetectorId.EXTREME, extreme)
    assert entry.detector is extreme
    assert extreme.config.rule_set_id == "extreme-v1"
