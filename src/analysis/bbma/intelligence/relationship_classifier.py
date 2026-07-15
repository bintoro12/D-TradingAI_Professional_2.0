"""Typed first-match classification of immutable detector-pair evidence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .contracts import DetectorRelationship
from .exceptions import RelationshipClassificationError
from .pair_evidence import DetectorPairEvidence


class RelationshipRule(Protocol):
    """Define one structural relationship classification rule."""

    def matches(self, evidence: DetectorPairEvidence, /) -> bool:
        """Return whether this rule classifies the supplied evidence."""
        ...

    def classify(self, evidence: DetectorPairEvidence, /) -> DetectorRelationship:
        """Return this rule's relationship for previously matched evidence."""
        ...


@dataclass(frozen=True, slots=True)
class RelationshipClassifier:
    """Evaluate typed rules in insertion order and return the first match."""

    rules: tuple[RelationshipRule, ...]

    def __post_init__(self) -> None:
        """Require an immutable rule collection without runtime reflection."""
        if type(self.rules) is not tuple:
            raise TypeError("rules must be a tuple of RelationshipRule values.")

    def classify(self, evidence: DetectorPairEvidence, /) -> DetectorRelationship:
        """Return the exact first matching rule result or raise deterministically."""
        if not isinstance(evidence, DetectorPairEvidence):
            raise TypeError("evidence must be DetectorPairEvidence.")
        for rule in self.rules:
            if rule.matches(evidence):
                return rule.classify(evidence)
        pair = evidence.pair
        raise RelationshipClassificationError(
            "No relationship rule classified detector pair "
            f"{pair.first.value}/{pair.second.value}"
        )


__all__ = ["RelationshipClassifier", "RelationshipRule"]
