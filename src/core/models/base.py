"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    base.py

Description
-----------
Base domain models.

All domain models inherit from these classes.

Python
------
Python 3.12+
"""

from __future__ import annotations

from abc import ABC
from dataclasses import asdict
from dataclasses import dataclass
from dataclasses import field
from datetime import UTC
from datetime import datetime
from typing import (
    Any,
    Generic,
    Iterator,
    Self,
    TypeVar,
)
from uuid import uuid4

T = TypeVar("T")
TEntity = TypeVar("TEntity", bound="Entity")

# ==============================================================================
# MODEL METADATA
# ==============================================================================


@dataclass(slots=True)
class ModelMetadata:
    """
    Common metadata for every domain model.
    """

    id: str = field(
        default_factory=lambda: str(uuid4())
    )

    created_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    version: int = 1


# ==============================================================================
# BASE MODEL
# ==============================================================================


class BaseModel(ABC):
    """
    Base class for all domain models.
    """

    def __init__(self) -> None:

        self._meta = ModelMetadata()

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    @property
    def id(self) -> str:
        return self._meta.id

    @property
    def created_at(self) -> datetime:
        return self._meta.created_at

    @property
    def updated_at(self) -> datetime:
        return self._meta.updated_at

    @property
    def version(self) -> int:
        return self._meta.version

    # ------------------------------------------------------------------

    def touch(self) -> None:
        """
        Update modification timestamp.
        """

        self._meta.updated_at = datetime.now(UTC)

    # ------------------------------------------------------------------

    def increment_version(self) -> None:
        """
        Increment optimistic-lock version.
        """

        self._meta.version += 1

        self.touch()

    # ------------------------------------------------------------------

    @property
    def metadata(self) -> ModelMetadata:
        """
        Return model metadata.
        """

        return self._meta

    # ------------------------------------------------------------------

    def metadata_dict(self) -> dict[str, Any]:
        """
        Serialize metadata only.
        """

        return asdict(self._meta)
    # ==============================================================================
# ENTITY
# ==============================================================================


class Entity(BaseModel):
    """
    Domain Entity.

    Entity identity is based on its unique ID.
    """

    def __eq__(
        self,
        other: object,
    ) -> bool:

        if not isinstance(other, Entity):
            return NotImplemented

        return self.id == other.id

    # --------------------------------------------------------------------------

    def __hash__(self) -> int:

        return hash(self.id)


# ==============================================================================
# VALUE OBJECT
# ==============================================================================


class ValueObject(BaseModel):
    """
    Immutable value object.

    Equality is based on value, not identity.
    """

    def to_dict(self) -> dict[str, Any]:
        """
        Default serialization for value objects.
        Subclasses may override this method.
        """
        if hasattr(self, "__dict__"):
            return dict(self.__dict__)
        return {}

    def __eq__(
        self,
        other: object,
    ) -> bool:

        if other.__class__ is not self.__class__:
            return False

        return bool(
            self.to_dict() == other.to_dict()
        )

    def __hash__(self) -> int:

        return hash(
            tuple(
                sorted(
                    self.to_dict().items()
                )
            )
        )


# ==============================================================================
# DOMAIN EVENT
# ==============================================================================


@dataclass(slots=True, frozen=True)
class DomainEvent:
    """
    Immutable domain event.
    """

    event_id: str = field(
        default_factory=lambda: str(uuid4())
    )

    event_name: str = ""

    occurred_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    aggregate_id: str = ""

    correlation_id: str | None = None

    payload: dict[str, Any] = field(
        default_factory=dict
    )


# ==============================================================================
# AGGREGATE ROOT
# ==============================================================================


class AggregateRoot(Entity):
    """
    Aggregate Root (DDD).

    Responsible for managing domain events.
    """

    def __init__(self) -> None:

        super().__init__()

        self._events: list[DomainEvent] = []

    # --------------------------------------------------------------------------

    @property
    def events(
        self,
    ) -> tuple[DomainEvent, ...]:

        return tuple(self._events)

    # --------------------------------------------------------------------------

    def add_event(
        self,
        event: DomainEvent,
    ) -> None:

        self._events.append(event)

    # --------------------------------------------------------------------------

    def pop_events(
        self,
    ) -> list[DomainEvent]:

        events = list(self._events)

        self._events.clear()

        return events

    # --------------------------------------------------------------------------

    def clear_events(
        self,
    ) -> None:

        self._events.clear()


# ==============================================================================
# MODEL MIXIN
# ==============================================================================


class SerializableMixin:
    """
    Base serialization mixin.
    """

    def to_dict(self) -> dict[str, Any]:
        """
        Convert model to dictionary.

        Override in subclasses if needed.
        """

        if hasattr(self, "__dict__"):
            return dict(self.__dict__)

        return {}
    # ==============================================================================
# COLLECTIONS
# ==============================================================================

from copy import deepcopy
import json
from typing import Generic, Iterator


from typing import TypeVar, Generic



class ModelCollection(Generic[T]):
    """
    Generic collection for domain models.
    """

    def __init__(
        self,
        items: list[T] | None = None,
    ) -> None:

        self._items = list(items or [])

    # ------------------------------------------------------------------

    def add(
        self,
        item: T,
    ) -> None:

        self._items.append(item)

    # ------------------------------------------------------------------

    def extend(
        self,
        items: list[T],
    ) -> None:

        self._items.extend(items)

    # ------------------------------------------------------------------

    def remove(
        self,
        item: T,
    ) -> None:

        self._items.remove(item)

    # ------------------------------------------------------------------

    def clear(self) -> None:

        self._items.clear()

    # ------------------------------------------------------------------

    def first(self) -> T | None:

        if not self._items:
            return None

        return self._items[0]

    # ------------------------------------------------------------------

    def last(self) -> T | None:

        if not self._items:
            return None

        return self._items[-1]

    # ------------------------------------------------------------------

    def to_list(self) -> list[T]:

        return list(self._items)

    # ------------------------------------------------------------------

    def __len__(self) -> int:

        return len(self._items)

    # ------------------------------------------------------------------

    def __iter__(self) -> Iterator[T]:

        return iter(self._items)

    # ------------------------------------------------------------------

    def __getitem__(
        self,
        index: int,
    ) -> T:

        return self._items[index]

    # ------------------------------------------------------------------

    def __contains__(
        self,
        item: T,
    ) -> bool:

        return item in self._items


# ==============================================================================
# ENTITY COLLECTION
# ==============================================================================


class EntityCollection[T: Entity](ModelCollection[T]):
    """
    Collection specialized for entities.
    """

    def find_by_id(
        self,
        entity_id: str,
    ) -> T | None:

        for item in self:

            if item.id == entity_id:

                return item

        return None


# ==============================================================================
# MODEL UTILITIES
# ==============================================================================


class ModelMixin(SerializableMixin):
    """
    Enterprise helper mixin.
    """

    def copy(self) -> Self:

        return deepcopy(self)

    # ------------------------------------------------------------------

    clone = copy

    # ------------------------------------------------------------------

    def validate(self) -> None:
        """
        Override in subclasses.
        """

        return None

    # ------------------------------------------------------------------

    def to_json(
        self,
        *,
        indent: int = 2,
    ) -> str:

        return json.dumps(
            self.to_dict(),
            indent=indent,
            ensure_ascii=False,
            default=str,
        )

    # ------------------------------------------------------------------

    @classmethod
    def from_json(
       cls: type[Self],
       value: str,
    ) -> Self:

        data = json.loads(value)

        return cls(**data)


# ==============================================================================
# REPRESENTATION MIXIN
# ==============================================================================


class RepresentationMixin(SerializableMixin):

    def __repr__(self) -> str:

        return (
            f"{self.__class__.__name__}"
            f"({self.to_dict()})"
        )

    # ------------------------------------------------------------------

    def __str__(self) -> str:

        return self.__repr__()


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    "ModelMetadata",
    "BaseModel",
    "Entity",
    "ValueObject",
    "AggregateRoot",
    "DomainEvent",
    "SerializableMixin",
    "ModelCollection",
    "EntityCollection",
    "ModelMixin",
    "RepresentationMixin",
]# ==============================================================================
# MODEL FACTORY
# ==============================================================================

class ModelFactory:
    """
    Generic factory for domain models.
    """

    @staticmethod
    def create[T](
        model_type: type[T],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """
        Create a model instance.
        """

        return model_type(
            *args,
            **kwargs,
        )


# ==============================================================================
# MODEL REGISTRY
# ==============================================================================

class ModelRegistry:
    """
    Registry of model classes.
    """

    def __init__(self) -> None:

        self._registry: dict[
            str,
            type[BaseModel],
        ] = {}

    # ------------------------------------------------------------------

    def register(
        self,
        model: type[BaseModel],
    ) -> None:

        self._registry[
            model.__name__
        ] = model

    # ------------------------------------------------------------------

    def unregister(
        self,
        name: str,
    ) -> None:

        self._registry.pop(
            name,
            None,
        )

    # ------------------------------------------------------------------

    def get(
        self,
        name: str,
    ) -> type[BaseModel]:

        return self._registry[name]

    # ------------------------------------------------------------------

    def contains(
        self,
        name: str,
    ) -> bool:

        return name in self._registry

    # ------------------------------------------------------------------

    def names(self) -> tuple[str, ...]:

        return tuple(
            sorted(
                self._registry.keys()
            )
        )


# ==============================================================================
# GLOBAL REGISTRY
# ==============================================================================

model_registry = ModelRegistry()


# ==============================================================================
# MODEL BUILDER
# ==============================================================================

class ModelBuilder[T]:
    """
    Fluent builder for models.
    """

    def __init__(
        self,
        model_type: type[T],
    ) -> None:

        self._model_type = model_type

        self._values: dict[
            str,
            Any,
        ] = {}

    # ------------------------------------------------------------------

    def set(
        self,
        field: str,
        value: Any,
    ) -> "ModelBuilder[T]":

        self._values[field] = value

        return self

    # ------------------------------------------------------------------

    def build(self) -> T:

        return self._model_type(
            **self._values
        )


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__.extend(
    [
        "ModelFactory",
        "ModelRegistry",
        "model_registry",
        "ModelBuilder",
    ]
)