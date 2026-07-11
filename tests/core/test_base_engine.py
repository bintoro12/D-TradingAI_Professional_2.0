import importlib.util
import sys
from pathlib import Path

import pytest

BASE_PATH = (
    Path(__file__).parents[2]
    / "src"
    / "core"
    / "base.py"
)
BASE_SPEC = importlib.util.spec_from_file_location(
    "src.core.base",
    BASE_PATH,
)
BASE_MODULE = importlib.util.module_from_spec(BASE_SPEC)
sys.modules["src.core.base"] = BASE_MODULE
BASE_SPEC.loader.exec_module(BASE_MODULE)

from src.core.base import BaseComponent
from src.core.base_engine import (
    BaseEngine,
    EngineHealth,
    EngineMetrics,
    EngineState,
)


class ListLogger:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def info(
        self,
        message: str,
    ) -> None:
        self.messages.append(message)


class MetricsProvider:
    def __init__(self) -> None:
        self.engine_runs: list[dict] = []
        self.runtimes: list[tuple[str, float]] = []
        self.observations: list[tuple] = []
        self.increments: list[tuple] = []

    def record_engine_run(
        self,
        payload: dict,
    ) -> None:
        self.engine_runs.append(payload)

    def record_runtime(
        self,
        engine: str,
        runtime: float,
    ) -> None:
        self.runtimes.append((engine, runtime))

    def observe(
        self,
        name: str,
        value: float,
        tags: dict,
    ) -> None:
        self.observations.append((name, value, tags))

    def increment(
        self,
        name: str,
        value: int,
        tags: dict,
    ) -> None:
        self.increments.append((name, value, tags))


class DemoEngine(BaseEngine):
    def __init__(
        self,
        *,
        fail: bool = False,
        name: str | None = None,
    ) -> None:
        super().__init__(name=name)
        self.fail = fail
        self.events: list[str] = []

    def before_initialize(self) -> None:
        self.events.append("before_initialize")

    def after_initialize(self) -> None:
        self.events.append("after_initialize")

    def before_start(self) -> None:
        self.events.append("before_start")

    def after_start(self) -> None:
        self.events.append("after_start")

    def before_stop(self) -> None:
        self.events.append("before_stop")

    def after_stop(self) -> None:
        self.events.append("after_stop")

    def before_execute(
        self,
        *args,
        **kwargs,
    ) -> None:
        self.events.append("before_execute")

    def after_execute(
        self,
        result,
    ) -> None:
        self.events.append("after_execute")

    def on_error(
        self,
        exception: Exception,
    ) -> None:
        self.events.append("on_error")

    def before_shutdown(self) -> None:
        self.events.append("before_shutdown")

    def after_shutdown(self) -> None:
        self.events.append("after_shutdown")

    def execute(
        self,
        value: str = "ok",
    ) -> str:
        if self.fail:
            raise RuntimeError("boom")

        return value


def test_lifecycle_hooks_execute_once():
    engine = DemoEngine()

    engine.initialize()
    engine.start()
    engine.stop()
    engine.shutdown()

    assert engine.events == [
        "before_initialize",
        "after_initialize",
        "before_start",
        "after_start",
        "before_stop",
        "after_stop",
        "before_shutdown",
        "after_shutdown",
    ]


def test_run_records_extended_metrics():
    engine = DemoEngine()

    assert engine.run("done") == "done"

    assert engine.execution_count == 1
    assert engine.success_count == 1
    assert engine.failure_count == 0
    assert engine.metrics.last_runtime is not None
    assert engine.metrics.min_runtime == engine.metrics.last_runtime
    assert engine.metrics.max_runtime == engine.metrics.last_runtime
    assert engine.metrics.last_started is not None


def test_handle_exception_centralizes_failure_state():
    engine = DemoEngine(fail=True)

    with pytest.raises(RuntimeError, match="boom"):
        engine.run()

    assert engine.failed
    assert engine.state is EngineState.FAILED
    assert engine.failure_count == 1
    assert isinstance(engine.last_error, RuntimeError)
    assert "on_error" in engine.events


def test_state_transition_validation():
    engine = DemoEngine()

    assert not engine.can_transition_to(EngineState.RUNNING)

    with pytest.raises(ValueError, match="created -> running"):
        engine.change_state(EngineState.RUNNING)

    engine.change_state(EngineState.INITIALIZED)

    assert engine.state is EngineState.INITIALIZED


def test_serialization_round_trips_engine_state_and_metrics():
    engine = DemoEngine(name="serial")
    engine.run()

    from_dict = DemoEngine.from_dict(engine.to_dict())
    from_yaml = DemoEngine.from_yaml(engine.to_yaml())
    from_pickle = DemoEngine.from_pickle(engine.to_pickle())

    assert from_dict.model_dump() == from_dict.to_dict()
    assert from_dict.state is engine.state
    assert from_yaml.metrics.executions == 1
    assert from_pickle.metrics.success == 1
    assert isinstance(from_pickle.metrics, EngineMetrics)


def test_context_shortcuts_preserve_engine_metrics_property():
    engine = DemoEngine()
    context = engine.context

    context.clear()
    context.register("logger", "log")
    context.register("config", {"mode": "test"})
    context.register("metrics", "provider")

    try:
        assert engine.logger == "log"
        assert engine.config == {"mode": "test"}
        assert engine.metrics_provider == "provider"
        assert isinstance(engine.metrics, EngineMetrics)

    finally:
        context.clear()


def test_health_status_reports_engine_health():
    engine = DemoEngine()

    assert engine.health_status is EngineHealth.HEALTHY
    assert engine.health["status"] == "healthy"

    engine.disable()

    assert engine.health_status is EngineHealth.DEGRADED
    assert engine.healthy is False

    engine.enable()
    engine.dispose()

    assert engine.health_status is EngineHealth.DISPOSED


def test_snapshot_includes_health_identity_metrics_and_errors():
    engine = DemoEngine(name="snapshot", fail=True)

    with pytest.raises(RuntimeError):
        engine.run()

    snapshot = engine.snapshot()

    assert snapshot["id"] == engine.id
    assert snapshot["engine"] == "snapshot"
    assert snapshot["name"] == "snapshot"
    assert snapshot["health_status"] == "failed"
    assert snapshot["health"]["status"] == "failed"
    assert snapshot["metrics"]["executions"] == 1
    assert snapshot["last_error"]["type"] == "RuntimeError"


def test_lifecycle_logging_uses_registered_logger():
    engine = DemoEngine()
    logger = ListLogger()
    context = engine.context

    context.clear()
    context.register("logger", logger)

    try:
        engine.initialize()
        engine.start()
        engine.stop()
        engine.shutdown()

        assert any(
            "initialize:start" in message
            for message in logger.messages
        )
        assert any(
            "shutdown:complete" in message
            for message in logger.messages
        )

    finally:
        context.clear()


def test_metrics_provider_receives_execution_metrics():
    engine = DemoEngine(name="metrics")
    provider = MetricsProvider()
    context = engine.context

    context.clear()
    context.register("metrics", provider)

    try:
        engine.run()

        assert provider.engine_runs
        assert provider.engine_runs[-1]["engine"] == "metrics"
        assert provider.engine_runs[-1]["health_status"] == "healthy"
        assert provider.runtimes[-1][0] == "metrics"
        assert provider.observations[-1][0] == "engine.runtime"
        assert provider.increments[-1][0] == "engine.executions"

    finally:
        context.clear()
