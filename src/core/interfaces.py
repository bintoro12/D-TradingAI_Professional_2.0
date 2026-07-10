"""
TradingAI Professional 2.0
Enterprise Trading Framework

File        : interfaces.py
Package     : src.core

Description
-----------
Central interface definitions for the TradingAI framework.

All framework components should depend on these interfaces
instead of concrete implementations.

Design Principles
-----------------
- Interface Segregation Principle (ISP)
- Dependency Inversion Principle (DIP)
- Generic where appropriate
- Fully typed
- Production Ready
"""

from __future__ import annotations

from abc import ABC
from abc import abstractmethod

from pathlib import Path

from typing import (
    Any,
    Generic,
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    Sequence,
    TypeVar,
)

# ==============================================================================
# GENERIC TYPES
# ==============================================================================

T = TypeVar("T")

K = TypeVar("K")

V = TypeVar("V")

ModelT = TypeVar("ModelT")

ResultT = TypeVar("ResultT")

# ==============================================================================
# LIFECYCLE
# ==============================================================================


class ILifecycle(ABC):
    """
    Component lifecycle contract.
    """

    @abstractmethod
    def initialize(self) -> None:
        """
        Initialize component.
        """
        raise NotImplementedError

    @abstractmethod
    def start(self) -> None:
        """
        Start component.
        """
        raise NotImplementedError

    @abstractmethod
    def stop(self) -> None:
        """
        Stop component.
        """
        raise NotImplementedError

    @abstractmethod
    def shutdown(self) -> None:
        """
        Shutdown component.
        """
        raise NotImplementedError


# ==============================================================================
# RESETTABLE
# ==============================================================================


class IResettable(ABC):

    @abstractmethod
    def reset(self) -> None:
        """
        Reset internal state.
        """
        raise NotImplementedError


# ==============================================================================
# VALIDATABLE
# ==============================================================================


class IValidatable(ABC):

    @abstractmethod
    def validate(self) -> None:
        """
        Validate object.
        """
        raise NotImplementedError


# ==============================================================================
# SERIALIZABLE
# ==============================================================================


class ISerializable(ABC):

    @abstractmethod
    def to_dict(self) -> dict[str, Any]:
        """
        Serialize to dictionary.
        """
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
    ) -> "ISerializable":
        """
        Create object from dictionary.
        """
        raise NotImplementedError

    @abstractmethod
    def to_json(self) -> str:
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def from_json(
        cls,
        text: str,
    ) -> "ISerializable":
        raise NotImplementedError


# ==============================================================================
# COPYABLE
# ==============================================================================


class ICopyable(ABC):

    @abstractmethod
    def copy(self: T) -> T:
        """
        Deep copy.
        """
        raise NotImplementedError


# ==============================================================================
# PERSISTABLE
# ==============================================================================


class IPersistable(ABC):

    @abstractmethod
    def save(
        self,
        path: str | Path,
    ) -> None:
        """
        Save object.
        """
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def load(
        cls,
        path: str | Path,
    ):
        """
        Load object.
        """
        raise NotImplementedError
    # ==============================================================================
# REPOSITORY
# ==============================================================================


class IRepository(ABC, Generic[ModelT]):
    """
    Repository contract.
    """

    @abstractmethod
    def add(self, entity: ModelT) -> None:
        """
        Add entity.
        """
        raise NotImplementedError

    @abstractmethod
    def update(self, entity: ModelT) -> None:
        """
        Update entity.
        """
        raise NotImplementedError

    @abstractmethod
    def delete(self, entity: ModelT) -> None:
        """
        Delete entity.
        """
        raise NotImplementedError

    @abstractmethod
    def get(self, identifier: Any) -> ModelT:
        """
        Get entity by identifier.
        """
        raise NotImplementedError

    @abstractmethod
    def exists(self, identifier: Any) -> bool:
        """
        Check whether entity exists.
        """
        raise NotImplementedError

    @abstractmethod
    def list(self) -> list[ModelT]:
        """
        Return all entities.
        """
        raise NotImplementedError

    @abstractmethod
    def count(self) -> int:
        """
        Return total entity count.
        """
        raise NotImplementedError

    @abstractmethod
    def clear(self) -> None:
        """
        Remove all entities.
        """
        raise NotImplementedError


# ==============================================================================
# ASYNC REPOSITORY
# ==============================================================================


class IAsyncRepository(ABC, Generic[ModelT]):
    """
    Asynchronous repository contract.
    """

    @abstractmethod
    async def add(self, entity: ModelT) -> None:
        raise NotImplementedError

    @abstractmethod
    async def update(self, entity: ModelT) -> None:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, entity: ModelT) -> None:
        raise NotImplementedError

    @abstractmethod
    async def get(self, identifier: Any) -> ModelT:
        raise NotImplementedError

    @abstractmethod
    async def exists(self, identifier: Any) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> list[ModelT]:
        raise NotImplementedError

    @abstractmethod
    async def count(self) -> int:
        raise NotImplementedError

    @abstractmethod
    async def clear(self) -> None:
        raise NotImplementedError


# ==============================================================================
# SERVICE
# ==============================================================================


class IService(ABC):
    """
    Business service contract.
    """

    @abstractmethod
    def execute(self, *args: Any, **kwargs: Any) -> Any:
        """
        Execute service.
        """
        raise NotImplementedError


# ==============================================================================
# FACTORY
# ==============================================================================


class IFactory(ABC, Generic[T]):
    """
    Object factory contract.
    """

    @abstractmethod
    def create(self, *args: Any, **kwargs: Any) -> T:
        """
        Create object.
        """
        raise NotImplementedError


# ==============================================================================
# BUILDER
# ==============================================================================


class IBuilder(ABC, Generic[T]):
    """
    Builder contract.
    """

    @abstractmethod
    def build(self) -> T:
        """
        Build object.
        """
        raise NotImplementedError


# ==============================================================================
# ENGINE
# ==============================================================================


class IEngine(ILifecycle, ABC):
    """
    Base engine contract.
    """

    @abstractmethod
    def run(self) -> None:
        """
        Execute engine.
        """
        raise NotImplementedError


# ==============================================================================
# PROCESSOR
# ==============================================================================


class IProcessor(ABC, Generic[T, ResultT]):
    """
    Processing contract.
    """

    @abstractmethod
    def process(self, value: T) -> ResultT:
        """
        Process input value.
        """
        raise NotImplementedError


# ==============================================================================
# PIPELINE
# ==============================================================================


class IPipeline(ABC, Generic[T]):
    """
    Pipeline contract.
    """

    @abstractmethod
    def add_stage(
        self,
        stage: IProcessor[Any, Any],
    ) -> None:
        """
        Register processing stage.
        """
        raise NotImplementedError

    @abstractmethod
    def execute(self, data: T) -> T:
        """
        Execute pipeline.
        """
        raise NotImplementedError


# ==============================================================================
# PLUGIN
# ==============================================================================


class IPlugin(ILifecycle, ABC):
    """
    Plugin contract.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def version(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def register(self) -> None:
        """
        Register plugin.
        """
        raise NotImplementedError

    @abstractmethod
    def unregister(self) -> None:
        """
        Unregister plugin.
        """
        raise NotImplementedError
    # ==============================================================================
# EVENT
# ==============================================================================


class IEventPublisher(ABC):
    """
    Event publisher contract.
    """

    @abstractmethod
    def publish(
        self,
        event: Any,
    ) -> None:
        """
        Publish an event.
        """
        raise NotImplementedError


class IEventSubscriber(ABC):
    """
    Event subscriber contract.
    """

    @abstractmethod
    def subscribe(
        self,
        event_type: type,
    ) -> None:
        """
        Subscribe to an event type.
        """
        raise NotImplementedError

    @abstractmethod
    def unsubscribe(
        self,
        event_type: type,
    ) -> None:
        """
        Unsubscribe from an event type.
        """
        raise NotImplementedError

    @abstractmethod
    def handle(
        self,
        event: Any,
    ) -> None:
        """
        Handle an incoming event.
        """
        raise NotImplementedError


# ==============================================================================
# LOGGER
# ==============================================================================


class ILogger(ABC):
    """
    Logging interface.
    """

    @abstractmethod
    def debug(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def info(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def warning(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def error(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def critical(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def exception(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        raise NotImplementedError


# ==============================================================================
# CONFIGURATION
# ==============================================================================


class IConfiguration(ABC):
    """
    Configuration provider.
    """

    @abstractmethod
    def get(
        self,
        key: str,
        default: Any = None,
    ) -> Any:
        raise NotImplementedError

    @abstractmethod
    def set(
        self,
        key: str,
        value: Any,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def has(
        self,
        key: str,
    ) -> bool:
        raise NotImplementedError

    @abstractmethod
    def remove(
        self,
        key: str,
    ) -> None:
        raise NotImplementedError


# ==============================================================================
# CACHE
# ==============================================================================


class ICache(ABC):
    """
    Cache contract.
    """

    @abstractmethod
    def get(
        self,
        key: str,
    ) -> Any:
        raise NotImplementedError

    @abstractmethod
    def put(
        self,
        key: str,
        value: Any,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete(
        self,
        key: str,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def clear(self) -> None:
        raise NotImplementedError


# ==============================================================================
# CONTEXT
# ==============================================================================


class IContext(ABC):

    @property
    @abstractmethod
    def values(self) -> Mapping[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get(
        self,
        key: str,
        default: Any = None,
    ) -> Any:
        raise NotImplementedError

    @abstractmethod
    def set(
        self,
        key: str,
        value: Any,
    ) -> None:
        raise NotImplementedError


# ==============================================================================
# CQRS
# ==============================================================================


class ICommand(ABC):
    """
    Command marker interface.
    """


class IQuery(ABC):
    """
    Query marker interface.
    """


# ==============================================================================
# UNIT OF WORK
# ==============================================================================


class IUnitOfWork(ABC):
    """
    Unit of Work contract.
    """

    @abstractmethod
    def begin(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def commit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def rollback(self) -> None:
        raise NotImplementedError


# ==============================================================================
# DISPOSABLE
# ==============================================================================


class IDisposable(ABC):
    """
    Disposable resource contract.
    """

    @abstractmethod
    def dispose(self) -> None:
        raise NotImplementedError


# ==============================================================================
# ITERABLE
# ==============================================================================


class IIterable(ABC, Generic[T]):

    @abstractmethod
    def __iter__(self) -> Iterator[T]:
        raise NotImplementedError


# ==============================================================================
# COLLECTION
# ==============================================================================


class ICollection(ABC, Generic[T]):

    @abstractmethod
    def __len__(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def __contains__(
        self,
        item: T,
    ) -> bool:
        raise NotImplementedError

    @abstractmethod
    def items(self) -> Iterable[T]:
        raise NotImplementedError


# ==============================================================================
# EXPORT
# ==============================================================================


__all__ = [
    "ILifecycle",
    "IResettable",
    "IValidatable",
    "ISerializable",
    "ICopyable",
    "IPersistable",
    "IRepository",
    "IAsyncRepository",
    "IService",
    "IFactory",
    "IBuilder",
    "IEngine",
    "IProcessor",
    "IPipeline",
    "IPlugin",
    "IEventPublisher",
    "IEventSubscriber",
    "ILogger",
    "IConfiguration",
    "ICache",
    "IContext",
    "ICommand",
    "IQuery",
    "IUnitOfWork",
    "IDisposable",
    "IIterable",
    "ICollection",
]