"""Tests for the indicator template-method base class."""

from __future__ import annotations

from collections.abc import Iterator
from typing import cast

import pytest

from src.indicators.base import Indicator as BaseIndicator
from src.indicators.cache import IndicatorCache
from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import (
    IndicatorCalculationError,
    IndicatorValidationError,
)
from src.indicators.metadata import IndicatorCategory, IndicatorMetadata
from src.indicators.result import IndicatorResult


class DummyIndicator(BaseIndicator[int, IndicatorResult]):
    """Concrete indicator used to exercise the base lifecycle."""

    def __init__(
        self,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[IndicatorResult] | None = None,
    ) -> None:
        """Initialize the indicator and its event log."""
        super().__init__(
            metadata=IndicatorMetadata(
                name="dummy",
                display_name="Dummy Indicator",
                category=IndicatorCategory.CUSTOM,
            ),
            config=config,
            cache=cache,
        )
        self.events: list[str] = []
        self.calculation_count = 0

    def validate_input(self, data: int) -> int:
        """Reject negative values for validation-pipeline coverage."""
        if data < 0:
            raise ValueError("data must be non-negative")
        return data

    def _calculate(self, data: int) -> IndicatorResult:
        """Return a deterministic result or raise a controlled error."""
        self.calculation_count += 1
        if data == 99:
            raise RuntimeError("calculation failed")
        return IndicatorResult(values=data, bars_processed=1)

    def on_initialize(self) -> None:
        """Record initialization."""
        self.events.append("initialize")

    def on_reset(self) -> None:
        """Record reset."""
        self.events.append("reset")

    def on_close(self) -> None:
        """Record closure."""
        self.events.append("close")

    def on_before_calculate(self, data: int) -> None:
        """Record pre-calculation input."""
        self.events.append(f"before:{data}")

    def on_after_calculate(self, data: int, result: IndicatorResult) -> None:
        """Record post-calculation output."""
        self.events.append(f"after:{data}:{result.values}")

    def on_cache_hit(self, data: int, result: IndicatorResult) -> None:
        """Record cached result retrieval."""
        self.events.append(f"cache:{data}:{result.values}")

    def on_update(self, data: int, result: IndicatorResult) -> None:
        """Record retained streaming updates."""
        self.events.append(f"update:{data}:{result.values}")

    def on_error(self, error: Exception) -> None:
        """Record calculation failures."""
        self.events.append(f"error:{error}")


@pytest.fixture()
def indicator() -> DummyIndicator:
    """Return a fresh indicator for each test."""
    return DummyIndicator()


def test_metadata_config_and_cache_are_exposed(indicator: DummyIndicator) -> None:
    """Construction retains metadata, configuration, and cache dependencies."""
    assert indicator.metadata.name == "dummy"
    assert indicator.config == IndicatorConfig()
    assert isinstance(indicator.cache, IndicatorCache)
    assert indicator.is_initialized is False
    assert indicator.last_result is None
    assert indicator.stream_size == 0
    assert indicator.stream_inputs == ()


def test_initialize_is_idempotent(indicator: DummyIndicator) -> None:
    """Initialization runs its hook once."""
    indicator.initialize()
    indicator.initialize()

    assert indicator.is_initialized is True
    assert indicator.events == ["initialize"]


def test_calculate_runs_template_method_and_cache_miss(
    indicator: DummyIndicator,
) -> None:
    """A first calculation validates input, executes, caches, and records state."""
    result = indicator.calculate(4)

    assert result.values == 4
    assert result.bars_processed == 1
    assert indicator.last_result is result
    assert indicator.calculation_count == 1
    assert indicator.cache.count == 1
    assert indicator.events == ["initialize", "before:4", "after:4:4"]


def test_calculate_uses_cache_on_matching_input(indicator: DummyIndicator) -> None:
    """A repeated calculation returns the cached immutable result."""
    first = indicator.calculate(4)
    second = indicator.calculate(4)

    assert second is first
    assert indicator.calculation_count == 1
    assert indicator.events[-1] == "cache:4:4"


def test_calculate_can_bypass_cache(indicator: DummyIndicator) -> None:
    """Cache use can be disabled for an individual calculation."""
    indicator.calculate(4)
    result = indicator.calculate(4, use_cache=False)

    assert result.values == 4
    assert indicator.calculation_count == 2
    assert indicator.cache.count == 1


def test_calculate_respects_disabled_cache() -> None:
    """Configuration can disable cache reads and writes."""
    indicator = DummyIndicator(config=IndicatorConfig(cache_enabled=False))

    indicator.calculate(2)
    indicator.calculate(2)

    assert indicator.calculation_count == 2
    assert indicator.cache.count == 0


def test_calculate_wraps_validation_errors(indicator: DummyIndicator) -> None:
    """Value errors from validation are exposed as indicator validation errors."""
    with pytest.raises(IndicatorValidationError, match="non-negative"):
        indicator.calculate(-1)

    assert indicator.calculation_count == 0
    assert indicator.cache.count == 0


def test_calculate_propagates_errors_and_invokes_error_hook(
    indicator: DummyIndicator,
) -> None:
    """Calculation errors propagate unchanged after the error hook runs."""
    with pytest.raises(RuntimeError, match="calculation failed"):
        indicator.calculate(99)

    assert indicator.events[-1] == "error:calculation failed"
    assert indicator.last_result is None


def test_calculate_batch_preserves_input_order(indicator: DummyIndicator) -> None:
    """Batch calculations produce one ordered result per input."""
    results = indicator.calculate_batch((1, 2, 3))

    assert tuple(result.values for result in results) == (1, 2, 3)
    assert indicator.calculation_count == 3
    assert indicator.cache.count == 3


def test_update_retains_stream_input_and_invokes_hook(
    indicator: DummyIndicator,
) -> None:
    """A streaming update calculates, retains input, and invokes its hook."""
    result = indicator.update(5)

    assert result.values == 5
    assert indicator.stream_inputs == (5,)
    assert indicator.stream_size == 1
    assert indicator.events[-1] == "update:5:5"


def test_update_batch_and_stream_iterator(indicator: DummyIndicator) -> None:
    """Streaming batches retain input order and expose stable iteration."""
    results = indicator.update_batch([1, 2, 3])
    stream_iterator: Iterator[int] = indicator.iter_stream_inputs()

    assert tuple(result.values for result in results) == (1, 2, 3)
    assert tuple(stream_iterator) == (1, 2, 3)
    assert indicator.stream_inputs == (1, 2, 3)


def test_reset_clears_runtime_state_and_invokes_hook(indicator: DummyIndicator) -> None:
    """Reset clears cached, streamed, and last-result state."""
    indicator.update(1)
    indicator.reset()

    assert indicator.cache.count == 0
    assert indicator.stream_inputs == ()
    assert indicator.last_result is None
    assert indicator.is_initialized is True
    assert indicator.events[-1] == "reset"


def test_close_resets_state_and_allows_reinitialization(
    indicator: DummyIndicator,
) -> None:
    """Close clears runtime state and a subsequent calculation reinitializes."""
    indicator.update(1)
    indicator.close()

    assert indicator.is_initialized is False
    assert indicator.events[-2:] == ["reset", "close"]

    assert indicator.calculate(2).values == 2


def test_clear_cache_removes_cached_results(indicator: DummyIndicator) -> None:
    """Cache maintenance removes all result entries without resetting state."""
    indicator.calculate_batch((1, 2))
    indicator.clear_cache()

    assert indicator.cache.count == 0
    assert indicator.last_result is not None


def test_call_representation_and_display_name(indicator: DummyIndicator) -> None:
    """Call, repr, and str expose the expected user-facing behavior."""
    result = indicator(7)

    assert result.values == 7
    assert str(indicator) == "Dummy Indicator"
    assert repr(indicator) == (
        "DummyIndicator(name='dummy', initialized=True, cache_entries=1)"
    )


def test_public_hook_methods_are_safe_to_call(indicator: DummyIndicator) -> None:
    """Hook methods remain directly callable extension points."""
    result = IndicatorResult(values=1)
    error = RuntimeError("hook")

    indicator.on_initialize()
    indicator.on_reset()
    indicator.on_close()
    indicator.on_before_calculate(1)
    indicator.on_after_calculate(1, result)
    indicator.on_cache_hit(1, result)
    indicator.on_update(1, result)
    indicator.on_error(error)

    assert indicator.events == [
        "initialize",
        "reset",
        "close",
        "before:1",
        "after:1:1",
        "cache:1:1",
        "update:1:1",
        "error:hook",
    ]


def test_invalid_result_is_rejected() -> None:
    """The result-validation stage rejects non-result values at runtime."""
    with pytest.raises(IndicatorCalculationError, match="IndicatorResult"):
        DummyIndicator._validate_result(cast(IndicatorResult, object()))


def test_calculate_batch_empty(indicator: DummyIndicator) -> None:
    """An empty calculation batch returns an empty immutable result sequence."""
    assert indicator.calculate_batch(()) == ()


def test_update_batch_empty(indicator: DummyIndicator) -> None:
    """An empty streaming batch leaves the retained stream empty."""
    assert indicator.update_batch(()) == ()
    assert indicator.stream_inputs == ()
    assert indicator.stream_size == 0


def test_close_then_calculate_reinitializes(indicator: DummyIndicator) -> None:
    """Closing clears cached state and the next calculation initializes again."""
    first = indicator.calculate(8)
    indicator.close()

    assert indicator.cache.count == 0

    second = indicator.calculate(8)

    assert second.values == first.values
    assert indicator.calculation_count == 2
    assert indicator.cache.count == 1
    assert indicator.events.count("initialize") == 2


def test_reset_clears_stream_before_next_update(indicator: DummyIndicator) -> None:
    """Reset removes prior stream input before the next streaming update."""
    indicator.update(1)
    indicator.reset()
    indicator.update(2)

    assert indicator.stream_inputs == (2,)
    assert indicator.stream_size == 1


def test_call_uses_cache(indicator: DummyIndicator) -> None:
    """Repeated calls use the same cached calculation result."""
    first = indicator(10)
    second = indicator(10)

    assert second is first
    assert indicator.calculation_count == 1
