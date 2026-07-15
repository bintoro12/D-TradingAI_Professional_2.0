"""Explicit immutable catalog of available BBMA detector instances."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum

from src.analysis.bbma.detector_protocol import BBMADetector
from src.analysis.bbma.detectors.extreme import ExtremeDetector
from src.analysis.bbma.detectors.mhv import MHVDetector
from src.analysis.bbma.detectors.momentum import MomentumDetector
from src.analysis.bbma.detectors.reentry import ReentryDetector

type BBMADetectorInstance = (
    ExtremeDetector | MomentumDetector | MHVDetector | ReentryDetector
)


class BBMADetectorId(StrEnum):
    """Provide stable identifiers for the four established BBMA detectors."""

    EXTREME = "EXTREME"
    MOMENTUM = "MOMENTUM"
    MHV = "MHV"
    REENTRY = "REENTRY"


_DETECTOR_TYPES: dict[BBMADetectorId, type[BBMADetectorInstance]] = {
    BBMADetectorId.EXTREME: ExtremeDetector,
    BBMADetectorId.MOMENTUM: MomentumDetector,
    BBMADetectorId.MHV: MHVDetector,
    BBMADetectorId.REENTRY: ReentryDetector,
}


@dataclass(frozen=True, slots=True)
class BBMADetectorRegistryEntry:
    """Associate one stable identifier with one compatible detector instance."""

    identifier: BBMADetectorId
    detector: BBMADetectorInstance

    def __post_init__(self) -> None:
        """Reject malformed or mismatched catalog metadata immediately."""
        if not isinstance(self.identifier, BBMADetectorId):
            raise TypeError("identifier must be a BBMADetectorId.")
        expected_type = _DETECTOR_TYPES[self.identifier]
        if not isinstance(self.detector, expected_type):
            raise TypeError(
                f"{self.identifier.value} requires {expected_type.__name__}."
            )
        if not isinstance(self.detector, BBMADetector):
            raise TypeError("detector must implement BBMADetector.")


@dataclass(frozen=True, slots=True, init=False)
class BBMADetectorRegistry:
    """Store explicitly supplied entries in canonical identifier order."""

    _entries: tuple[BBMADetectorRegistryEntry, ...]

    def __init__(self, entries: Iterable[BBMADetectorRegistryEntry]) -> None:
        """Validate, deduplicate, and canonically order supplied entries."""
        supplied = self._validated_entries(entries)

        identifiers = tuple(entry.identifier for entry in supplied)
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("detector identifiers must be unique.")
        ordered = tuple(sorted(supplied, key=lambda entry: entry.identifier.value))
        object.__setattr__(self, "_entries", ordered)

    @staticmethod
    def _validated_entries(entries: object) -> tuple[BBMADetectorRegistryEntry, ...]:
        """Normalize the constructor boundary to validated immutable entries."""
        if isinstance(entries, (str, bytes)) or not isinstance(entries, Iterable):
            raise TypeError("entries must be an iterable of registry entries.")
        supplied: list[BBMADetectorRegistryEntry] = []
        for entry in entries:
            if not isinstance(entry, BBMADetectorRegistryEntry):
                raise TypeError("entries must contain registry entries.")
            supplied.append(entry)
        return tuple(supplied)

    def __iter__(self) -> Iterator[BBMADetectorRegistryEntry]:
        """Iterate entries in canonical identifier order."""
        return iter(self._entries)

    def __len__(self) -> int:
        """Return the number of explicitly registered detectors."""
        return len(self._entries)

    def lookup(self, identifier: BBMADetectorId) -> BBMADetectorRegistryEntry:
        """Return a registered entry or raise a deterministic ``KeyError``."""
        if not isinstance(identifier, BBMADetectorId):
            raise TypeError("identifier must be a BBMADetectorId.")
        for entry in self._entries:
            if entry.identifier is identifier:
                return entry
        raise KeyError(identifier)


__all__ = [
    "BBMADetectorId",
    "BBMADetectorInstance",
    "BBMADetectorRegistry",
    "BBMADetectorRegistryEntry",
]
