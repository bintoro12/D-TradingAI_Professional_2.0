"""Tests for the runtime state value object."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from src.core.models.state import RuntimeState


def test_constructor_uses_default_state() -> None:
    """Runtime state starts with all lifecycle flags disabled."""
    state = RuntimeState()

    assert state.dirty is False
    assert state.frozen is False
    assert state.initialized is False
    assert state.validating is False
    assert state.deleted is False


def test_constructor_stores_explicit_state() -> None:
    """Runtime state retains explicitly supplied lifecycle flags."""
    state = RuntimeState(
        dirty=True,
        frozen=True,
        initialized=True,
        validating=True,
        deleted=True,
    )

    assert state.dirty is True
    assert state.frozen is True
    assert state.initialized is True
    assert state.validating is True
    assert state.deleted is True


def test_mark_dirty_and_clean_toggle_dirty_state() -> None:
    """Dirty transitions affect only the dirty flag."""
    state = RuntimeState()

    state.mark_dirty()
    assert state.dirty is True

    state.mark_clean()
    assert state.dirty is False


def test_freeze_and_unfreeze_toggle_frozen_state() -> None:
    """Frozen transitions affect only the frozen flag."""
    state = RuntimeState()

    state.freeze()
    assert state.frozen is True

    state.unfreeze()
    assert state.frozen is False


def test_initialize_marks_state_initialized() -> None:
    """Initialize enables the initialized state flag."""
    state = RuntimeState()

    state.initialize()

    assert state.initialized is True


def test_validation_transitions_toggle_validating_state() -> None:
    """Validation transitions affect only the validating flag."""
    state = RuntimeState()

    state.begin_validation()
    assert state.validating is True

    state.end_validation()
    assert state.validating is False


def test_delete_and_restore_toggle_deleted_state() -> None:
    """Deletion transitions affect only the deleted flag."""
    state = RuntimeState()

    state.mark_deleted()
    assert state.deleted is True

    state.restore()
    assert state.deleted is False


@pytest.mark.parametrize(
    ("transition", "expected_flags"),
    [
        (RuntimeState.mark_dirty, (True, False, False, False, False)),
        (RuntimeState.mark_clean, (False, False, False, False, False)),
        (RuntimeState.freeze, (False, True, False, False, False)),
        (RuntimeState.unfreeze, (False, False, False, False, False)),
        (RuntimeState.initialize, (False, False, True, False, False)),
        (RuntimeState.begin_validation, (False, False, False, True, False)),
        (RuntimeState.end_validation, (False, False, False, False, False)),
        (RuntimeState.mark_deleted, (False, False, False, False, True)),
        (RuntimeState.restore, (False, False, False, False, False)),
    ],
)
def test_transitions_are_idempotent(
    transition: Callable[[RuntimeState], None],
    expected_flags: tuple[bool, bool, bool, bool, bool],
) -> None:
    """Applying the same state transition repeatedly remains safe."""
    state = RuntimeState()

    transition(state)
    transition(state)

    assert (
        state.dirty,
        state.frozen,
        state.initialized,
        state.validating,
        state.deleted,
    ) == expected_flags


def test_reset_restores_all_default_flags() -> None:
    """Reset clears every state flag after arbitrary transitions."""
    state = RuntimeState(
        dirty=True,
        frozen=True,
        initialized=True,
        validating=True,
        deleted=True,
    )

    state.reset()

    assert state.dirty is False
    assert state.frozen is False
    assert state.initialized is False
    assert state.validating is False
    assert state.deleted is False
