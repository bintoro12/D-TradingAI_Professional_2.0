"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    interfaces.py

Description
-----------
Enterprise abstract interfaces.

Python
------
Python 3.12+
"""

from __future__ import annotations

from abc import ABC
from abc import abstractmethod
from typing import Any


# ==============================================================================
# BASE
# ==============================================================================


class BaseInterface(ABC):
    """
    Root interface for all framework components.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Component name.
        """

    @property
    @abstractmethod
    def version(self) -> str:
        """
        Component version.
        """

    @property
    @abstractmethod
    def is_initialized(self) -> bool:
        """
        Initialization state.
        """


# ==============================================================================
# LIFECYCLE
# ==============================================================================


class LifecycleInterface(BaseInterface):
    """
    Lifecycle contract.
    """

    @abstractmethod
    def initialize(self) -> None:
        """
        Initialize component.
        """

    @abstractmethod
    def shutdown(self) -> None:
        """
        Shutdown component.
        """

    @abstractmethod
    def enable(self) -> None:
        """
        Enable component.
        """

    @abstractmethod
    def disable(self) -> None:
        """
        Disable component.
        """

    @property
    @abstractmethod
    def is_enabled(self) -> bool:
        """
        Enabled state.
        """


# ==============================================================================
# SERIALIZATION
# ==============================================================================


class SerializableInterface(BaseInterface):
    """
    Serialization contract.
    """

    @abstractmethod
    def to_dict(self) -> dict[str, Any]:
        """
        Serialize to dictionary.
        """

    @classmethod
    @abstractmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "SerializableInterface":
        """
        Deserialize from dictionary.
        """

    @abstractmethod
    def to_json(self) -> str:
        """
        Serialize to JSON.
        """

    @classmethod
    @abstractmethod
    def from_json(
        cls,
        value: str,
    ) -> "SerializableInterface":
        """
        Deserialize from JSON.
        """

    @abstractmethod
    def model_dump(self) -> dict[str, Any]:
        """
        Return serialized model.
        """


# ==============================================================================
# EXPORTS
# ==============================================================================


__all__ = (
    "BaseInterface",
    "LifecycleInterface",
    "SerializableInterface",
    "EngineInterface",
    "IndicatorInterface",
    "StrategyInterface",
)
# ==============================================================================
# ENGINE
# ==============================================================================


class EngineInterface(LifecycleInterface, SerializableInterface):
    """
    Base interface for all engines.
    """

    @abstractmethod
    def run(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Execute engine.
        """

    @property
    @abstractmethod
    def healthy(self) -> bool:
        """
        Engine health state.
        """


# ==============================================================================
# INDICATOR
# ==============================================================================


class IndicatorInterface(EngineInterface):
    """
    Base interface for all indicators.
    """

    @abstractmethod
    def calculate(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Calculate indicator values.
        """


# ==============================================================================
# STRATEGY
# ==============================================================================


class StrategyInterface(EngineInterface):
    """
    Base interface for all strategies.
    """

    @abstractmethod
    def generate_signal(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Generate trading signal.
        """
  