"""Immutable configuration for SDS-103 direction-conflict resolution."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ConflictMode(StrEnum):
    """Define the approved direction-conflict resolution modes."""

    DEFAULT_REJECT = "default_reject"
    PRIORITY = "priority"


@dataclass(frozen=True, slots=True)
class ConflictPolicy:
    """Configure rule-ID priority using immutable tuple position."""

    mode: ConflictMode = ConflictMode.DEFAULT_REJECT
    priority_rule_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Validate explicit mode and ordered rule-ID configuration."""
        if not isinstance(self.mode, ConflictMode):
            raise ValueError("mode must be a ConflictMode.")
        if not isinstance(self.priority_rule_ids, tuple):
            raise ValueError("priority rule IDs must be an immutable tuple.")
        if any(
            not isinstance(rule_id, str) or not rule_id.strip()
            for rule_id in self.priority_rule_ids
        ):
            raise ValueError("priority rule IDs must not be blank.")
        if len(self.priority_rule_ids) != len(set(self.priority_rule_ids)):
            raise ValueError("priority rule IDs must be unique.")
        if self.mode is ConflictMode.DEFAULT_REJECT and self.priority_rule_ids:
            raise ValueError("DEFAULT_REJECT must not define priority rule IDs.")
        if self.mode is ConflictMode.PRIORITY and not self.priority_rule_ids:
            raise ValueError("PRIORITY requires at least one priority rule ID.")


__all__ = ["ConflictMode", "ConflictPolicy"]
