"""Value object for storing domain-model metadata."""

from __future__ import annotations

import uuid

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable


@dataclass(
    slots=True,
    weakref_slot=True,
    kw_only=True,
    repr=False,
    eq=False,
    match_args=False,
)
class ModelMetadata:
    """Store identity, lifecycle, and descriptive metadata for a model."""

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: ModelMetadata._now())
    updated_at: datetime = field(default_factory=lambda: ModelMetadata._now())
    revision: int = 1
    tags: tuple[str, ...] = field(default_factory=tuple)
    description: str = ""
    owner: str | None = None

    def __post_init__(self) -> None:
        """Normalize tags supplied during construction."""
        self.tags = self._normalize_tags(self.tags)

    @staticmethod
    def _now() -> datetime:
        """Return the current time in UTC."""
        return datetime.now(timezone.utc)

    @staticmethod
    def _validate_tag(tag: str) -> str:
        """Return a canonical representation of a tag."""
        return tag.strip()

    @classmethod
    def _normalize_tags(cls, tags: Iterable[str]) -> tuple[str, ...]:
        """Return unique, non-empty tags in alphabetical order."""
        normalized_tags = {
            normalized for tag in tags if (normalized := cls._validate_tag(tag))
        }
        return tuple(sorted(normalized_tags))

    def touch(self) -> None:
        """Update the modification timestamp to the current UTC time."""
        self.updated_at = self._now()

    def bump_revision(self) -> None:
        """Increment the revision and update the modification timestamp."""
        self.revision += 1
        self.touch()

    def has_tag(self, tag: str) -> bool:
        """Return whether the metadata contains the supplied tag.

        Args:
            tag: Tag to look up.

        Returns:
            True when the canonical tag is present; otherwise, False.
        """
        normalized_tag = self._validate_tag(tag)
        return bool(normalized_tag) and normalized_tag in self.tags

    def add_tag(self, tag: str) -> None:
        """Add a tag after canonicalizing the complete tag collection.

        Args:
            tag: Tag to add.
        """
        self.tags = self._normalize_tags((*self.tags, tag))

    def remove_tag(self, tag: str) -> None:
        """Remove a tag when its canonical value is present.

        Args:
            tag: Tag to remove.
        """
        normalized_tag = self._validate_tag(tag)
        self.tags = tuple(
            existing_tag
            for existing_tag in self.tags
            if existing_tag != normalized_tag
        )

    def replace_tags(self, tags: Iterable[str]) -> None:
        """Replace all tags with a canonical immutable collection.

        Args:
            tags: Tags to store.
        """
        self.tags = self._normalize_tags(tags)

    def __eq__(self, other: object) -> bool:
        """Return whether another metadata object has the same UUID."""
        if not isinstance(other, ModelMetadata):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        """Return the hash of this metadata object's UUID."""
        return hash(self.id)
