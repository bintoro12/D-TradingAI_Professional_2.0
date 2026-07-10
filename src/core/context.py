"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    context.py

Description
-----------
Application Context for dependency registration,
runtime state management, and shared services.

Python
------
Python 3.12+
"""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Any, TypeVar

from .exceptions import ConfigurationError

# ==============================================================================
# GENERICS
# ==============================================================================

T = TypeVar("T")

# ==============================================================================
# CONTEXT ENTRY
# ==============================================================================


@dataclass(slots=True)
class ContextEntry:
    """
    Single context registration.
    """

    key: str

    value: Any

    singleton: bool = True


# ==============================================================================
# APPLICATION CONTEXT
# ==============================================================================


class ApplicationContext:
    """
    Enterprise dependency container.

    Thread-safe.

    Singleton.
    """

    _instance: "ApplicationContext | None" = None

    _lock = RLock()

    def __new__(cls):

        with cls._lock:

            if cls._instance is None:

                cls._instance = super().__new__(cls)

                cls._instance._services = {}

            return cls._instance

    # --------------------------------------------------------------------------

    def register(
        self,
        key: str,
        value: Any,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register service.
        """

        with self._lock:

            if (
                key in self._services
                and not overwrite
            ):
                raise ConfigurationError(
                    f"{key} already registered."
                )

            self._services[key] = ContextEntry(
                key=key,
                value=value,
            )

    # --------------------------------------------------------------------------

    def resolve(
        self,
        key: str,
    ) -> Any:
        """
        Resolve service.
        """

        try:

            return self._services[key].value

        except KeyError as exc:

            raise ConfigurationError(
                f"{key} not registered."
            ) from exc

    # --------------------------------------------------------------------------

    def contains(
        self,
        key: str,
    ) -> bool:

        return key in self._services
        # --------------------------------------------------------------------------
    # REMOVE
    # --------------------------------------------------------------------------

    def unregister(
        self,
        key: str,
    ) -> None:
        """
        Remove a registered service.
        """

        with self._lock:

            self._services.pop(key, None)

    # --------------------------------------------------------------------------
    # CLEAR
    # --------------------------------------------------------------------------

    def clear(self) -> None:
        """
        Remove all registered services.
        """

        with self._lock:

            self._services.clear()

    # --------------------------------------------------------------------------
    # REPLACE
    # --------------------------------------------------------------------------

    def replace(
        self,
        key: str,
        value: Any,
    ) -> None:
        """
        Replace existing service.
        """

        with self._lock:

            if key not in self._services:

                raise ConfigurationError(
                    f"{key} is not registered."
                )

            self._services[key] = ContextEntry(
                key=key,
                value=value,
            )

    # --------------------------------------------------------------------------
    # OPTIONAL RESOLVE
    # --------------------------------------------------------------------------

    def resolve_or_none(
        self,
        key: str,
    ) -> Any | None:
        """
        Resolve service or None.
        """

        entry = self._services.get(key)

        if entry is None:
            return None

        return entry.value

    # --------------------------------------------------------------------------

    def resolve_or_default(
        self,
        key: str,
        default: Any,
    ) -> Any:
        """
        Resolve service or default.
        """

        entry = self._services.get(key)

        if entry is None:
            return default

        return entry.value

    # --------------------------------------------------------------------------
    # TYPE LOOKUP
    # --------------------------------------------------------------------------

    def get_by_type(
        self,
        service_type: type[T],
    ) -> T:
        """
        Resolve first registered object matching type.
        """

        for entry in self._services.values():

            if isinstance(
                entry.value,
                service_type,
            ):
                return entry.value

        raise ConfigurationError(
            f"No service registered for "
            f"{service_type.__name__}."
        )

    # --------------------------------------------------------------------------
    # REGISTRATION HELPERS
    # --------------------------------------------------------------------------

    def register_instance(
        self,
        instance: Any,
        *,
        key: str | None = None,
        overwrite: bool = False,
    ) -> None:
        """
        Register object instance.
        """

        self.register(
            key or instance.__class__.__name__,
            instance,
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------

    def register_factory(
        self,
        key: str,
        factory: Any,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register factory callable.
        """

        self.register(
            key,
            factory,
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------

    def create(
        self,
        key: str,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Create object using registered factory.
        """

        factory = self.resolve(key)

        if not callable(factory):

            raise ConfigurationError(
                f"{key} is not a factory."
            )

        return factory(
            *args,
            **kwargs,
        )

    # --------------------------------------------------------------------------

    @property
    def keys(self) -> tuple[str, ...]:
        """
        Registered service names.
        """

        return tuple(
            sorted(self._services.keys())
        )

    # --------------------------------------------------------------------------

    @property
    def size(self) -> int:
        """
        Total registered services.
        """

        return len(self._services)
        # --------------------------------------------------------------------------
    # SINGLETON REGISTRATION
    # --------------------------------------------------------------------------

    def register_singleton(
        self,
        key: str,
        instance: Any,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register singleton instance.
        """

        self.register(
            key=key,
            value=instance,
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------
    # TRANSIENT REGISTRATION
    # --------------------------------------------------------------------------

    def register_transient(
        self,
        key: str,
        factory: Any,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register transient factory.
        """

        if not callable(factory):

            raise ConfigurationError(
                f"{key} factory must be callable."
            )

        self.register_factory(
            key=key,
            factory=factory,
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------
    # TYPE REGISTRATION
    # --------------------------------------------------------------------------

    def register_type(
        self,
        service_type: type,
        instance: Any,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register using type name.
        """

        self.register(
            service_type.__name__,
            instance,
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------
    # MAGIC METHODS
    # --------------------------------------------------------------------------

    def __contains__(
        self,
        key: str,
    ) -> bool:

        return self.contains(key)

    # --------------------------------------------------------------------------

    def __getitem__(
        self,
        key: str,
    ) -> Any:

        return self.resolve(key)

    # --------------------------------------------------------------------------

    def __setitem__(
        self,
        key: str,
        value: Any,
    ) -> None:

        self.register(
            key,
            value,
            overwrite=True,
        )

    # --------------------------------------------------------------------------

    def __delitem__(
        self,
        key: str,
    ) -> None:

        self.unregister(key)

    # --------------------------------------------------------------------------

    def __len__(self) -> int:

        return self.size

    # --------------------------------------------------------------------------

    def __iter__(self):

        return iter(self._services.items())

    # --------------------------------------------------------------------------

    def __repr__(self) -> str:

        return (
            f"{self.__class__.__name__}"
            f"(services={self.size})"
        )

    # --------------------------------------------------------------------------
    # CONTEXT MANAGER
    # --------------------------------------------------------------------------

    def __enter__(self):

        return self

    # --------------------------------------------------------------------------

    def __exit__(
        self,
        exc_type,
        exc,
        tb,
    ) -> bool:

        return False


# ==============================================================================
# GLOBAL APPLICATION CONTEXT
# ==============================================================================

app_context = ApplicationContext()


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    "ContextEntry",
    "ApplicationContext",
    "app_context",
]