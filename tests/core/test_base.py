from __future__ import annotations

import copy
from datetime import datetime
from time import sleep
from uuid import UUID

import pytest

from src.core.base import (
    BaseComponent,
)

# ==============================================================================
# TEST FIXTURE
# ==============================================================================


class DummyComponent(BaseComponent):
    """Concrete component used for testing."""


# ==============================================================================
# METADATA
# ==============================================================================


def test_default_name():
    """Component name defaults to class name."""

    component = DummyComponent()

    assert component.name == "DummyComponent"


def test_custom_name():
    """Custom component name."""

    component = DummyComponent(name="Engine")

    assert component.name == "Engine"


def test_id_is_valid_uuid():
    """ID should be a valid UUID string."""

    component = DummyComponent()

    UUID(component.id)


def test_created_at_is_datetime():
    component = DummyComponent()

    assert isinstance(component.created_at, datetime)


def test_updated_at_is_datetime():
    component = DummyComponent()

    assert isinstance(component.updated_at, datetime)


def test_touch_updates_timestamp():
    component = DummyComponent()

    before = component.updated_at

    sleep(0.001)

    component.touch()

    assert component.updated_at > before


# ==============================================================================
# TAG MANAGEMENT
# ==============================================================================


def test_add_tag():
    component = DummyComponent()

    component.add_tag("AI")

    assert component.has_tag("AI")


def test_remove_tag():
    component = DummyComponent()

    component.add_tag("AI")
    component.remove_tag("AI")

    assert not component.has_tag("AI")


def test_remove_unknown_tag():
    component = DummyComponent()

    component.remove_tag("UNKNOWN")

    assert component.tags == set()


def test_multiple_tags():
    component = DummyComponent()

    component.add_tag("AI")
    component.add_tag("MT5")
    component.add_tag("Risk")

    assert component.tags == {
        "AI",
        "MT5",
        "Risk",
    }


def test_duplicate_tag():
    component = DummyComponent()

    component.add_tag("AI")
    component.add_tag("AI")

    assert len(component.tags) == 1


# ==============================================================================
# LIFECYCLE
# ==============================================================================


def test_initialize():
    component = DummyComponent()

    component.initialize()

    assert component.is_initialized


def test_shutdown():
    component = DummyComponent()

    component.initialize()
    component.shutdown()

    assert not component.is_initialized


def test_initialize_shutdown_cycle():
    component = DummyComponent()

    component.initialize()
    component.shutdown()
    component.initialize()

    assert component.is_initialized


# ==============================================================================
# ENABLE / DISABLE
# ==============================================================================


def test_default_enabled():
    component = DummyComponent()

    assert component.is_enabled


def test_disable():
    component = DummyComponent()

    component.disable()

    assert not component.is_enabled


def test_enable():
    component = DummyComponent()

    component.disable()
    component.enable()

    assert component.is_enabled


# ==============================================================================
# BASIC STATE
# ==============================================================================


def test_state_contains_required_keys():
    component = DummyComponent()

    state = component.state

    expected = {
        "id",
        "name",
        "version",
        "enabled",
        "initialized",
        "disposed",
        "created_at",
        "updated_at",
        "tags",
    }

    assert expected.issubset(state.keys())
    # ==============================================================================
# DICT SERIALIZATION
# ==============================================================================


def test_to_dict():
    component = DummyComponent(name="Engine")

    component.add_tag("AI")

    data = component.to_dict()

    assert data["name"] == "Engine"
    assert data["version"] == "1.0.0"
    assert data["enabled"] is True
    assert data["initialized"] is False
    assert data["disposed"] is False
    assert data["tags"] == ["AI"]


def test_model_dump():
    component = DummyComponent()

    assert component.model_dump() == component.to_dict()


def test_from_dict():
    component = DummyComponent(name="Original")

    component.add_tag("AI")
    component.initialize()

    data = component.to_dict()

    restored = DummyComponent.from_dict(data)

    assert restored.name == component.name
    assert restored.version == component.version
    assert restored.is_initialized is True
    assert restored.has_tag("AI")


# ==============================================================================
# JSON
# ==============================================================================


def test_to_json():
    component = DummyComponent(name="Engine")

    text = component.to_json()

    assert '"name": "Engine"' in text
    assert '"version": "1.0.0"' in text


def test_from_json():
    component = DummyComponent()

    component.add_tag("AI")

    text = component.to_json()

    restored = DummyComponent.from_json(text)

    assert restored.has_tag("AI")
    assert restored.name == component.name


# ==============================================================================
# YAML
# ==============================================================================


def test_to_yaml():
    component = DummyComponent(name="Engine")

    text = component.to_yaml()

    assert "name" in text
    assert "Engine" in text


def test_yaml_roundtrip():
    component = DummyComponent()

    component.add_tag("AI")
    component.add_tag("MT5")

    text = component.to_yaml()

    restored = DummyComponent.from_yaml(text)

    assert restored.has_tag("AI")
    assert restored.has_tag("MT5")


def test_simple_yaml_parser():
    yaml_text = """
name: "Demo"
version: "1.0.0"
tags:
  - "AI"
"""

    data = DummyComponent._from_simple_yaml(yaml_text)

    assert data["name"] == "Demo"
    assert data["version"] == "1.0.0"
    assert data["tags"] == ["AI"]


# ==============================================================================
# PICKLE
# ==============================================================================


def test_to_pickle():
    component = DummyComponent()

    data = component.to_pickle()

    assert isinstance(data, bytes)
    assert len(data) > 0


def test_from_pickle():
    component = DummyComponent()

    component.add_tag("Risk")

    payload = component.to_pickle()

    restored = DummyComponent.from_pickle(payload)

    assert restored.has_tag("Risk")


# ==============================================================================
# INVALID INPUT
# ==============================================================================


@pytest.mark.parametrize(
    "method,arg",
    [
        (DummyComponent.from_json, None),
        (DummyComponent.from_yaml, None),
        (DummyComponent.from_pickle, None),
        (DummyComponent.from_dict, None),
    ],
)
def test_none_input_validation(method, arg):
    with pytest.raises((TypeError, ValueError)):
        method(arg)
        # ==============================================================================
# COPY / CLONE
# ==============================================================================

def test_clone():
    component = DummyComponent(name="Clone")

    cloned = component.clone()

    assert cloned is not component
    assert cloned.name == component.name
    assert cloned.id != component.id


def test_copy():
    component = DummyComponent(name="Copy")

    copied = copy.copy(component)

    assert copied is not component
    assert copied.name == component.name
    assert copied.id != component.id


def test_deepcopy():
    component = DummyComponent(name="Deep")

    component.add_tag("AI")

    copied = copy.deepcopy(component)

    assert copied is not component
    assert copied.tags == component.tags


# ==============================================================================
# METADATA COPY
# ==============================================================================


def test_copy_metadata():
    source = DummyComponent(name="Source")

    source.add_tag("AI")

    target = DummyComponent(name="Target")

    target.copy_metadata(source)

    assert target.name == source.name
    assert target.version == source.version
    assert target.tags == source.tags


# ==============================================================================
# EQUALITY
# ==============================================================================


def test_equality_same_object():
    component = DummyComponent()

    assert component == component


def test_equality_different_objects():
    a = DummyComponent()

    b = DummyComponent()

    assert a != b


def test_hash():
    component = DummyComponent()

    assert isinstance(hash(component), int)


# ==============================================================================
# STRING REPRESENTATION
# ==============================================================================


def test_repr():
    component = DummyComponent(name="Engine")

    text = repr(component)

    assert "DummyComponent" in text
    assert "Engine" in text


def test_str():
    component = DummyComponent(name="Engine")

    assert str(component) == "Engine"


# ==============================================================================
# HEALTH
# ==============================================================================


def test_health():
    component = DummyComponent()

    report = component.health()

    assert isinstance(report, dict)
    assert report["component"] == component.name


def test_is_alive():
    component = DummyComponent()

    assert not component.is_alive

    component.initialize()

    assert component.is_alive


# ==============================================================================
# SNAPSHOT
# ==============================================================================


def test_snapshot():
    component = DummyComponent()

    snapshot = component.snapshot()

    assert "metadata" in snapshot
    assert "health" in snapshot


# ==============================================================================
# DEBUG
# ==============================================================================


def test_debug_info():
    component = DummyComponent()

    info = component.debug_info()

    assert info["class"] == "DummyComponent"
    assert "state" in info
    assert "health" in info


# ==============================================================================
# CONTEXT
# ==============================================================================


def test_context_exists():
    component = DummyComponent()

    assert component.context is not None


def test_logger_property():
    component = DummyComponent()

    assert component.logger is None


def test_config_property():
    component = DummyComponent()

    assert component.config is None


def test_metrics_property():
    component = DummyComponent()

    assert component.metrics is None


# ==============================================================================
# DEPENDENCY
# ==============================================================================


def test_resolve_or_none():
    component = DummyComponent()

    assert component.resolve_or_none("missing") is None


# ==============================================================================
# DISPOSE
# ==============================================================================


def test_dispose():
    component = DummyComponent()

    component.initialize()

    component.dispose()

    assert component.is_disposed


def test_dispose_twice():
    component = DummyComponent()

    component.dispose()
    component.dispose()

    assert component.is_disposed
