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
from dataclasses import dataclass
from dataclasses import field
from datetime import UTC
from datetime import datetime
from inspect import currentframe
from io import BytesIO
from typing import TYPE_CHECKING, Any, Self, cast
from uuid import UUID
from uuid import uuid4

from .context import app_context
from .validator import validate_not_none

if TYPE_CHECKING:
    from .context import ApplicationContext

# ==============================================================================
# METADATA
# ==============================================================================


def _utc_now() -> datetime:
    """
    Return the current timezone-aware UTC timestamp.
    """

    return datetime.now(UTC)


def _coerce_uuid(value: UUID | str | None) -> UUID:
    """
    Convert legacy string identifiers into UUID objects.
    """

    if value is None:
        return uuid4()

    if isinstance(value, UUID):
        return value

    return UUID(str(value))


def _coerce_datetime(value: datetime | str) -> datetime:
    """
    Convert legacy ISO timestamp strings into datetime objects.
    """

    if isinstance(value, datetime):
        return value

    return datetime.fromisoformat(value)


@dataclass(slots=True)
class ComponentMetadata:
    """
    Metadata attached to every framework component.
    """

    id: UUID = field(default_factory=uuid4)

    name: str = ""

    version: str = "1.0.0"

    created_at: datetime = field(default_factory=_utc_now)

    updated_at: datetime = field(default_factory=_utc_now)

    tags: set[str] = field(default_factory=set)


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

    # --------------------------------------------------------------------------

    @property
    def id(self) -> str:
        """
        Component identifier as a string for backward compatibility.
        """

        return str(self._metadata.id)

    @property
    def name(self) -> str:
        """
        Component display name.
        """

        return self._metadata.name

    @property
    def version(self) -> str:
        """
        Component version.
        """

        return self._metadata.version

    @property
    def created_at(self) -> datetime:
        """
        Metadata creation timestamp.
        """

        return self._metadata.created_at

    @property
    def updated_at(self) -> datetime:
        """
        Metadata modification timestamp.
        """

        return self._metadata.updated_at

    @property
    def tags(self) -> set[str]:
        """
        Mutable component tags.
        """

        return self._metadata.tags

    # --------------------------------------------------------------------------

    def touch(self) -> None:
        """
        Update modification timestamp.
        """

        self._metadata.updated_at = _utc_now()

    # --------------------------------------------------------------------------

    def add_tag(
        self,
        tag: str,
    ) -> None:
        """
        Add a component tag.
        """

        validate_not_none(tag, "tag")

        self._metadata.tags.add(tag)

    # --------------------------------------------------------------------------

    def remove_tag(
        self,
        tag: str,
    ) -> None:
        """
        Remove a component tag if present.
        """

        self._metadata.tags.discard(tag)

    # --------------------------------------------------------------------------

    def has_tag(
        self,
        tag: str,
    ) -> bool:
        """
        Return whether the component has a tag.
        """

        return tag in self._metadata.tags

    # ==============================================================================
    # LIFECYCLE
    # ==============================================================================

    def initialize(self) -> None:
        """
        Initialize component.
        """

        call_hooks = self._should_execute_lifecycle_hooks("initialize")

        if call_hooks:
            self._lifecycle_hooks_active = True
            self.before_initialize()

        try:
            self._initialized = True

            self.touch()

            if call_hooks:
                self.after_initialize()

        finally:
            if call_hooks:
                self._lifecycle_hooks_active = False

    # --------------------------------------------------------------------------

    def shutdown(self) -> None:
        """
        Shutdown component.
        """

        call_hooks = self._should_execute_lifecycle_hooks("shutdown")

        if call_hooks:
            self._lifecycle_hooks_active = True
            self.before_shutdown()

        try:
            self._initialized = False

            self.touch()

            if call_hooks:
                self.after_shutdown()

        finally:
            if call_hooks:
                self._lifecycle_hooks_active = False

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
    def context(self) -> ApplicationContext:
        """
        Global application context.
        """

        return app_context

    @property
    def logger(self) -> Any | None:
        """
        Optional logger registered in ApplicationContext.
        """

        return self.context.resolve_or_none("logger")

    @property
    def config(self) -> Any | None:
        """
        Optional configuration service registered in ApplicationContext.
        """

        return self.context.resolve_or_none("config")

    @property
    def metrics(self) -> Any | None:
        """
        Optional metrics service registered in ApplicationContext.
        """

        return self.context.resolve_or_none("metrics")

    # ==============================================================================
    # METADATA
    # ==============================================================================

    def copy_metadata(
        self,
        other: "BaseComponent",
    ) -> None:
        """
        Copy compatible metadata from another component.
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

    def clone(self) -> Self:
        """
        Create a shallow clone without invoking subclass constructors.
        """

        import copy

        return copy.copy(self)

    # ==============================================================================
    # DISPOSE
    # ==============================================================================

    def dispose(self) -> None:
        """
        Release resources.
        """

        if self.is_disposed:
            return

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
    def state(self) -> object:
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
        }

    # ==============================================================================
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

    def model_dump(self) -> dict[str, Any]:
        """
        Return a Pydantic-compatible serialized model dictionary.
        """

        return self.to_dict()

    # --------------------------------------------------------------------------

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> Self:
        """
        Create component from dictionary.
        """

        validate_not_none(data, "data")

        instance = cls(
            name=data.get("name"),
        )

        instance._metadata.id = _coerce_uuid(
            data.get("id", instance.id)
        )

        instance._metadata.version = data.get(
            "version",
            instance.version,
        )

        if created := data.get("created_at"):
            instance._metadata.created_at = _coerce_datetime(created)

        if updated := data.get("updated_at"):
            instance._metadata.updated_at = _coerce_datetime(updated)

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
    ) -> Self:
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
    # YAML
    # ==============================================================================

    def to_yaml(self) -> str:
        """
        Serialize component to YAML.
        """

        try:
            import importlib

            yaml = importlib.import_module("yaml")
            return cast(
                str,
                yaml.safe_dump(
                    self.to_dict(),
                    sort_keys=False,
                    allow_unicode=True,
                ),
            )

        except ModuleNotFoundError:
            return self._to_simple_yaml()

    # --------------------------------------------------------------------------

    @classmethod
    def from_yaml(
        cls,
        value: str,
    ) -> Self:
        """
        Deserialize component from YAML.
        """

        validate_not_none(
            value,
            "value",
        )

        try:
            import importlib

            yaml = importlib.import_module("yaml")
            data = cast(
                dict[str, Any],
                yaml.safe_load(value) or {},
            )

        except ModuleNotFoundError:
            data = cls._from_simple_yaml(value)

        return cls.from_dict(data)

    # --------------------------------------------------------------------------

    def _to_simple_yaml(self) -> str:
        """
        Serialize using a small YAML subset when PyYAML is unavailable.
        """

        import json

        lines: list[str] = []

        for key, value in self.to_dict().items():

            if isinstance(value, list):
                lines.append(f"{key}:")

                for item in value:
                    lines.append(f"  - {json.dumps(item)}")

            else:
                lines.append(f"{key}: {json.dumps(value)}")

        return "\n".join(lines) + "\n"

    # --------------------------------------------------------------------------

    @staticmethod
    def _from_simple_yaml(value: str) -> dict[str, Any]:
        """
        Parse the YAML subset emitted by _to_simple_yaml().
        """

        import json

        data: dict[str, Any] = {}
        current_list_key: str | None = None

        for raw_line in value.splitlines():
            line = raw_line.rstrip()

            if not line:
                continue

            if line.startswith("  - "):
                if current_list_key is None:
                    continue

                item = line[4:]
                data[current_list_key].append(json.loads(item))
                continue

            key, separator, raw = line.partition(":")

            if not separator:
                continue

            key = key.strip()
            raw = raw.strip()

            if raw == "":
                data[key] = []
                current_list_key = key
                continue

            data[key] = json.loads(raw)
            current_list_key = None

        return data

    # ==============================================================================
    # PICKLE
    # ==============================================================================

    def to_pickle(self) -> bytes:
        """
        Serialize component to pickle bytes.
        """

        import pickle

        buffer = BytesIO()

        pickle.dump(
            self.to_dict(),
            buffer,
        )

        return buffer.getvalue()

    # --------------------------------------------------------------------------

    @classmethod
    def from_pickle(
        cls,
        value: bytes,
    ) -> Self:
        """
        Deserialize component from pickle bytes.
        """

        import pickle

        validate_not_none(
            value,
            "value",
        )

        data = pickle.loads(value)

        return cls.from_dict(data)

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

        return self._metadata.id == other._metadata.id

    # --------------------------------------------------------------------------

    def __hash__(self) -> int:

        return hash(self._metadata.id)

    # ==============================================================================
    # COPY SUPPORT
    # ==============================================================================

    def __copy__(self) -> Self:

        import copy

        cls = self.__class__

        instance = cls.__new__(cls)

        instance.__dict__.update(self.__dict__)

        instance._metadata = copy.copy(self._metadata)
        instance._metadata.id = uuid4()
        instance._metadata.tags = set(self.tags)

        return instance

    # --------------------------------------------------------------------------

    def __deepcopy__(
        self,
        memo: dict[int, Any],
    ) -> Self:

        import copy

        cls = self.__class__

        instance = cls.__new__(cls)

        memo[id(self)] = instance

        instance.__dict__.update(
            copy.deepcopy(
                self.__dict__,
                memo,
            )
        )

        instance._metadata = copy.deepcopy(
            self._metadata,
            memo,
        )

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

    def _should_execute_lifecycle_hooks(
        self,
        method_name: str,
    ) -> bool:
        """
        Return whether base lifecycle methods should run hooks.
        """

        if getattr(
            self,
            "_lifecycle_hooks_active",
            False,
        ):
            return False

        frame = currentframe()
        caller = frame.f_back.f_back if frame and frame.f_back else None

        if (
            caller is not None
            and caller.f_code.co_name == method_name
            and getattr(type(self), method_name) is not getattr(
                BaseComponent,
                method_name,
            )
        ):
            return False

        return True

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
