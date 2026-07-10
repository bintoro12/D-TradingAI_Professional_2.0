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
from dataclasses import field
from datetime import datetime
from enum import Enum
from typing import Any

from .base import BaseComponent

# ==============================================================================
# ENGINE STATE
# ==============================================================================


class EngineState(Enum):

    CREATED = "created"

    INITIALIZED = "initialized"

    STARTING = "starting"

    RUNNING = "running"

    STOPPING = "stopping"

    STOPPED = "stopped"

    FAILED = "failed"

    DISPOSED = "disposed"


# ==============================================================================
# ENGINE METRICS
# ==============================================================================


@dataclass(slots=True)
class EngineMetrics:

    executions: int = 0

    success: int = 0

    failed: int = 0

    total_runtime: float = 0.0

    last_started: datetime | None = None

    last_finished: datetime | None = None


# ==============================================================================
# BASE ENGINE
# ==============================================================================


class BaseEngine(BaseComponent):
    """
    Enterprise engine base class.

    All framework engines inherit from this class.
    """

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

        self.before_initialize()

        super().initialize()

        self._state = EngineState.INITIALIZED

        self.after_initialize()

    # --------------------------------------------------------------------------

    def start(self) -> None:
        """
        Start engine.
        """

        if self._state is EngineState.CREATED:
            self.initialize()

        if self._state is EngineState.RUNNING:
            return

        self._state = EngineState.STARTING

        self._metrics.last_started = datetime.utcnow()

        self.before_start()

        self._state = EngineState.RUNNING

        self.after_start()

    # --------------------------------------------------------------------------

    def stop(self) -> None:
        """
        Stop engine.
        """

        if self._state is not EngineState.RUNNING:
            return

        self._state = EngineState.STOPPING

        self.before_stop()

        self._metrics.last_finished = datetime.utcnow()

        self._state = EngineState.STOPPED

        self.after_stop()

    # --------------------------------------------------------------------------

    def shutdown(self) -> None:
        """
        Shutdown engine.
        """

        if self.is_running:
            self.stop()

        super().shutdown()


# ==============================================================================
# EXECUTION
# ==============================================================================

    def run(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Execute engine.
        """

        self.start()

        return self.execute(
            *args,
            **kwargs,
        )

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
    from time import perf_counter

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

            self.after_execute(result)

            return result

        except Exception as exc:

            self._metrics.failed += 1

            self._last_error = exc

            self._state = EngineState.FAILED

            self.on_error(exc)

            raise

        finally:

            runtime = perf_counter() - start_time

            self._metrics.total_runtime += runtime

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

    # -------------------------------------------------------------------------

    def after_execute(
        self,
        result: Any,
    ) -> None:
        """
        Called after successful execution.
        """

        pass

    # -------------------------------------------------------------------------

    def on_error(
        self,
        exception: Exception,
    ) -> None:
        """
        Called when execution fails.
        """

        pass

# ==============================================================================
# METRICS
# ==============================================================================

    @property
    def execution_count(self) -> int:

        return self._metrics.executions

    # -------------------------------------------------------------------------

    @property
    def success_count(self) -> int:

        return self._metrics.success

    # -------------------------------------------------------------------------

    @property
    def failure_count(self) -> int:

        return self._metrics.failed

    # -------------------------------------------------------------------------

    @property
    def success_rate(self) -> float:

        if self.execution_count == 0:
            return 0.0

        return (
            self.success_count
            / self.execution_count
        ) * 100.0

    # -------------------------------------------------------------------------

    @property
    def average_runtime(self) -> float:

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

        return self._state is not EngineState.FAILED

    # -------------------------------------------------------------------------

    @property
    def failed(self) -> bool:

        return self._state is EngineState.FAILED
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

        self._state = EngineState.RUNNING

        return self.run(
            *args,
            **kwargs,
        )


# ==============================================================================
# HEALTH
# ==============================================================================

    @property
    def health(self) -> dict[str, Any]:
        """
        Engine health information.
        """

        return {
            "healthy": self.healthy,
            "state": self._state.value,
            "initialized": self.is_initialized,
            "running": self.is_running,
            "enabled": self.is_enabled,
            "disposed": self.is_disposed,
        }


# ==============================================================================
# SNAPSHOT
# ==============================================================================

    def snapshot(self) -> dict[str, Any]:
        """
        Runtime snapshot.
        """

        return {
            "engine": self.name,
            "state": self._state.value,
            "metrics": {
                "executions": self.execution_count,
                "success": self.success_count,
                "failed": self.failure_count,
                "success_rate": self.success_rate,
                "average_runtime": self.average_runtime,
                "total_runtime": self._metrics.total_runtime,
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
            },
            "health": self.health,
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
        state: EngineState,
    ) -> None:
        """
        Change engine state.
        """

        self._state = state

        self.touch()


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
                "metrics": {
                    "executions": self.execution_count,
                    "success": self.success_count,
                    "failed": self.failure_count,
                    "success_rate": self.success_rate,
                    "average_runtime": self.average_runtime,
                },
            }
        )

        return data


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
    "EngineMetrics",
    "BaseEngine",
]