"""
TradingAI Professional 2.0

Unit Tests
interfaces.py

Sprint 1.8
"""

from __future__ import annotations

from typing import Any

import pytest

from src.core.interfaces import (
    BaseInterface,
    LifecycleInterface,
    SerializableInterface,
    EngineInterface,
    IndicatorInterface,
    StrategyInterface,
)


# ==============================================================================
# TEST FIXTURES
# ==============================================================================


class DummyLifecycle(LifecycleInterface):
    def __init__(self) -> None:
        self._enabled = True
        self._initialized = False

    @property
    def name(self) -> str:
        return "Dummy"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    def initialize(self) -> None:
        self._initialized = True

    def shutdown(self) -> None:
        self._initialized = False

    def enable(self) -> None:
        self._enabled = True

    def disable(self) -> None:
        self._enabled = False

    @property
    def is_enabled(self) -> bool:
        return self._enabled


class DummySerializable(SerializableInterface):
    def __init__(self) -> None:
        self.value = 100

    @property
    def name(self) -> str:
        return "Serializable"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def is_initialized(self) -> bool:
        return True

    def to_dict(self) -> dict[str, Any]:
        return {"value": self.value}

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "DummySerializable":
        obj = cls()
        obj.value = data["value"]
        return obj

    def to_json(self) -> str:
        import json

        return json.dumps(self.to_dict())

    @classmethod
    def from_json(
        cls,
        value: str,
    ) -> "DummySerializable":
        import json

        return cls.from_dict(json.loads(value))

    def model_dump(self) -> dict[str, Any]:
        return self.to_dict()


# ==============================================================================
# BASE INTERFACE
# ==============================================================================


def test_base_interface_is_abstract():
    with pytest.raises(TypeError):
        BaseInterface()


def test_lifecycle_interface_is_abstract():
    with pytest.raises(TypeError):
        LifecycleInterface()


def test_serializable_interface_is_abstract():
    with pytest.raises(TypeError):
        SerializableInterface()


# ==============================================================================
# LIFECYCLE
# ==============================================================================


def test_initialize():
    obj = DummyLifecycle()

    obj.initialize()

    assert obj.is_initialized is True


def test_shutdown():
    obj = DummyLifecycle()

    obj.initialize()
    obj.shutdown()

    assert obj.is_initialized is False


def test_enable():
    obj = DummyLifecycle()

    obj.disable()
    obj.enable()

    assert obj.is_enabled is True


def test_disable():
    obj = DummyLifecycle()

    obj.disable()

    assert obj.is_enabled is False


def test_name():
    obj = DummyLifecycle()

    assert obj.name == "Dummy"


def test_version():
    obj = DummyLifecycle()

    assert obj.version == "1.0.0"


# ==============================================================================
# SERIALIZATION
# ==============================================================================


def test_to_dict():
    obj = DummySerializable()

    assert obj.to_dict() == {"value": 100}


def test_from_dict():
    obj = DummySerializable.from_dict(
        {"value": 250}
    )

    assert obj.value == 250


def test_to_json():
    obj = DummySerializable()

    assert '"value": 100' in obj.to_json()


def test_from_json():
    obj = DummySerializable.from_json(
        '{"value":321}'
    )

    assert obj.value == 321


def test_model_dump():
    obj = DummySerializable()

    assert obj.model_dump() == {"value": 100}


# ==============================================================================
# INHERITANCE
# ==============================================================================


def test_lifecycle_inherits_base():
    obj = DummyLifecycle()

    assert isinstance(
        obj,
        BaseInterface,
    )


def test_serializable_inherits_base():
    obj = DummySerializable()

    assert isinstance(
        obj,
        BaseInterface,
    )


def test_multiple_instances():
    a = DummyLifecycle()
    b = DummyLifecycle()

    assert a is not b
    # ==============================================================================
# ENGINE INTERFACE
# ==============================================================================

class DummyEngine(EngineInterface):
    def __init__(self) -> None:
        self._enabled = True
        self._initialized = False

    @property
    def name(self) -> str:
        return "Engine"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    def initialize(self) -> None:
        self._initialized = True

    def shutdown(self) -> None:
        self._initialized = False

    def enable(self) -> None:
        self._enabled = True

    def disable(self) -> None:
        self._enabled = False

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    def to_dict(self) -> dict[str, Any]:
        return {}

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "DummyEngine":
        return cls()

    def to_json(self) -> str:
        return "{}"

    @classmethod
    def from_json(
        cls,
        value: str,
    ) -> "DummyEngine":
        return cls()

    def model_dump(self) -> dict[str, Any]:
        return {}

    def run(
        self,
        *args,
        **kwargs,
    ) -> str:
        return "running"

    @property
    def healthy(self) -> bool:
        return True


# ==============================================================================
# INDICATOR
# ==============================================================================

class DummyIndicator(DummyEngine, IndicatorInterface):
    def calculate(
        self,
        *args,
        **kwargs,
    ) -> float:
        return 100.0


# ==============================================================================
# STRATEGY
# ==============================================================================

class DummyStrategy(DummyEngine, StrategyInterface):
    def generate_signal(
        self,
        *args,
        **kwargs,
    ) -> str:
        return "BUY"


# ==============================================================================
# ENGINE TESTS
# ==============================================================================

def test_engine_interface_is_abstract():
    with pytest.raises(TypeError):
        EngineInterface()


def test_engine_run():
    engine = DummyEngine()

    assert engine.run() == "running"


def test_engine_health():
    engine = DummyEngine()

    assert engine.healthy is True


def test_engine_initialize():
    engine = DummyEngine()

    engine.initialize()

    assert engine.is_initialized is True


def test_engine_shutdown():
    engine = DummyEngine()

    engine.initialize()
    engine.shutdown()

    assert engine.is_initialized is False


# ==============================================================================
# INDICATOR TESTS
# ==============================================================================

def test_indicator_interface_is_abstract():
    with pytest.raises(TypeError):
        IndicatorInterface()


def test_indicator_calculate():
    indicator = DummyIndicator()

    assert indicator.calculate() == 100.0


def test_indicator_inherits_engine():
    indicator = DummyIndicator()

    assert isinstance(
        indicator,
        EngineInterface,
    )


# ==============================================================================
# STRATEGY TESTS
# ==============================================================================

def test_strategy_interface_is_abstract():
    with pytest.raises(TypeError):
        StrategyInterface()


def test_strategy_generate_signal():
    strategy = DummyStrategy()

    assert strategy.generate_signal() == "BUY"


def test_strategy_inherits_engine():
    strategy = DummyStrategy()

    assert isinstance(
        strategy,
        EngineInterface,
    )