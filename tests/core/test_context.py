import pytest

from src.core.context import ApplicationContext
from src.core.context import ContextEntry
from src.core.context import ServiceDescriptor
from src.core.context import ServiceLifetime
from src.core.exceptions import ConfigurationError


class DemoService:
    def __init__(self) -> None:
        self.disposed = False

    def dispose(self) -> None:
        self.disposed = True


class OtherService:
    pass


class ListLogger:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def debug(
        self,
        message: str,
    ) -> None:
        self.messages.append(message)

    def warning(
        self,
        message: str,
    ) -> None:
        self.messages.append(message)


@pytest.fixture()
def context():
    ctx = ApplicationContext()
    ctx.clear()

    yield ctx

    ctx.clear()


def test_context_entry_alias_preserves_backward_imports():
    assert ContextEntry is ServiceDescriptor

    entry = ContextEntry("legacy", "value")

    assert entry.key == "legacy"
    assert entry.value == "value"
    assert entry.singleton is True


def test_string_registration_and_resolution_remain_supported(context):
    service = DemoService()

    context.register("demo", service)

    assert "demo" in context
    assert context.resolve("demo") is service
    assert context["demo"] is service
    assert context.resolve_or_none("missing") is None
    assert context.resolve_or_default("missing", "fallback") == "fallback"


def test_duplicate_registration_requires_overwrite(context):
    context.register("demo", DemoService())

    with pytest.raises(ConfigurationError, match="already registered"):
        context.register("demo", DemoService())

    replacement = DemoService()
    context.register("demo", replacement, overwrite=True)

    assert context.resolve("demo") is replacement


def test_type_safe_registration_and_resolution(context):
    service = DemoService()

    context.register_service(DemoService, service)

    assert context.resolve_type(DemoService) is service
    assert context.get_by_type(DemoService) is service


def test_type_safe_registration_rejects_wrong_type(context):
    with pytest.raises(ConfigurationError, match="DemoService"):
        context.register_service(DemoService, OtherService())


def test_lazy_singleton_service_is_created_once(context):
    calls = 0

    def factory() -> DemoService:
        nonlocal calls
        calls += 1
        return DemoService()

    context.register_lazy(
        "demo",
        factory,
        service_type=DemoService,
    )

    first = context.resolve("demo")
    second = context.resolve("demo")

    assert first is second
    assert calls == 1
    assert context.resolve_type(DemoService) is first


def test_transient_service_is_created_on_each_resolution(context):
    context.register_transient("demo", DemoService)

    first = context.resolve("demo")
    second = context.resolve("demo")

    assert isinstance(first, DemoService)
    assert isinstance(second, DemoService)
    assert first is not second


def test_factory_registry_is_separate_from_services(context):
    context.register_factory("demo_factory", DemoService)

    assert "demo_factory" in context.factory_keys
    assert context.create("demo_factory").__class__ is DemoService
    assert context.resolve_or_none("demo_factory") is None


def test_runtime_statistics_snapshot_and_health(context):
    context.register("demo", DemoService())
    context.resolve("demo")

    snapshot = context.snapshot()
    health = context.health()

    assert context.resolved_count == 1
    assert context.last_resolved is not None
    assert snapshot["service_count"] == 1
    assert snapshot["services"]["demo"]["resolved_count"] == 1
    assert health["healthy"] is True


def test_dispose_releases_registered_resources(context):
    service = DemoService()
    context.register("demo", service)

    context.dispose()

    assert service.disposed is True
    assert context.is_disposed is True
    assert context.size == 0
    assert context.health()["healthy"] is False


def test_logger_integration_is_optional(context):
    logger = ListLogger()
    context.register("logger", logger)
    context.register("demo", DemoService())
    context.resolve("demo")

    assert any(
        "Resolved service: demo" in message
        for message in logger.messages
    )
