"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    base.py

Description
-----------
Base classes for all framework components.

Python
------
Python 3.12+
"""

from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4
from typing import Any

from .context import app_context
from .validator import validate_not_none

# ==============================================================================
# METADATA
# ==============================================================================


@dataclass(slots=True)
class ComponentMetadata:
    """
    Metadata attached to every framework component.
    """

    id: str = field(default_factory=lambda: str(uuid4()))

    name: str = ""

    version: str = "1.0.0"

    created_at: datetime = field(
        default_factory=datetime.utcnow
    )

    updated_at: datetime = field(
        default_factory=datetime.utcnow
    )

    tags: set[str] = field(
        default_factory=set
    )


# ==============================================================================
# BASE COMPONENT
# ==============================================================================


class BaseComponent(ABC):
    """
    Root class of every framework component.
    """

    def __init__(
        self,
        *,
        name: str | None = None,
    ) -> None:

        self._metadata = ComponentMetadata(
            name=name or self.__class__.__name__
        )

    # ------------------------------------------------------------------

    @property
    def id(self) -> str:
        return self._metadata.id

    @property
    def name(self) -> str:
        return self._metadata.name

    @property
    def version(self) -> str:
        return self._metadata.version

    @property
    def created_at(self) -> datetime:
        return self._metadata.created_at

    @property
    def updated_at(self) -> datetime:
        return self._metadata.updated_at

    @property
    def tags(self) -> set[str]:
        return self._metadata.tags

    # ------------------------------------------------------------------

    def touch(self) -> None:
        """
        Update modification timestamp.
        """
        self._metadata.updated_at = datetime.utcnow()

    # ------------------------------------------------------------------

    def add_tag(
        self,
        tag: str,
    ) -> None:

        validate_not_none(tag, "tag")

        self._metadata.tags.add(tag)

    # ------------------------------------------------------------------

    def remove_tag(
        self,
        tag: str,
    ) -> None:

        self._metadata.tags.discard(tag)

    # ------------------------------------------------------------------

    def has_tag(
        self,
        tag: str,
    ) -> bool:

        return tag in self._metadata.tags
    # ==============================================================================
# LIFECYCLE
# ==============================================================================

    def initialize(self) -> None:
        """
        Initialize component.
        """

        self._initialized = True

        self.touch()

    # --------------------------------------------------------------------------

    def shutdown(self) -> None:
        """
        Shutdown component.
        """

        self._initialized = False

        self.touch()

    # --------------------------------------------------------------------------

    @property
    def is_initialized(self) -> bool:
        """
        Return initialization status.
        """

        return getattr(
            self,
            "_initialized",
            False,
        )


# ==============================================================================
# ENABLE / DISABLE
# ==============================================================================

    def enable(self) -> None:
        """
        Enable component.
        """

        self._enabled = True

        self.touch()

    # --------------------------------------------------------------------------

    def disable(self) -> None:
        """
        Disable component.
        """

        self._enabled = False

        self.touch()

    # --------------------------------------------------------------------------

    @property
    def is_enabled(self) -> bool:
        """
        Return enabled state.
        """

        return getattr(
            self,
            "_enabled",
            True,
        )


# ==============================================================================
# CONTEXT
# ==============================================================================

    @property
    def context(self):
        """
        Global application context.
        """

        return app_context


# ==============================================================================
# METADATA
# ==============================================================================

    def copy_metadata(
        self,
        other: "BaseComponent",
    ) -> None:
        """
        Copy metadata from another component.
        """

        validate_not_none(
            other,
            "other",
        )

        self._metadata.name = other.name

        self._metadata.version = other.version

        self._metadata.tags = set(
            other.tags
        )

        self.touch()


# ==============================================================================
# CLONE
# ==============================================================================

    def clone(self):
        """
        Create shallow clone.
        """

        cls = self.__class__

        clone = cls()

        clone.copy_metadata(self)

        return clone


# ==============================================================================
# DISPOSE
# ==============================================================================

    def dispose(self) -> None:
        """
        Release resources.
        """

        self.shutdown()

        self._disposed = True

    # --------------------------------------------------------------------------

    @property
    def is_disposed(self) -> bool:
        """
        Return disposal status.
        """

        return getattr(
            self,
            "_disposed",
            False,
        )


# ==============================================================================
# STATE
# ==============================================================================

    @property
    def state(self) -> dict[str, Any]:
        """
        Component runtime state.
        """

        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "enabled": self.is_enabled,
            "initialized": self.is_initialized,
            "disposed": self.is_disposed,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "tags": sorted(self.tags),
        }# ==============================================================================
# SERIALIZATION
# ==============================================================================

    def to_dict(self) -> dict[str, Any]:
        """
        Serialize component metadata.
        """

        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "enabled": self.is_enabled,
            "initialized": self.is_initialized,
            "disposed": self.is_disposed,
            "tags": sorted(self.tags),
        }

    # --------------------------------------------------------------------------

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "BaseComponent":
        """
        Create component from dictionary.
        """

        validate_not_none(data, "data")

        instance = cls(
            name=data.get("name"),
        )

        instance._metadata.id = data.get(
            "id",
            instance.id,
        )

        instance._metadata.version = data.get(
            "version",
            instance.version,
        )

        if created := data.get("created_at"):
            instance._metadata.created_at = (
                datetime.fromisoformat(created)
            )

        if updated := data.get("updated_at"):
            instance._metadata.updated_at = (
                datetime.fromisoformat(updated)
            )

        instance._metadata.tags.update(
            data.get("tags", ())
        )

        instance._enabled = data.get(
            "enabled",
            True,
        )

        instance._initialized = data.get(
            "initialized",
            False,
        )

        instance._disposed = data.get(
            "disposed",
            False,
        )

        return instance

# ==============================================================================
# JSON
# ==============================================================================

    def to_json(
        self,
        *,
        indent: int = 2,
    ) -> str:
        """
        Serialize component to JSON.
        """

        import json

        return json.dumps(
            self.to_dict(),
            indent=indent,
            ensure_ascii=False,
        )

    # --------------------------------------------------------------------------

    @classmethod
    def from_json(
        cls,
        value: str,
    ) -> "BaseComponent":
        """
        Deserialize component from JSON.
        """

        import json

        validate_not_none(
            value,
            "value",
        )

        return cls.from_dict(
            json.loads(value)
        )

# ==============================================================================
# REPRESENTATION
# ==============================================================================

    def __repr__(self) -> str:

        return (
            f"{self.__class__.__name__}("
            f"id='{self.id}', "
            f"name='{self.name}', "
            f"version='{self.version}')"
        )

    # --------------------------------------------------------------------------

    def __str__(self) -> str:

        return self.name

# ==============================================================================
# COMPARISON
# ==============================================================================

    def __eq__(
        self,
        other: object,
    ) -> bool:

        if not isinstance(
            other,
            BaseComponent,
        ):
            return NotImplemented

        return self.id == other.id

    # --------------------------------------------------------------------------

    def __hash__(self) -> int:

        return hash(self.id)

# ==============================================================================
# COPY SUPPORT
# ==============================================================================

    def __copy__(self):

        return self.clone()

    # --------------------------------------------------------------------------

    def __deepcopy__(
        self,
        memo: dict[int, Any],
    ):

        import copy

        cls = self.__class__

        instance = cls()

        memo[id(self)] = instance

        instance._metadata = copy.deepcopy(
            self._metadata,
            memo,
        )

        instance._enabled = self.is_enabled
        instance._initialized = self.is_initialized
        instance._disposed = self.is_disposed

        return instance
    # ==============================================================================
# LIFECYCLE HOOKS
# ==============================================================================

    def before_initialize(self) -> None:
        """
        Hook executed before initialize().
        """
        pass

    # --------------------------------------------------------------------------

    def after_initialize(self) -> None:
        """
        Hook executed after initialize().
        """
        pass

    # --------------------------------------------------------------------------

    def before_shutdown(self) -> None:
        """
        Hook executed before shutdown().
        """
        pass

    # --------------------------------------------------------------------------

    def after_shutdown(self) -> None:
        """
        Hook executed after shutdown().
        """
        pass


# ==============================================================================
# HEALTH
# ==============================================================================

    @property
    def is_alive(self) -> bool:
        """
        Returns whether component is operational.
        """

        return (
            self.is_initialized
            and self.is_enabled
            and not self.is_disposed
        )

    # --------------------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        """
        Health report.
        """

        return {
            "healthy": self.is_alive,
            "enabled": self.is_enabled,
            "initialized": self.is_initialized,
            "disposed": self.is_disposed,
            "component": self.name,
            "version": self.version,
        }


# ==============================================================================
# DEPENDENCY RESOLUTION
# ==============================================================================

    def resolve(
        self,
        key: str,
    ) -> Any:
        """
        Resolve dependency from ApplicationContext.
        """

        return self.context.resolve(key)

    # --------------------------------------------------------------------------

    def resolve_or_none(
        self,
        key: str,
    ) -> Any | None:
        """
        Resolve dependency or None.
        """

        return self.context.resolve_or_none(key)

    # --------------------------------------------------------------------------

    def register_service(
        self,
        key: str,
        service: Any,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register service into ApplicationContext.
        """

        self.context.register(
            key,
            service,
            overwrite=overwrite,
        )


# ==============================================================================
# OBSERVABILITY
# ==============================================================================

    def snapshot(self) -> dict[str, Any]:
        """
        Runtime snapshot.
        """

        return {
            "metadata": self.to_dict(),
            "health": self.health(),
        }


# ==============================================================================
# DEBUG
# ==============================================================================

    def debug_info(self) -> dict[str, Any]:
        """
        Diagnostic information.
        """

        return {
            "class": self.__class__.__name__,
            "module": self.__class__.__module__,
            "id": self.id,
            "state": self.state,
            "health": self.health(),
        }