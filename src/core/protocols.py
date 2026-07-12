"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    protocols.py

Description
-----------
Structural typing protocols used across the framework.

Protocols provide static duck typing without requiring inheritance.

Python
------
Python 3.12+
"""

from __future__ import annotations

from pathlib import Path

from typing import (
    Any,
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    Protocol,
    Sequence,
    Self,
    TypeVar,
    runtime_checkable,
)

# ==============================================================================
# GENERICS
# ==============================================================================

T = TypeVar("T")

K = TypeVar("K")

V = TypeVar("V")

ModelT = TypeVar("ModelT")

ResultT = TypeVar("ResultT")

CopyT_co = TypeVar("CopyT_co", covariant=True)

FactoryT_co = TypeVar("FactoryT_co", covariant=True)

BuilderT_co = TypeVar("BuilderT_co", covariant=True)

ProcessorInputT_contra = TypeVar("ProcessorInputT_contra", contravariant=True)

ProcessorResultT_co = TypeVar("ProcessorResultT_co", covariant=True)

IterationT_co = TypeVar("IterationT_co", covariant=True)

MappingValueT_co = TypeVar("MappingValueT_co", covariant=True)

# ==============================================================================
# SERIALIZATION
# ==============================================================================


@runtime_checkable
class Serializable(Protocol):
    """
    Object serialization protocol.
    """

    def to_dict(self) -> dict[str, Any]:
        ...

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
    ) -> Self:
        ...

    def to_json(self) -> str:
        ...

    @classmethod
    def from_json(
        cls,
        value: str,
    ) -> Self:
        ...


# ==============================================================================
# VALIDATION
# ==============================================================================


@runtime_checkable
class Validatable(Protocol):

    def validate(self) -> None:
        ...


# ==============================================================================
# COPY
# ==============================================================================


@runtime_checkable
class Copyable(Protocol[CopyT_co]):

    def copy(self) -> CopyT_co:
        ...


# ==============================================================================
# RESET
# ==============================================================================


@runtime_checkable
class Resettable(Protocol):

    def reset(self) -> None:
        ...


# ==============================================================================
# PERSISTENCE
# ==============================================================================


@runtime_checkable
class Persistable(Protocol):

    def save(
        self,
        path: str | Path,
    ) -> None:
        ...

    @classmethod
    def load(
        cls,
        path: str | Path,
    ) -> Self:
        ...
        # ==============================================================================
# REPOSITORY
# ==============================================================================


@runtime_checkable
class Repository(Protocol[ModelT]):
    """
    Repository protocol.
    """

    def add(self, entity: ModelT) -> None:
        ...

    def update(self, entity: ModelT) -> None:
        ...

    def delete(self, entity: ModelT) -> None:
        ...

    def get(self, identifier: Any) -> ModelT:
        ...

    def exists(self, identifier: Any) -> bool:
        ...

    def list(self) -> list[ModelT]:
        ...

    def count(self) -> int:
        ...

    def clear(self) -> None:
        ...


# ==============================================================================
# ASYNC REPOSITORY
# ==============================================================================


@runtime_checkable
class AsyncRepository(Protocol[ModelT]):
    """
    Asynchronous repository protocol.
    """

    async def add(self, entity: ModelT) -> None:
        ...

    async def update(self, entity: ModelT) -> None:
        ...

    async def delete(self, entity: ModelT) -> None:
        ...

    async def get(self, identifier: Any) -> ModelT:
        ...

    async def exists(self, identifier: Any) -> bool:
        ...

    async def list(self) -> list[ModelT]:
        ...

    async def count(self) -> int:
        ...

    async def clear(self) -> None:
        ...


# ==============================================================================
# SERVICE
# ==============================================================================


@runtime_checkable
class Service(Protocol):
    """
    Business service protocol.
    """

    def execute(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        ...


# ==============================================================================
# FACTORY
# ==============================================================================


@runtime_checkable
class Factory(Protocol[FactoryT_co]):
    """
    Object factory protocol.
    """

    def create(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> FactoryT_co:
        ...


# ==============================================================================
# BUILDER
# ==============================================================================


@runtime_checkable
class Builder(Protocol[BuilderT_co]):
    """
    Builder protocol.
    """

    def build(self) -> BuilderT_co:
        ...


# ==============================================================================
# ENGINE
# ==============================================================================


@runtime_checkable
class Engine(Protocol):
    """
    Engine protocol.
    """

    def initialize(self) -> None:
        ...

    def start(self) -> None:
        ...

    def run(self) -> None:
        ...

    def stop(self) -> None:
        ...

    def shutdown(self) -> None:
        ...


# ==============================================================================
# PROCESSOR
# ==============================================================================


@runtime_checkable
class Processor(Protocol[ProcessorInputT_contra, ProcessorResultT_co]):
    """
    Data processor protocol.
    """

    def process(
        self,
        value: ProcessorInputT_contra,
    ) -> ProcessorResultT_co:
        ...


# ==============================================================================
# PIPELINE
# ==============================================================================


@runtime_checkable
class Pipeline(Protocol[T]):
    """
    Processing pipeline protocol.
    """

    def add_stage(
        self,
        stage: Processor[Any, Any],
    ) -> None:
        ...

    def execute(
        self,
        data: T,
    ) -> T:
        ...


# ==============================================================================
# PLUGIN
# ==============================================================================


@runtime_checkable
class Plugin(Protocol):
    """
    Plugin protocol.
    """

    @property
    def name(self) -> str:
        ...

    @property
    def version(self) -> str:
        ...

    def register(self) -> None:
        ...

    def unregister(self) -> None:
        ...

    def initialize(self) -> None:
        ...

    def shutdown(self) -> None:
        ...
        # ==============================================================================
# EVENT
# ==============================================================================


@runtime_checkable
class EventPublisher(Protocol):
    """
    Event publisher protocol.
    """

    def publish(
        self,
        event: Any,
    ) -> None:
        ...


@runtime_checkable
class EventSubscriber(Protocol):
    """
    Event subscriber protocol.
    """

    def subscribe(
        self,
        event_type: type,
    ) -> None:
        ...

    def unsubscribe(
        self,
        event_type: type,
    ) -> None:
        ...

    def handle(
        self,
        event: Any,
    ) -> None:
        ...


# ==============================================================================
# LOGGER
# ==============================================================================


@runtime_checkable
class Logger(Protocol):
    """
    Logging protocol.
    """

    def debug(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        ...

    def info(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        ...

    def warning(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        ...

    def error(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        ...

    def critical(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        ...

    def exception(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        ...


# ==============================================================================
# CONFIGURATION
# ==============================================================================


@runtime_checkable
class Configuration(Protocol):

    def get(
        self,
        key: str,
        default: Any = None,
    ) -> Any:
        ...

    def set(
        self,
        key: str,
        value: Any,
    ) -> None:
        ...

    def has(
        self,
        key: str,
    ) -> bool:
        ...

    def remove(
        self,
        key: str,
    ) -> None:
        ...


# ==============================================================================
# CACHE
# ==============================================================================


@runtime_checkable
class Cache(Protocol):

    def get(
        self,
        key: str,
    ) -> Any:
        ...

    def put(
        self,
        key: str,
        value: Any,
    ) -> None:
        ...

    def delete(
        self,
        key: str,
    ) -> None:
        ...

    def clear(self) -> None:
        ...


# ==============================================================================
# CONTEXT
# ==============================================================================


@runtime_checkable
class Context(Protocol):

    @property
    def values(self) -> Mapping[str, Any]:
        ...

    def get(
        self,
        key: str,
        default: Any = None,
    ) -> Any:
        ...

    def set(
        self,
        key: str,
        value: Any,
    ) -> None:
        ...


# ==============================================================================
# UNIT OF WORK
# ==============================================================================


@runtime_checkable
class UnitOfWork(Protocol):

    def begin(self) -> None:
        ...

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...


# ==============================================================================
# DISPOSABLE
# ==============================================================================


@runtime_checkable
class Disposable(Protocol):

    def dispose(self) -> None:
        ...


# ==============================================================================
# ITERABLE
# ==============================================================================


@runtime_checkable
class SupportsIteration(Protocol[IterationT_co]):

    def __iter__(self) -> Iterator[IterationT_co]:
        ...


# ==============================================================================
# COLLECTION
# ==============================================================================


@runtime_checkable
class Collection(Protocol[T]):

    def __len__(self) -> int:
        ...

    def __contains__(
        self,
        item: T,
    ) -> bool:
        ...

    def __iter__(self) -> Iterator[T]:
        ...


# ==============================================================================
# MAPPING
# ==============================================================================


@runtime_checkable
class MappingProtocol(Protocol[K, MappingValueT_co]):

    def __getitem__(
        self,
        key: K,
    ) -> MappingValueT_co:
        ...

    def keys(self) -> Iterable[K]:
        ...

    def values(self) -> Iterable[MappingValueT_co]:
        ...

    def items(self) -> Iterable[tuple[K, MappingValueT_co]]:
        ...


@runtime_checkable
class MutableMappingProtocol(
    MappingProtocol[K, V],
    Protocol[K, V],
):

    def __setitem__(
        self,
        key: K,
        value: V,
    ) -> None:
        ...

    def __delitem__(
        self,
        key: K,
    ) -> None:
        ...


# ==============================================================================
# EXPORT
# ==============================================================================


__all__ = [
    # Generic
    "T",
    "K",
    "V",
    "ModelT",
    "ResultT",

    # Core
    "Serializable",
    "Validatable",
    "Copyable",
    "Resettable",
    "Persistable",

    # Repository
    "Repository",
    "AsyncRepository",

    # Service
    "Service",
    "Factory",
    "Builder",

    # Engine
    "Engine",
    "Processor",
    "Pipeline",

    # Plugin
    "Plugin",

    # Event
    "EventPublisher",
    "EventSubscriber",

    # Infrastructure
    "Logger",
    "Configuration",
    "Cache",
    "Context",

    # Patterns
    "UnitOfWork",
    "Disposable",

    # Collections
    "SupportsIteration",
    "Collection",
    "MappingProtocol",
    "MutableMappingProtocol",
]
