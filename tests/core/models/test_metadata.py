"""Tests for the model metadata value object."""

from __future__ import annotations

import uuid

from datetime import datetime, timedelta, timezone

import pytest

from src.core.models.metadata import ModelMetadata


def test_constructor_stores_explicit_metadata_values() -> None:
    """Constructor stores supplied values and normalizes supplied tags."""
    identifier = uuid.uuid4()
    created_at = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    updated_at = datetime(2026, 1, 3, 4, 5, 6, tzinfo=timezone.utc)

    metadata = ModelMetadata(
        id=identifier,
        created_at=created_at,
        updated_at=updated_at,
        revision=7,
        tags=(" market ", "alpha"),
        description="Price model",
        owner="quant-team",
    )

    assert metadata.id == identifier
    assert metadata.created_at == created_at
    assert metadata.updated_at == updated_at
    assert metadata.revision == 7
    assert metadata.tags == ("alpha", "market")
    assert metadata.description == "Price model"
    assert metadata.owner == "quant-team"


def test_constructor_generates_unique_uuid_and_utc_timestamps() -> None:
    """Default construction creates UUID identity and UTC lifecycle timestamps."""
    first = ModelMetadata()
    second = ModelMetadata()

    assert isinstance(first.id, uuid.UUID)
    assert first.id != second.id
    assert first.created_at.tzinfo is timezone.utc
    assert first.updated_at.tzinfo is timezone.utc
    assert first.created_at <= first.updated_at
    assert first.revision == 1
    assert first.tags == ()
    assert first.description == ""
    assert first.owner is None


def test_touch_updates_only_updated_at() -> None:
    """Touch preserves all metadata except the UTC modification timestamp."""
    original_updated_at = datetime.now(timezone.utc) - timedelta(days=1)
    metadata = ModelMetadata(updated_at=original_updated_at, revision=3)

    metadata.touch()

    assert metadata.updated_at > original_updated_at
    assert metadata.updated_at.tzinfo is timezone.utc
    assert metadata.revision == 3


def test_bump_revision_increments_revision_and_touches_metadata() -> None:
    """Revision increments while refreshing the UTC modification timestamp."""
    original_updated_at = datetime.now(timezone.utc) - timedelta(days=1)
    metadata = ModelMetadata(revision=4, updated_at=original_updated_at)

    metadata.bump_revision()

    assert metadata.revision == 5
    assert metadata.updated_at > original_updated_at
    assert metadata.updated_at.tzinfo is timezone.utc


def test_add_tag_normalizes_and_sorts_tags() -> None:
    """Adding a tag stores its canonical value in alphabetical order."""
    metadata = ModelMetadata(tags=("zeta",))

    metadata.add_tag("  alpha  ")

    assert metadata.tags == ("alpha", "zeta")


def test_add_tag_does_not_duplicate_existing_canonical_tag() -> None:
    """Adding an existing tag leaves the immutable collection unique."""
    metadata = ModelMetadata(tags=("market",))

    metadata.add_tag(" market ")

    assert metadata.tags == ("market",)


def test_remove_tag_removes_canonical_tag_and_ignores_unknown_tag() -> None:
    """Removing tags supports whitespace and leaves unknown tags untouched."""
    metadata = ModelMetadata(tags=("alpha", "beta"))

    metadata.remove_tag(" beta ")
    metadata.remove_tag("missing")

    assert metadata.tags == ("alpha",)


def test_replace_tags_replaces_with_normalized_immutable_tags() -> None:
    """Replacing tags removes duplicates, blank values, and surrounding whitespace."""
    metadata = ModelMetadata(tags=("old",))

    metadata.replace_tags((" zeta ", "alpha", "zeta", "", "   "))

    assert metadata.tags == ("alpha", "zeta")
    assert isinstance(metadata.tags, tuple)


def test_invalid_blank_tags_are_ignored() -> None:
    """Empty and whitespace-only tag values are not stored or matched."""
    metadata = ModelMetadata(tags=("", "  ", "\t", "valid"))

    metadata.add_tag("\n")
    metadata.remove_tag(" ")

    assert metadata.tags == ("valid",)
    assert not metadata.has_tag("")
    assert not metadata.has_tag("   ")


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("alpha", True),
        (" alpha ", True),
        ("missing", False),
    ],
)
def test_has_tag_uses_canonical_tag_values(tag: str, expected: bool) -> None:
    """Tag lookups use the same normalization as tag mutations."""
    metadata = ModelMetadata(tags=("alpha", "beta"))

    assert metadata.has_tag(tag) is expected


def test_equality_is_based_only_on_uuid() -> None:
    """Metadata instances compare equal only when their UUIDs match."""
    identifier = uuid.uuid4()
    matching = ModelMetadata(id=identifier, revision=99, tags=("other",))
    metadata = ModelMetadata(id=identifier, description="different")

    assert metadata == matching
    assert metadata != ModelMetadata()
    assert metadata.__eq__(object()) is NotImplemented


def test_hash_uses_uuid() -> None:
    """Equal UUIDs produce equal metadata hashes."""
    identifier = uuid.uuid4()
    metadata = ModelMetadata(id=identifier)

    assert hash(metadata) == hash(identifier)
    assert len({metadata, ModelMetadata(id=identifier)}) == 1
