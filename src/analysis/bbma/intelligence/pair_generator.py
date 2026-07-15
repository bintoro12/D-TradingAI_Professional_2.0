"""Deterministic generation of unique unordered detector-identity pairs."""

from dataclasses import dataclass
from itertools import combinations

from src.analysis.bbma.detector_registry import BBMADetectorId

from .contracts import DetectorPair


@dataclass(frozen=True, slots=True)
class DetectorPairGenerator:
    """Generate every unique detector pair without relationship interpretation."""

    def generate(
        self,
        detector_ids: tuple[BBMADetectorId, ...],
    ) -> tuple[DetectorPair, ...]:
        """Validate, canonically order, and pair supplied detector identities."""
        if type(detector_ids) is not tuple:
            raise TypeError("detector_ids must be a tuple of BBMADetectorId values.")
        for identifier in detector_ids:
            if not isinstance(identifier, BBMADetectorId):
                raise TypeError("detector_ids must contain BBMADetectorId values.")
        if len(detector_ids) != len(set(detector_ids)):
            raise ValueError("detector_ids must not contain duplicates.")

        ordered = tuple(sorted(detector_ids, key=lambda identifier: identifier.value))
        return tuple(
            DetectorPair(first, second)
            for first, second in combinations(ordered, 2)
        )


__all__ = ["DetectorPairGenerator"]
