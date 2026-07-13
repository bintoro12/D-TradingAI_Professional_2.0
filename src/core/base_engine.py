"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    base_engine.py

Description
-----------
Enterprise base engine.

Every engine inside TradingAI inherits from this class.

Python
------
Python 3.12+
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime
from enum import Enum
from time import perf_counter
from typing import Any, Self, cast

from .base import BaseComponent

# ==============================================================================
# ENGINE STATE
# ==============================================================================


class EngineState(Enum):
    """
    Engine lifecycle state.
    """

    CREATED = "created"

    INITIALIZED = "initialized"

    STARTING = "starting"

    RUNNING = "running"

    STOPPING = "stopping"

    STOPPED = "stopped"

    FAILED = "failed"

    DISPOSED = "disposed"


# ==============================================================================
# ENGINE HEALTH
# ==============================================================================


class EngineHealth(Enum):
    """
    Engine operational health status.
    """

    HEALTHY = "healthy"

    DEGRADED = "degraded"

    FAILED = "failed"

    DISPOSED = "disposed"


class _EngineHealthReport(dict[str, Any]):
    """Dictionary health report that remains callable for base compatibility."""

    def __call__(self) -> dict[str, Any]:
        """Return the health report mapping."""
        return self


# ==============================================================================
# ENGINE METRICS
# ==============================================================================


@dataclass(slots=True)
class EngineMetrics:
    """
    Runtime execution metrics for an engine.
    """

    executions: int = 0

    success: int = 0

    failed: int = 0

    total_runtime: float = 0.0

    last_runtime: float | None = None

    min_runtime: float | None = None

    max_runtime: float | None = None

    last_started: datetime | None = None

    last_finished: datetime | None = None

    def record_runtime(
        self,
        runtime: float,
    ) -> None:
        """
        Record a completed execution runtime.
        """

        self.last_runtime = runtime
        self.total_runtime += runtime

        if self.min_runtime is None or runtime < self.min_runtime:
            self.min_runtime = runtime

        if self.max_runtime is None or runtime > self.max_runtime:
            self.max_runtime = runtime


# ==============================================================================
# BASE ENGINE
# ==============================================================================


class BaseEngine(BaseComponent):
    """
    Enterprise engine base class.

    All framework engines inherit from this class.
    """

    _ALLOWED_TRANSITIONS: dict[EngineState, frozenset[EngineState]] = {
        EngineState.CREATED: frozenset(
            {
                EngineState.INITIALIZED,
                EngineState.DISPOSED,
            }
        ),
        EngineState.INITIALIZED: frozenset(
            {
                EngineState.STARTING,
                EngineState.STOPPED,
                EngineState.FAILED,
                EngineState.DISPOSED,
            }
        ),
        EngineState.STARTING: frozenset(
            {
                EngineState.RUNNING,
                EngineState.FAILED,
                EngineState.DISPOSED,
            }
        ),
        EngineState.RUNNING: frozenset(
            {
                EngineState.STOPPING,
                EngineState.FAILED,
                EngineState.DISPOSED,
            }
        ),
        EngineState.STOPPING: frozenset(
            {
                EngineState.STOPPED,
                EngineState.FAILED,
                EngineState.DISPOSED,
            }
        ),
        EngineState.STOPPED: frozenset(
            {
                EngineState.STARTING,
                EngineState.FAILED,
                EngineState.DISPOSED,
            }
        ),
        EngineState.FAILED: frozenset(
            {
                EngineState.STARTING,
                EngineState.RUNNING,
                EngineState.DISPOSED,
            }
        ),
        EngineState.DISPOSED: frozenset(),
    }

    def __init__(
        self,
        *,
        name: str | None = None,
    ) -> None:

        super().__init__(name=name)

        self._state = EngineState.CREATED

        self._metrics = EngineMetrics()

        self._last_error: Exception | None = None

    # ==============================================================================
    # PROPERTIES
    # ==============================================================================

    @property
    def state(self) -> EngineState:
        """
        Current engine state.
        """

        return self._state

    # --------------------------------------------------------------------------

    @property
    def metrics(self) -> EngineMetrics:
        """
        Runtime metrics.
        """

        return self._metrics

    # --------------------------------------------------------------------------

    @property
    def logger(self) -> Any | None:
        """
        Optional logger registered in ApplicationContext.
        """

        return self.context.resolve_or_none("logger")

    # --------------------------------------------------------------------------

    @property
    def config(self) -> Any | None:
        """
        Optional configuration service registered in ApplicationContext.
        """

        return self.context.resolve_or_none("config")

    # --------------------------------------------------------------------------

    @property
    def metrics_provider(self) -> Any | None:
        """
        Optional metrics provider registered in ApplicationContext.
        """

        return self.context.resolve_or_none("metrics")

    # --------------------------------------------------------------------------

    @property
    def last_error(self) -> Exception | None:
        """
        Last execution error.
        """

        return self._last_error

    # --------------------------------------------------------------------------

    @property
    def is_running(self) -> bool:
        """
        True if engine is running.
        """

        return self._state is EngineState.RUNNING

    # --------------------------------------------------------------------------

    @property
    def is_initialized(self) -> bool:
        """
        True if engine has been initialized.
        """

        return self._state is not EngineState.CREATED

    # ==============================================================================
    # LIFECYCLE
    # ==============================================================================

    def initialize(self) -> None:
        """
        Initialize engine.
        """

        if self._state is not EngineState.CREATED:
            return

        self._log_lifecycle("initialize:start")

        self.before_initialize()

        super().initialize()

        self._transition_to(EngineState.INITIALIZED)

        self.after_initialize()

        self._log_lifecycle("initialize:complete")

    # --------------------------------------------------------------------------

    def start(self) -> None:
        """
        Start engine.
        """

        if self._state is EngineState.CREATED:
            self.initialize()

        if self._state is EngineState.RUNNING:
            return

        self._log_lifecycle("start:start")

        self._transition_to(EngineState.STARTING)

        self._metrics.last_started = datetime.now(UTC)

        self.before_start()

        self._transition_to(EngineState.RUNNING)

        self.after_start()

        self._log_lifecycle("start:complete")

    # --------------------------------------------------------------------------

    def stop(self) -> None:
        """
        Stop engine.
        """

        if self._state is not EngineState.RUNNING:
            return

        self._log_lifecycle("stop:start")

        self._transition_to(EngineState.STOPPING)

        self.before_stop()

        self._metrics.last_finished = datetime.now(UTC)

        self._transition_to(EngineState.STOPPED)

        self.after_stop()

        self._log_lifecycle("stop:complete")

    # --------------------------------------------------------------------------

    def shutdown(self) -> None:
        """
        Shutdown engine.
        """

        if self._state is EngineState.DISPOSED:
            return

        self._log_lifecycle("shutdown:start")

        self.before_shutdown()

        if self.is_running:
            self.stop()

        super().shutdown()

        self.after_shutdown()

        self._log_lifecycle("shutdown:complete")

    # --------------------------------------------------------------------------

    def dispose(self) -> None:
        """
        Release engine resources.
        """

        if self.is_disposed:
            return

        self._log_lifecycle("dispose:start")

        self.shutdown()

        self._transition_to(EngineState.DISPOSED)

        self._disposed = True

        self._log_lifecycle("dispose:complete")

    # ==============================================================================
    # EXECUTION PIPELINE
    # ==============================================================================

    def run(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Execute engine through enterprise pipeline.
        """

        self.start()

        start_time = perf_counter()

        self.before_execute(
            *args,
            **kwargs,
        )

        self._metrics.executions += 1

        try:
            result = self.execute(
                *args,
                **kwargs,
            )

            self._metrics.success += 1
            self._last_error = None

            self.after_execute(result)

            return result

        except Exception as exc:
            self.handle_exception(exc)

            raise

        finally:
            runtime = perf_counter() - start_time

            self._metrics.record_runtime(runtime)
            self._record_metrics_provider(runtime)

    # --------------------------------------------------------------------------

    @abstractmethod
    def execute(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Main engine implementation.
        """

        raise NotImplementedError

    # --------------------------------------------------------------------------

    def handle_exception(
        self,
        exception: Exception,
    ) -> None:
        """
        Apply the centralized exception strategy.
        """

        self._metrics.failed += 1

        self._last_error = exception

        if self._state is not EngineState.FAILED:
            self._transition_to(EngineState.FAILED)

        self.on_error(exception)

    # ==============================================================================
    # EXECUTION HOOKS
    # ==============================================================================

    def before_execute(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """
        Called before execute().
        """

        pass

    # --------------------------------------------------------------------------

    def after_execute(
        self,
        result: Any,
    ) -> None:
        """
        Called after successful execution.
        """

        pass

    # --------------------------------------------------------------------------

    def on_error(
        self,
        exception: Exception,
    ) -> None:
        """
        Called when execution fails.
        """

        pass

    # --------------------------------------------------------------------------

    def before_start(self) -> None:
        """
        Called before engine start.
        """

        pass

    # --------------------------------------------------------------------------

    def after_start(self) -> None:
        """
        Called after engine start.
        """

        pass

    # --------------------------------------------------------------------------

    def before_stop(self) -> None:
        """
        Called before engine stop.
        """

        pass

    # --------------------------------------------------------------------------

    def after_stop(self) -> None:
        """
        Called after engine stop.
        """

        pass

    # ==============================================================================
    # METRICS
    # ==============================================================================

    @property
    def execution_count(self) -> int:
        """
        Number of execution attempts.
        """

        return self._metrics.executions

    # --------------------------------------------------------------------------

    @property
    def success_count(self) -> int:
        """
        Number of successful executions.
        """

        return self._metrics.success

    # --------------------------------------------------------------------------

    @property
    def failure_count(self) -> int:
        """
        Number of failed executions.
        """

        return self._metrics.failed

    # --------------------------------------------------------------------------

    @property
    def success_rate(self) -> float:
        """
        Success rate as a percentage.
        """

        if self.execution_count == 0:
            return 0.0

        return (
            self.success_count
            / self.execution_count
        ) * 100.0

    # --------------------------------------------------------------------------

    @property
    def average_runtime(self) -> float:
        """
        Average execution runtime in seconds.
        """

        if self.execution_count == 0:
            return 0.0

        return (
            self._metrics.total_runtime
            / self.execution_count
        )

    # ==============================================================================
    # STATUS
    # ==============================================================================

    @property
    def healthy(self) -> bool:
        """
        True when the engine is not failed or disposed.
        """

        return self.health_status is EngineHealth.HEALTHY

    # --------------------------------------------------------------------------

    @property
    def failed(self) -> bool:
        """
        True when the engine is failed.
        """

        return self._state is EngineState.FAILED

    # --------------------------------------------------------------------------

    @property
    def health_status(self) -> EngineHealth:
        """
        Rich engine health status.
        """

        if self.is_disposed or self._state is EngineState.DISPOSED:
            return EngineHealth.DISPOSED

        if self._state is EngineState.FAILED:
            return EngineHealth.FAILED

        if not self.is_enabled:
            return EngineHealth.DEGRADED

        return EngineHealth.HEALTHY

    # ==============================================================================
    # RETRY
    # ==============================================================================

    def retry(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Retry last operation.
        """

        if self._state is EngineState.FAILED:
            self._transition_to(EngineState.RUNNING)

        return self.run(
            *args,
            **kwargs,
        )

    # ==============================================================================
    # HEALTH
    # ==============================================================================

    @property
    def health(self) -> _EngineHealthReport:
        """
        Engine health information.
        """

        return _EngineHealthReport(
            {
                "healthy": self.healthy,
                "status": self.health_status.value,
                "state": self._state.value,
                "initialized": self.is_initialized,
                "running": self.is_running,
                "enabled": self.is_enabled,
                "disposed": self.is_disposed,
            }
        )

    # ==============================================================================
    # SNAPSHOT
    # ==============================================================================

    def snapshot(self) -> dict[str, Any]:
        """
        Runtime snapshot.
        """

        return {
            "id": self.id,
            "engine": self.name,
            "name": self.name,
            "version": self.version,
            "state": self._state.value,
            "health_status": self.health_status.value,
            "enabled": self.is_enabled,
            "initialized": self.is_initialized,
            "running": self.is_running,
            "disposed": self.is_disposed,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metrics": self._metrics_to_dict(),
            "health": self.health,
            "last_error": (
                {
                    "type": self._last_error.__class__.__name__,
                    "message": str(self._last_error),
                }
                if self._last_error
                else None
            ),
        }

    # ==============================================================================
    # RESET
    # ==============================================================================

    def reset_metrics(self) -> None:
        """
        Reset execution metrics.
        """

        self._metrics = EngineMetrics()

        self._last_error = None

    # ==============================================================================
    # STATE MANAGEMENT
    # ==============================================================================

    def change_state(
        self,
        state: EngineState | str,
    ) -> None:
        """
        Change engine state after validating the transition.
        """

        self._transition_to(
            self._coerce_state(state)
        )

    # --------------------------------------------------------------------------

    def can_transition_to(
        self,
        state: EngineState | str,
    ) -> bool:
        """
        Return whether the engine can transition to the target state.
        """

        target = self._coerce_state(state)

        return target in self._ALLOWED_TRANSITIONS[self._state]

    # --------------------------------------------------------------------------

    def _transition_to(
        self,
        state: EngineState,
    ) -> None:
        """
        Validate and apply an engine state transition.
        """

        if state is self._state:
            return

        if not self.can_transition_to(state):
            raise ValueError(
                f"Invalid engine state transition: "
                f"{self._state.value} -> {state.value}"
            )

        self._state = state

        self.touch()
        self._log_lifecycle(f"state:{state.value}")

    # --------------------------------------------------------------------------

    @staticmethod
    def _coerce_state(
        state: EngineState | str,
    ) -> EngineState:
        """
        Convert a string state value into EngineState.
        """

        if isinstance(state, EngineState):
            return state

        return EngineState(state)

    # ==============================================================================
    # SERIALIZATION
    # ==============================================================================

    def to_dict(self) -> dict[str, Any]:
        """
        Serialize engine.
        """

        data = super().to_dict()

        data.update(
            {
                "engine_state": self._state.value,
                "metrics": self._metrics_to_dict(),
            }
        )

        return data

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
        Create engine from dictionary.
        """

        instance = super().from_dict(data)

        instance._state = cls._coerce_state(
            data.get(
                "engine_state",
                EngineState.CREATED.value,
            )
        )

        instance._metrics = cls._metrics_from_dict(
            data.get("metrics", {})
        )

        instance._last_error = None

        return instance

    # --------------------------------------------------------------------------

    def to_yaml(self) -> str:
        """
        Serialize engine to YAML.
        """

        return super().to_yaml()

    # --------------------------------------------------------------------------

    @classmethod
    def from_yaml(
        cls,
        value: str,
    ) -> Self:
        """
        Deserialize engine from YAML.
        """

        import json

        data: object = cls._read_serialized_mapping(value, "yaml")

        if not isinstance(data, dict):
            data = cast(dict[str, Any], json.loads(value))

        return cls.from_dict(cast(dict[str, Any], data))

    # --------------------------------------------------------------------------

    def to_pickle(self) -> bytes:
        """
        Serialize engine to pickle bytes.
        """

        return super().to_pickle()

    # --------------------------------------------------------------------------

    @classmethod
    def from_pickle(
        cls,
        value: bytes,
    ) -> Self:
        """
        Deserialize engine from pickle bytes.
        """

        import pickle

        data = pickle.loads(value)

        return cls.from_dict(data)

    # --------------------------------------------------------------------------

    @staticmethod
    def _read_serialized_mapping(
        value: str,
        format_name: str,
    ) -> object:
        """
        Read a mapping serialized by BaseComponent helpers.
        """

        if format_name == "yaml":
            try:
                import importlib

                yaml = importlib.import_module("yaml")
                return yaml.safe_load(value) or {}

            except ModuleNotFoundError:
                return BaseComponent._from_simple_yaml(value)

        raise ValueError(f"Unsupported format: {format_name}")

    # --------------------------------------------------------------------------

    def _metrics_to_dict(self) -> dict[str, Any]:
        """
        Serialize engine metrics.
        """

        return {
            "executions": self.execution_count,
            "success": self.success_count,
            "failed": self.failure_count,
            "success_rate": self.success_rate,
            "average_runtime": self.average_runtime,
            "total_runtime": self._metrics.total_runtime,
            "last_runtime": self._metrics.last_runtime,
            "min_runtime": self._metrics.min_runtime,
            "max_runtime": self._metrics.max_runtime,
            "last_started": (
                self._metrics.last_started.isoformat()
                if self._metrics.last_started
                else None
            ),
            "last_finished": (
                self._metrics.last_finished.isoformat()
                if self._metrics.last_finished
                else None
            ),
        }

    # --------------------------------------------------------------------------

    def _log_lifecycle(
        self,
        event: str,
    ) -> None:
        """
        Emit a lifecycle log message if a logger is available.
        """

        logger = self.logger

        if logger is None:
            return

        message = (
            f"Engine {self.name} lifecycle event: "
            f"{event} ({self._state.value})"
        )

        log_method = getattr(
            logger,
            "info",
            None,
        ) or getattr(
            logger,
            "debug",
            None,
        )

        if not callable(log_method):
            return

        try:
            log_method(message)

        except Exception:
            return

    # --------------------------------------------------------------------------

    def _record_metrics_provider(
        self,
        runtime: float,
    ) -> None:
        """
        Publish execution metrics to an optional provider.
        """

        provider = self.metrics_provider

        if provider is None:
            return

        payload = {
            "engine": self.name,
            "state": self._state.value,
            "health_status": self.health_status.value,
            "runtime": runtime,
            "success": self._last_error is None,
            "executions": self.execution_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
        }

        self._call_metrics_provider(
            provider,
            "record_engine_run",
            payload,
        )
        self._call_metrics_provider(
            provider,
            "record_runtime",
            self.name,
            runtime,
        )
        self._call_metrics_provider(
            provider,
            "observe",
            "engine.runtime",
            runtime,
            payload,
        )
        self._call_metrics_provider(
            provider,
            "increment",
            "engine.executions",
            1,
            payload,
        )

    # --------------------------------------------------------------------------

    @staticmethod
    def _call_metrics_provider(
        provider: Any,
        method_name: str,
        *args: Any,
    ) -> None:
        """
        Call a metrics provider method when it exists.
        """

        method = getattr(
            provider,
            method_name,
            None,
        )

        if not callable(method):
            return

        try:
            method(*args)

        except TypeError:
            try:
                method(*args[:1])

            except Exception:
                return

        except Exception:
            return

    # --------------------------------------------------------------------------

    @staticmethod
    def _metrics_from_dict(
        data: dict[str, Any],
    ) -> EngineMetrics:
        """
        Deserialize engine metrics.
        """

        metrics = EngineMetrics()

        metrics.executions = data.get("executions", 0)
        metrics.success = data.get("success", 0)
        metrics.failed = data.get("failed", 0)
        metrics.total_runtime = data.get("total_runtime", 0.0)
        metrics.last_runtime = data.get("last_runtime")
        metrics.min_runtime = data.get("min_runtime")
        metrics.max_runtime = data.get("max_runtime")

        if last_started := data.get("last_started"):
            metrics.last_started = datetime.fromisoformat(last_started)

        if last_finished := data.get("last_finished"):
            metrics.last_finished = datetime.fromisoformat(last_finished)

        return metrics

    # ==============================================================================
    # REPRESENTATION
    # ==============================================================================

    def __repr__(self) -> str:

        return (
            f"{self.__class__.__name__}("
            f"name='{self.name}', "
            f"state='{self._state.value}', "
            f"executions={self.execution_count})"
        )


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    "EngineState",
    "EngineHealth",
    "EngineMetrics",
    "BaseEngine",
]

