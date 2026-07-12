"""Runtime state value object for domain models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(
    slots=True,
    weakref_slot=True,
    kw_only=True,
    repr=False,
    eq=False,
    match_args=False,
)
class RuntimeState:
    """Store the transient lifecycle state of a model instance."""

    dirty: bool = False
    frozen: bool = False
    initialized: bool = False
    validating: bool = False
    deleted: bool = False

    def mark_dirty(self) -> None:
        """Mark the model state as modified."""
        self.dirty = True

    def mark_clean(self) -> None:
        """Mark the model state as unmodified."""
        self.dirty = False

    def freeze(self) -> None:
        """Mark the model state as frozen."""
        self.frozen = True

    def unfreeze(self) -> None:
        """Mark the model state as unfrozen."""
        self.frozen = False

    def initialize(self) -> None:
        """Mark the model state as initialized."""
        self.initialized = True

    def begin_validation(self) -> None:
        """Mark validation as in progress."""
        self.validating = True

    def end_validation(self) -> None:
        """Mark validation as complete."""
        self.validating = False

    def mark_deleted(self) -> None:
        """Mark the model state as deleted."""
        self.deleted = True

    def restore(self) -> None:
        """Mark the model state as not deleted."""
        self.deleted = False

    def reset(self) -> None:
        """Restore every runtime-state flag to its default value."""
        self.dirty = False
        self.frozen = False
        self.initialized = False
        self.validating = False
        self.deleted = False
