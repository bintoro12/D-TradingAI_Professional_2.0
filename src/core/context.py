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

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from dataclasses import field
from datetime import UTC
from datetime import datetime
from enum import Enum
from threading import RLock
from types import TracebackType
from typing import Any, ContextManager, Literal, Self, TypeVar, cast

from .exceptions import ConfigurationError

# ==============================================================================
# GENERICS
# ==============================================================================

T = TypeVar("T")


# ==============================================================================
# SERVICE LIFETIME
# ==============================================================================


class ServiceLifetime(Enum):
    """
    Service creation and reuse policy.
    """

    SINGLETON = "singleton"

    TRANSIENT = "transient"


# ==============================================================================
# SERVICE DESCRIPTOR
# ==============================================================================


@dataclass(slots=True, init=False)
class ServiceDescriptor:
    """
    Registered service metadata and runtime statistics.
    """

    key: str

    service_type: type[Any] | None = None

    value: Any | None = None

    factory: Callable[..., Any] | None = None

    lifetime: ServiceLifetime = ServiceLifetime.SINGLETON

    created_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    resolved_count: int = 0

    last_resolved: datetime | None = None

    def __init__(
        self,
        key: str,
        value: Any | None = None,
        *,
        service_type: type[Any] | None = None,
        factory: Callable[..., Any] | None = None,
        lifetime: ServiceLifetime = ServiceLifetime.SINGLETON,
        singleton: bool | None = None,
        created_at: datetime | None = None,
        resolved_count: int = 0,
        last_resolved: datetime | None = None,
    ) -> None:

        if singleton is not None:
            lifetime = (
                ServiceLifetime.SINGLETON
                if singleton
                else ServiceLifetime.TRANSIENT
            )

        self.key = key
        self.service_type = service_type
        self.value = value
        self.factory = factory
        self.lifetime = lifetime
        self.created_at = created_at or datetime.now(UTC)
        self.resolved_count = resolved_count
        self.last_resolved = last_resolved

    # --------------------------------------------------------------------------

    @property
    def singleton(self) -> bool:
        """
        Backward-compatible singleton flag.
        """

        return self.lifetime is ServiceLifetime.SINGLETON

    # --------------------------------------------------------------------------

    @property
    def has_instance(self) -> bool:
        """
        Return whether a concrete instance is already cached.
        """

        return self.value is not None

    # --------------------------------------------------------------------------

    def resolve(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Resolve the descriptor value according to its lifetime.
        """

        if self.factory is None:
            value = self.value

        elif self.lifetime is ServiceLifetime.SINGLETON:
            if self.value is None:
                self.value = self.factory(
                    *args,
                    **kwargs,
                )

            value = self.value

        else:
            value = self.factory(
                *args,
                **kwargs,
            )

        self.resolved_count += 1
        self.last_resolved = datetime.now(UTC)

        return value

    # --------------------------------------------------------------------------

    def snapshot(self) -> dict[str, Any]:
        """
        Serialize descriptor runtime state.
        """

        return {
            "key": self.key,
            "service_type": (
                self.service_type.__name__
                if self.service_type
                else None
            ),
            "lifetime": self.lifetime.value,
            "created_at": self.created_at.isoformat(),
            "resolved_count": self.resolved_count,
            "last_resolved": (
                self.last_resolved.isoformat()
                if self.last_resolved
                else None
            ),
            "has_instance": self.has_instance,
            "has_factory": self.factory is not None,
        }


# Backward-compatible name for older imports.
ContextEntry = ServiceDescriptor


# ==============================================================================
# APPLICATION CONTEXT
# ==============================================================================


class ApplicationContext(ContextManager["ApplicationContext"]):
    """
    Enterprise dependency container.

    Thread-safe.

    Singleton.
    """

    _instance: Self | None = None

    _lock = RLock()

    def __new__(cls) -> Self:

        with cls._lock:

            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialize_runtime()

            return cls._instance

    # --------------------------------------------------------------------------

    def _initialize_runtime(self) -> None:
        """
        Initialize singleton runtime storage.
        """

        self._services: dict[str, ServiceDescriptor] = {}
        self._factories: dict[str, Callable[..., Any]] = {}
        self._created_at = datetime.now(UTC)
        self._resolved_count = 0
        self._last_resolved: datetime | None = None
        self._disposed = False

    # --------------------------------------------------------------------------

    def register(
        self,
        key: str,
        value: Any,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register a singleton service by string key.
        """

        self._register_descriptor(
            ServiceDescriptor(
                key=key,
                service_type=type(value),
                value=value,
                lifetime=ServiceLifetime.SINGLETON,
            ),
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------

    def register_service(
        self,
        service_type: type[T],
        value: T,
        *,
        key: str | None = None,
        overwrite: bool = False,
    ) -> None:
        """
        Register a type-safe singleton service.
        """

        if not isinstance(value, service_type):
            raise ConfigurationError(
                f"{key or service_type.__name__} must be "
                f"{service_type.__name__}."
            )

        self._register_descriptor(
            ServiceDescriptor(
                key=key or service_type.__name__,
                service_type=service_type,
                value=value,
                lifetime=ServiceLifetime.SINGLETON,
            ),
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------

    def register_lazy(
        self,
        key: str,
        factory: Callable[..., T],
        *,
        service_type: type[T] | None = None,
        lifetime: ServiceLifetime = ServiceLifetime.SINGLETON,
        overwrite: bool = False,
    ) -> None:
        """
        Register a lazily created service.
        """

        self._ensure_callable(
            key,
            factory,
        )

        self._register_descriptor(
            ServiceDescriptor(
                key=key,
                service_type=service_type,
                factory=factory,
                lifetime=lifetime,
            ),
            overwrite=overwrite,
        )

        self._factories[key] = factory

    # --------------------------------------------------------------------------

    def resolve(
        self,
        key: str,
    ) -> Any:
        """
        Resolve service by string key.
        """

        with self._lock:
            try:
                descriptor = self._services[key]

            except KeyError as exc:
                raise ConfigurationError(
                    f"{key} not registered."
                ) from exc

            value = descriptor.resolve()
            self._record_resolution()
            self._log_debug(f"Resolved service: {key}")

            return value

    # --------------------------------------------------------------------------

    def resolve_type(
        self,
        service_type: type[T],
    ) -> T:
        """
        Resolve service by registered type.
        """

        with self._lock:
            for descriptor in self._services.values():
                if descriptor.service_type is service_type:
                    return cast(T, self.resolve(descriptor.key))

            for descriptor in self._services.values():
                value = descriptor.resolve()

                if isinstance(value, service_type):
                    self._record_resolution()
                    self._log_debug(
                        f"Resolved service by type: "
                        f"{service_type.__name__}"
                    )
                    return value

        raise ConfigurationError(
            f"No service registered for "
            f"{service_type.__name__}."
        )

    # --------------------------------------------------------------------------

    def contains(
        self,
        key: str,
    ) -> bool:
        """
        Return whether a key is registered.
        """

        return key in self._services

    # --------------------------------------------------------------------------

    def unregister(
        self,
        key: str,
    ) -> None:
        """
        Remove a registered service.
        """

        with self._lock:
            descriptor = self._services.pop(key, None)
            self._factories.pop(key, None)

            if descriptor is not None:
                self._dispose_value(descriptor.value)
                self._log_debug(f"Unregistered service: {key}")

    # --------------------------------------------------------------------------

    def clear(self) -> None:
        """
        Remove all registered services.
        """

        with self._lock:
            self._services.clear()
            self._factories.clear()
            self._resolved_count = 0
            self._last_resolved = None
            self._disposed = False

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

            self.unregister(key)
            self.register(
                key,
                value,
                overwrite=True,
            )

    # --------------------------------------------------------------------------

    def resolve_or_none(
        self,
        key: str,
    ) -> Any | None:
        """
        Resolve service or None.
        """

        if key not in self._services:
            return None

        return self.resolve(key)

    # --------------------------------------------------------------------------

    def resolve_or_default(
        self,
        key: str,
        default: Any,
    ) -> Any:
        """
        Resolve service or default.
        """

        if key not in self._services:
            return default

        return self.resolve(key)

    # --------------------------------------------------------------------------

    def get_by_type(
        self,
        service_type: type[T],
    ) -> T:
        """
        Resolve first registered object matching type.
        """

        return self.resolve_type(service_type)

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
        factory: Callable[..., Any],
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register a named factory without creating the service.
        """

        self._ensure_callable(
            key,
            factory,
        )

        with self._lock:
            if (
                key in self._factories
                and not overwrite
            ):
                raise ConfigurationError(
                    f"{key} already registered."
                )

            self._factories[key] = factory
            self._log_debug(f"Registered factory: {key}")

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

        with self._lock:
            factory = self._factories.get(key)

            if factory is None:
                descriptor = self._services.get(key)

                if descriptor and descriptor.factory:
                    factory = descriptor.factory

            if factory is None:
                raise ConfigurationError(
                    f"{key} is not a factory."
                )

            self._log_debug(f"Created service from factory: {key}")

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
    def factory_keys(self) -> tuple[str, ...]:
        """
        Registered factory names.
        """

        return tuple(
            sorted(self._factories.keys())
        )

    # --------------------------------------------------------------------------

    @property
    def size(self) -> int:
        """
        Total registered services.
        """

        return len(self._services)

    # --------------------------------------------------------------------------

    @property
    def created_at(self) -> datetime:
        """
        Context creation timestamp.
        """

        return self._created_at

    # --------------------------------------------------------------------------

    @property
    def resolved_count(self) -> int:
        """
        Total successful resolutions.
        """

        return self._resolved_count

    # --------------------------------------------------------------------------

    @property
    def last_resolved(self) -> datetime | None:
        """
        Last successful resolution timestamp.
        """

        return self._last_resolved

    # --------------------------------------------------------------------------

    @property
    def is_disposed(self) -> bool:
        """
        Return whether dispose() has been called.
        """

        return self._disposed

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

    def register_transient(
        self,
        key: str,
        factory: Callable[..., Any],
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register transient factory-backed service.
        """

        self.register_lazy(
            key=key,
            factory=factory,
            lifetime=ServiceLifetime.TRANSIENT,
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------

    def register_type(
        self,
        service_type: type[T],
        instance: T,
        *,
        overwrite: bool = False,
    ) -> None:
        """
        Register using type name.
        """

        self.register_service(
            service_type,
            instance,
            overwrite=overwrite,
        )

    # --------------------------------------------------------------------------

    def snapshot(self) -> dict[str, Any]:
        """
        Return context runtime snapshot.
        """

        return {
            "created_at": self.created_at.isoformat(),
            "resolved_count": self.resolved_count,
            "last_resolved": (
                self.last_resolved.isoformat()
                if self.last_resolved
                else None
            ),
            "service_count": self.size,
            "factory_count": len(self._factories),
            "disposed": self.is_disposed,
            "services": {
                key: descriptor.snapshot()
                for key, descriptor in sorted(
                    self._services.items()
                )
            },
            "factories": self.factory_keys,
        }

    # --------------------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        """
        Return context health information.
        """

        return {
            "healthy": not self.is_disposed,
            "service_count": self.size,
            "factory_count": len(self._factories),
            "resolved_count": self.resolved_count,
            "disposed": self.is_disposed,
        }

    # --------------------------------------------------------------------------

    def dispose(self) -> None:
        """
        Safely release registered resources and clear the context.
        """

        with self._lock:
            for descriptor in tuple(self._services.values()):
                self._dispose_value(descriptor.value)

            self._services.clear()
            self._factories.clear()
            self._disposed = True
            self._log_debug("Disposed application context.")

    # --------------------------------------------------------------------------

    def _register_descriptor(
        self,
        descriptor: ServiceDescriptor,
        *,
        overwrite: bool,
    ) -> None:
        """
        Store a service descriptor.
        """

        with self._lock:
            if (
                descriptor.key in self._services
                and not overwrite
            ):
                raise ConfigurationError(
                    f"{descriptor.key} already registered."
                )

            if overwrite and descriptor.key in self._services:
                old = self._services[descriptor.key]
                self._dispose_value(old.value)

            self._services[descriptor.key] = descriptor
            self._disposed = False
            self._log_debug(
                f"Registered service: {descriptor.key}"
            )

    # --------------------------------------------------------------------------

    def _record_resolution(self) -> None:
        """
        Record context-level resolution statistics.
        """

        self._resolved_count += 1
        self._last_resolved = datetime.now(UTC)

    # --------------------------------------------------------------------------

    @staticmethod
    def _ensure_callable(
        key: str,
        factory: Callable[..., Any],
    ) -> None:
        """
        Validate factory callability.
        """

        if not callable(factory):
            raise ConfigurationError(
                f"{key} factory must be callable."
            )

    # --------------------------------------------------------------------------

    def _logger(self) -> Any | None:
        """
        Return registered logger without updating resolution stats.
        """

        descriptor = self._services.get("logger")

        if descriptor is None:
            return None

        return descriptor.value

    # --------------------------------------------------------------------------

    def _log_debug(
        self,
        message: str,
    ) -> None:
        """
        Emit debug log if a logger is registered.
        """

        logger = self._logger()

        if logger is None or not hasattr(logger, "debug"):
            return

        try:
            logger.debug(message)

        except Exception:
            return

    # --------------------------------------------------------------------------

    def _log_warning(
        self,
        message: str,
    ) -> None:
        """
        Emit warning log if a logger is registered.
        """

        logger = self._logger()

        if logger is None or not hasattr(logger, "warning"):
            return

        try:
            logger.warning(message)

        except Exception:
            return

    # --------------------------------------------------------------------------

    def _dispose_value(
        self,
        value: Any,
    ) -> None:
        """
        Dispose a value using the first supported release method.
        """

        if value is None:
            return

        for method_name in (
            "dispose",
            "shutdown",
            "close",
        ):
            method = getattr(
                value,
                method_name,
                None,
            )

            if not callable(method):
                continue

            try:
                method()

            except Exception as exc:
                self._log_warning(
                    f"Failed to dispose service "
                    f"{value!r}: {exc}"
                )

            return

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

    def __iter__(self) -> Iterator[tuple[str, ServiceDescriptor]]:

        return iter(self._services.items())

    # --------------------------------------------------------------------------

    def __repr__(self) -> str:

        return (
            f"{self.__class__.__name__}"
            f"(services={self.size}, "
            f"factories={len(self._factories)})"
        )

    # --------------------------------------------------------------------------
    # CONTEXT MANAGER
    # --------------------------------------------------------------------------

    def __enter__(self) -> Self:

        return self

    # --------------------------------------------------------------------------

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]:

        return False


# ==============================================================================
# GLOBAL APPLICATION CONTEXT
# ==============================================================================

app_context = ApplicationContext()


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    "ServiceLifetime",
    "ServiceDescriptor",
    "ContextEntry",
    "ApplicationContext",
    "app_context",
]
