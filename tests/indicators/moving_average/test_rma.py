"""Tests for Wilder's recursive moving-average indicator."""

from __future__ import annotations

from math import isfinite

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.moving_average.rma import RMA, RecursiveMovingAverage
from src.indicators.result import IndicatorResult


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the tuple output produced by an RMA batch calculation."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_uses_default_period() -> None:
    """RMA uses the standard fourteen-bar period by default."""
    indicator = RecursiveMovingAverage()

    assert indicator.period == 14
    assert indicator.required_bars == 14
    assert indicator.stream_rma is None


def test_constructor_accepts_custom_period() -> None:
    """RMA retains a caller-supplied positive period."""
    indicator = RecursiveMovingAverage(period=7)

    assert indicator.period == 7
    assert indicator.required_bars == 7


@pytest.mark.parametrize("period", [0, -1, True])
def test_constructor_rejects_invalid_period(period: int) -> None:
    """RMA rejects zero, negative, and boolean periods."""
    with pytest.raises(ValueError, match="positive integer"):
        RecursiveMovingAverage(period=period)


def test_metadata_describes_rma() -> None:
    """Default RMA metadata identifies name, display name, and category."""
    metadata = RecursiveMovingAverage().metadata

    assert metadata.name == "rma"
    assert metadata.display_name == "Wilder's Recursive Moving Average"
    assert metadata.category is IndicatorCategory.TREND


def test_wilder_seed_is_sma_of_initial_period() -> None:
    """The first RMA value equals the SMA of the first period prices."""
    result = RecursiveMovingAverage(period=3).calculate((1.0, 2.0, 3.0, 4.0))

    assert _series(result)[0] == pytest.approx(2.0)


def test_manual_wilder_formula_verification() -> None:
    """Batch RMA follows Wilder's documented recursive formula exactly."""
    result = RecursiveMovingAverage(period=3).calculate((1.0, 2.0, 3.0, 4.0, 5.0))

    assert _series(result) == pytest.approx((2.0, 8.0 / 3.0, 31.0 / 9.0))


def test_batch_calculation_constant_prices() -> None:
    """A constant series produces constant RMA values."""
    result = RecursiveMovingAverage(period=3).calculate((5.0, 5.0, 5.0, 5.0))

    assert _series(result) == pytest.approx((5.0, 5.0))
    assert result.bars_processed == 4


def test_batch_calculation_increasing_prices() -> None:
    """RMA follows an increasing series through Wilder's recurrence."""
    result = RecursiveMovingAverage(period=3).calculate((1.0, 2.0, 3.0, 4.0, 5.0))

    assert _series(result) == pytest.approx((2.0, 8.0 / 3.0, 31.0 / 9.0))


def test_batch_calculation_decreasing_prices() -> None:
    """RMA follows a decreasing series through Wilder's recurrence."""
    result = RecursiveMovingAverage(period=3).calculate((5.0, 4.0, 3.0, 2.0, 1.0))

    assert _series(result) == pytest.approx((4.0, 10.0 / 3.0, 23.0 / 9.0))


def test_streaming_calculation_warms_up_then_updates() -> None:
    """Streaming RMA waits for a seed and then applies its recurrence in O(1)."""
    indicator = RecursiveMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(1.0)
    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(2.0)

    seeded = indicator.update_price(3.0)
    updated = indicator.update_price(4.0)

    assert seeded.values == pytest.approx(2.0)
    assert updated.values == pytest.approx(8.0 / 3.0)
    assert indicator.stream_rma == pytest.approx(8.0 / 3.0)


def test_streaming_calculation_honours_configured_warmup() -> None:
    """Warmup values beyond the period delay the first streaming result."""
    indicator = RecursiveMovingAverage(
        period=3,
        config=IndicatorConfig(warmup_bars=5),
    )

    for price in (1.0, 2.0, 3.0, 4.0):
        with pytest.raises(NotEnoughBarsError):
            indicator.update_price(price)

    result = indicator.update_price(5.0)

    assert result.values == pytest.approx(31.0 / 9.0)
    assert result.bars_processed == 5


def test_batch_and_streaming_calculations_have_same_final_value() -> None:
    """The O(1) streaming recurrence matches the batch result's final RMA."""
    prices = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
    batch_result = RecursiveMovingAverage(period=3).calculate(prices)
    streaming = RecursiveMovingAverage(period=3)

    for price in prices[:-1]:
        try:
            streaming.update_price(price)
        except NotEnoughBarsError:
            pass

    stream_result = streaming.update_price(prices[-1])

    assert stream_result.values == pytest.approx(_series(batch_result)[-1])


def test_cache_hit_reuses_batch_result() -> None:
    """Cache-enabled repeated calculations return the same result object."""
    indicator = RecursiveMovingAverage(period=3)
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is first
    assert indicator.cache.count == 1


def test_cache_disabled_does_not_store_batch_results() -> None:
    """Cache-disabled calculations produce fresh results without cache entries."""
    indicator = RecursiveMovingAverage(
        period=3,
        config=IndicatorConfig(cache_enabled=False),
    )
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is not first
    assert indicator.cache.count == 0


def test_reset_clears_recursive_streaming_state() -> None:
    """Reset removes retained prices, recursive state, and cached results."""
    indicator = RecursiveMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.reset()

    assert indicator.stream_values == ()
    assert indicator.stream_rma is None
    assert indicator.cache.count == 0


def test_close_clears_recursive_streaming_state() -> None:
    """Close releases state and requires a new warmup sequence."""
    indicator = RecursiveMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.close()

    assert indicator.is_initialized is False
    assert indicator.stream_values == ()
    assert indicator.stream_rma is None

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(10.0)


def test_call_calculates_rma_and_alias_is_exposed() -> None:
    """RMA is callable and the short alias names the concrete implementation."""
    indicator = RMA(period=3)

    result = indicator((1.0, 2.0, 3.0))

    assert isinstance(indicator, RecursiveMovingAverage)
    assert _series(result) == pytest.approx((2.0,))


def test_repr_reports_rma_runtime_identity() -> None:
    """The inherited representation includes RMA metadata and cache state."""
    indicator = RecursiveMovingAverage(period=3)

    assert repr(indicator) == (
        "RecursiveMovingAverage(name='rma', initialized=False, cache_entries=0)"
    )


def test_numerical_stability_with_large_price_magnitudes() -> None:
    """Stable fsum recurrence retains finite results for large price values."""
    prices = tuple(1_000_000_000_000.0 + float(index) for index in range(100))

    result = RecursiveMovingAverage(period=10).calculate(prices)

    assert isfinite(_series(result)[-1])


def test_large_dataset_calculation_is_finite_and_complete() -> None:
    """A large series produces one finite result per completed period."""
    prices = tuple(float(index) for index in range(10_000))
    result = RecursiveMovingAverage(period=20).calculate(prices)
    values = _series(result)

    assert len(values) == 9_981
    assert result.bars_processed == 10_000
    assert isfinite(values[-1])


def test_exception_handling_rejects_short_or_invalid_price_series() -> None:
    """Input validation rejects insufficient and non-finite price series."""
    indicator = RecursiveMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.calculate((1.0, 2.0))
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate((1.0, float("nan"), 3.0))
