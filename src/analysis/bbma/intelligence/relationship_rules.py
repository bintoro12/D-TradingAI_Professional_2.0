"""Ordered rule collections and explicit instance-owned registration."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

from .relationship_classifier import RelationshipRule


@dataclass(frozen=True, slots=True)
class RelationshipRuleSet:
    """Store an immutable ordered rule collection, preserving duplicates."""

    rules: tuple[RelationshipRule, ...]

    def __post_init__(self) -> None:
        """Require the immutable tuple boundary without inspecting rules."""
        if type(self.rules) is not tuple:
            raise TypeError("rules must be a tuple of RelationshipRule values.")

    def __iter__(self) -> Iterator[RelationshipRule]:
        """Iterate rules deterministically in insertion order."""
        return iter(self.rules)

    def __len__(self) -> int:
        """Return the number of entries, including intentional duplicates."""
        return len(self.rules)

    def is_empty(self) -> bool:
        """Return whether this immutable collection has no rule entries."""
        return not self.rules


@dataclass(slots=True)
class RelationshipRuleRegistry:
    """Build ordered immutable snapshots through explicit registration.

    Duplicate registrations are intentionally preserved as separate entries.
    """

    _rules: list[RelationshipRule] = field(default_factory=list, init=False, repr=False)

    def register(self, rule: RelationshipRule, /) -> None:
        """Append one rule without invoking or inspecting it."""
        self._rules.append(rule)

    def build(self) -> RelationshipRuleSet:
        """Return an immutable snapshot detached from later registrations."""
        return RelationshipRuleSet(tuple(self._rules))

    def __len__(self) -> int:
        """Return the number of registrations, including duplicates."""
        return len(self._rules)

    def is_empty(self) -> bool:
        """Return whether no rules have been registered."""
        return not self._rules


__all__ = ["RelationshipRuleRegistry", "RelationshipRuleSet"]
