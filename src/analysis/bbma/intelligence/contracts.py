"""Immutable structural contracts for detector confluence intelligence."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from src.analysis.bbma.detector_registry import BBMADetectorId


@dataclass(frozen=True, slots=True)
class DetectorPair:
    """Represent one unique unordered pair of stable detector identities."""

    first: BBMADetectorId
    second: BBMADetectorId

    def __post_init__(self) -> None:
        """Validate and store both identities in canonical value order."""
        if not isinstance(self.first, BBMADetectorId):
            raise TypeError("first must be a BBMADetectorId value.")
        if not isinstance(self.second, BBMADetectorId):
            raise TypeError("second must be a BBMADetectorId value.")
        if self.first == self.second:
            raise ValueError("DetectorPair members must identify different detectors.")
        if self.first.value > self.second.value:
            first = self.first
            object.__setattr__(self, "first", self.second)
            object.__setattr__(self, "second", first)


class RelationshipKind(StrEnum):
    """Identify the two supported structural relationship kinds."""

    AGREEMENT = "agreement"
    CONFLICT = "conflict"


@dataclass(frozen=True, slots=True)
class DetectorRelationship:
    """Associate one detector pair with one structural relationship kind."""

    pair: DetectorPair
    kind: RelationshipKind

    def __post_init__(self) -> None:
        """Reject malformed relationship construction immediately."""
        if not isinstance(self.pair, DetectorPair):
            raise TypeError("pair must be a DetectorPair.")
        if not isinstance(self.kind, RelationshipKind):
            raise TypeError("kind must be a RelationshipKind.")


def _detector_ids(values: object) -> tuple[BBMADetectorId, ...]:
    """Normalize a detector-identity collection deterministically."""
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise TypeError("detector_ids must be an iterable of BBMADetectorId values.")
    normalized: list[BBMADetectorId] = []
    for value in values:
        if not isinstance(value, BBMADetectorId):
            raise TypeError("detector_ids must contain BBMADetectorId values.")
        normalized.append(value)
    if len(normalized) != len(set(normalized)):
        raise ValueError("detector_ids must not contain duplicates.")
    return tuple(sorted(normalized, key=lambda identifier: identifier.value))


@dataclass(frozen=True, slots=True, init=False)
class DetectorAgreement:
    """Represent an immutable collection of agreeing detector identities.

    During the confluence-foundation phase, zero, one, or multiple identities
    are structurally accepted. This does not define or approve relationship-
    classification semantics; cardinality rules belong to future relationship
    discovery.
    """

    detector_ids: tuple[BBMADetectorId, ...]

    def __init__(self, detector_ids: Iterable[BBMADetectorId] = ()) -> None:
        """Detach and canonically order supplied detector identities."""
        object.__setattr__(self, "detector_ids", _detector_ids(detector_ids))


@dataclass(frozen=True, slots=True, init=False)
class DetectorConflict:
    """Represent an immutable collection of conflicting detector identities.

    During the confluence-foundation phase, zero, one, or multiple identities
    are structurally accepted. This does not define or approve relationship-
    classification semantics; cardinality rules belong to future relationship
    discovery.
    """

    detector_ids: tuple[BBMADetectorId, ...]

    def __init__(self, detector_ids: Iterable[BBMADetectorId] = ()) -> None:
        """Detach and canonically order supplied detector identities."""
        object.__setattr__(self, "detector_ids", _detector_ids(detector_ids))


def _agreements(values: object) -> tuple[DetectorAgreement, ...]:
    """Detach one agreement collection without interpreting relationships."""
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise TypeError("agreements must be an iterable of DetectorAgreement values.")
    normalized: list[DetectorAgreement] = []
    for value in values:
        if not isinstance(value, DetectorAgreement):
            raise TypeError("agreements must contain DetectorAgreement values.")
        normalized.append(value)
    if len(normalized) != len(set(normalized)):
        raise ValueError("agreements must not contain duplicates.")
    return tuple(
        sorted(
            normalized,
            key=lambda item: tuple(
                identifier.value for identifier in item.detector_ids
            ),
        )
    )


def _conflicts(values: object) -> tuple[DetectorConflict, ...]:
    """Detach one conflict collection without resolving relationships."""
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise TypeError("conflicts must be an iterable of DetectorConflict values.")
    normalized: list[DetectorConflict] = []
    for value in values:
        if not isinstance(value, DetectorConflict):
            raise TypeError("conflicts must contain DetectorConflict values.")
        normalized.append(value)
    if len(normalized) != len(set(normalized)):
        raise ValueError("conflicts must not contain duplicates.")
    return tuple(
        sorted(
            normalized,
            key=lambda item: tuple(
                identifier.value for identifier in item.detector_ids
            ),
        )
    )


@dataclass(frozen=True, slots=True, init=False)
class DetectorConfluence:
    """Represent immutable structural confluence without classification."""

    agreements: tuple[DetectorAgreement, ...]
    conflicts: tuple[DetectorConflict, ...]

    def __init__(
        self,
        agreements: Iterable[DetectorAgreement] = (),
        conflicts: Iterable[DetectorConflict] = (),
    ) -> None:
        """Detach relationship collections into deterministic tuples."""
        object.__setattr__(self, "agreements", _agreements(agreements))
        object.__setattr__(self, "conflicts", _conflicts(conflicts))


__all__ = [
    "DetectorAgreement",
    "DetectorConflict",
    "DetectorConfluence",
    "DetectorPair",
    "DetectorRelationship",
    "RelationshipKind",
]
