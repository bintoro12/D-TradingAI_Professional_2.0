"""Tests for the linear weighted moving-average indicator."""

from __future__ import annotations

from math import isfinite

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.moving_average.lwma import LWMA, LinearWeightedMovingAverage
from src.indicators.result import IndicatorResult


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the tuple output produced by an LWMA batch calculation."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_uses_default_period() -> None:
    """LWMA uses the standard fourteen-bar period by default."""
    indicator = LinearWeightedMovingAverage()

    assert indicator.period == 14
    assert indicator.required_bars == 14
    assert indicator.weight_total == pytest.approx(105.0)
    assert indicator.stream_lwma is None


def test_constructor_accepts_custom_period() -> None:
    """LWMA retains a caller-supplied positive period."""
    indicator = LinearWeightedMovingAverage(period=4)

    assert indicator.period == 4
    assert indicator.weight_total == pytest.approx(10.0)


@pytest.mark.parametrize("period", [0, -1, True])
def test_constructor_rejects_invalid_period(period: int) -> None:
    """LWMA rejects zero, negative, and boolean periods."""
    with pytest.raises(ValueError, match="positive integer"):
        LinearWeightedMovingAverage(period=period)


def test_metadata_describes_lwma() -> None:
    """Default LWMA metadata identifies name, display name, and category."""
    metadata = LinearWeightedMovingAverage().metadata

    assert metadata.name == "lwma"
    assert metadata.display_name == "Linear Weighted Moving Average"
    assert metadata.category is IndicatorCategory.TREND


def test_batch_calculation_constant_prices() -> None:
    """A constant series produces constant LWMA values."""
    result = LinearWeightedMovingAverage(period=3).calculate((5.0, 5.0, 5.0, 5.0))

    assert _series(result) == pytest.approx((5.0, 5.0))
    assert result.bars_processed == 4


def test_batch_calculation_increasing_prices() -> None:
    """Recent higher prices receive greater linear weight."""
    result = LinearWeightedMovingAverage(period=3).calculate(
        (1.0, 2.0, 3.0, 4.0, 5.0)
    )

    assert _series(result) == pytest.approx((14.0 / 6.0, 20.0 / 6.0, 26.0 / 6.0))


def test_batch_calculation_decreasing_prices() -> None:
    """Recent lower prices pull the weighted mean down more strongly."""
    result = LinearWeightedMovingAverage(period=3).calculate(
        (5.0, 4.0, 3.0, 2.0, 1.0)
    )

    assert _series(result) == pytest.approx((22.0 / 6.0, 16.0 / 6.0, 10.0 / 6.0))


def test_weighted_calculation_uses_linear_weights() -> None:
    """The newest item receives period weight and the oldest receives one."""
    result = LinearWeightedMovingAverage(period=4).calculate((1.0, 2.0, 3.0, 4.0))

    assert _series(result) == pytest.approx((3.0,))


def test_streaming_update_warms_up_then_updates_in_constant_time() -> None:
    """Streaming LWMA warms up then applies its rolling weighted recurrence."""
    indicator = LinearWeightedMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(1.0)
    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(2.0)

    seeded = indicator.update_price(3.0)
    rolled = indicator.update_price(4.0)

    assert seeded.values == pytest.approx(14.0 / 6.0)
    assert rolled.values == pytest.approx(20.0 / 6.0)
    assert indicator.stream_lwma == pytest.approx(20.0 / 6.0)


def test_streaming_update_honours_configured_warmup() -> None:
    """A warmup longer than the period delays emitted LWMA results."""
    indicator = LinearWeightedMovingAverage(
        period=3,
        config=IndicatorConfig(warmup_bars=5),
    )

    for price in (1.0, 2.0, 3.0, 4.0):
        with pytest.raises(NotEnoughBarsError):
            indicator.update_price(price)

    result = indicator.update_price(5.0)

    assert result.values == pytest.approx(26.0 / 6.0)
    assert result.bars_processed == 5


def test_batch_and_streaming_calculations_have_same_final_value() -> None:
    """The O(1) streaming recurrence matches the batch calculation result."""
    prices = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
    batch_result = LinearWeightedMovingAverage(period=3).calculate(prices)
    streaming = LinearWeightedMovingAverage(period=3)

    for price in prices[:-1]:
        try:
            streaming.update_price(price)
        except NotEnoughBarsError:
            pass

    stream_result = streaming.update_price(prices[-1])

    assert stream_result.values == pytest.approx(_series(batch_result)[-1])


def test_cache_hit_reuses_batch_result() -> None:
    """Cache-enabled repeated calculations return the same result object."""
    indicator = LinearWeightedMovingAverage(period=3)
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is first
    assert indicator.cache.count == 1


def test_cache_disabled_does_not_store_batch_results() -> None:
    """Cache-disabled calculations produce fresh results without cache entries."""
    indicator = LinearWeightedMovingAverage(
        period=3,
        config=IndicatorConfig(cache_enabled=False),
    )
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is not first
    assert indicator.cache.count == 0


def test_reset_clears_weighted_streaming_state() -> None:
    """Reset removes retained prices, weighted sums, and cached results."""
    indicator = LinearWeightedMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.reset()

    assert indicator.stream_values == ()
    assert indicator.stream_lwma is None
    assert indicator.cache.count == 0


def test_close_clears_weighted_streaming_state() -> None:
    """Close releases state and requires a new warmup sequence."""
    indicator = LinearWeightedMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.close()

    assert indicator.is_initialized is False
    assert indicator.stream_values == ()
    assert indicator.stream_lwma is None

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(10.0)


def test_call_calculates_lwma_and_alias_is_exposed() -> None:
    """LWMA is callable and the short alias names the concrete implementation."""
    indicator = LWMA(period=3)

    result = indicator((1.0, 2.0, 3.0))

    assert isinstance(indicator, LinearWeightedMovingAverage)
    assert _series(result) == pytest.approx((14.0 / 6.0,))


def test_repr_reports_lwma_runtime_identity() -> None:
    """The inherited representation includes LWMA metadata and cache state."""
    indicator = LinearWeightedMovingAverage(period=3)

    assert repr(indicator) == (
        "LinearWeightedMovingAverage(name='lwma', initialized=False, "
        "cache_entries=0)"
    )


def test_large_dataset_calculation_is_finite_and_complete() -> None:
    """A large series produces one finite result per completed window."""
    prices = tuple(float(index) for index in range(10_000))
    result = LinearWeightedMovingAverage(period=20).calculate(prices)
    values = _series(result)

    assert len(values) == 9_981
    assert result.bars_processed == 10_000
    assert isfinite(values[-1])


def test_numerical_stability_with_large_price_magnitudes() -> None:
    """Stable fsum updates retain finite results for large price values."""
    prices = tuple(1_000_000_000_000.0 + float(index) for index in range(100))

    result = LinearWeightedMovingAverage(period=10).calculate(prices)

    assert isfinite(_series(result)[-1])


def test_exception_handling_rejects_short_or_invalid_price_series() -> None:
    """Input validation rejects insufficient and non-finite price series."""
    indicator = LinearWeightedMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.calculate((1.0, 2.0))
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate((1.0, float("nan"), 3.0))
