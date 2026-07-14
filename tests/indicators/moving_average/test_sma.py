"""Tests for the simple moving-average indicator."""

from __future__ import annotations

from math import isfinite

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.moving_average.sma import SMA, SimpleMovingAverage
from src.indicators.result import IndicatorResult


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the tuple output produced by an SMA batch calculation."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_uses_default_period() -> None:
    """SMA uses the standard fourteen-bar period by default."""
    indicator = SimpleMovingAverage()

    assert indicator.period == 14
    assert indicator.required_bars == 14
    assert indicator.stream_sma is None


def test_constructor_accepts_custom_period() -> None:
    """SMA retains a caller-supplied positive period."""
    indicator = SimpleMovingAverage(period=7)

    assert indicator.period == 7
    assert indicator.required_bars == 7


@pytest.mark.parametrize("period", [0, -1, True])
def test_constructor_rejects_invalid_period(period: int) -> None:
    """SMA rejects zero, negative, and boolean periods."""
    with pytest.raises(ValueError, match="positive integer"):
        SimpleMovingAverage(period=period)


def test_metadata_describes_sma() -> None:
    """Default SMA metadata identifies its name, display name, and category."""
    metadata = SimpleMovingAverage().metadata

    assert metadata.name == "sma"
    assert metadata.display_name == "Simple Moving Average"
    assert metadata.category is IndicatorCategory.TREND


def test_batch_calculation_constant_prices() -> None:
    """A constant price series produces constant SMA values."""
    result = SimpleMovingAverage(period=3).calculate((5.0, 5.0, 5.0, 5.0))

    assert _series(result) == pytest.approx((5.0, 5.0))
    assert result.bars_processed == 4


def test_batch_calculation_increasing_prices() -> None:
    """SMA produces expected rolling means for increasing prices."""
    result = SimpleMovingAverage(period=3).calculate((1.0, 2.0, 3.0, 4.0, 5.0))

    assert _series(result) == pytest.approx((2.0, 3.0, 4.0))


def test_batch_calculation_decreasing_prices() -> None:
    """SMA produces expected rolling means for decreasing prices."""
    result = SimpleMovingAverage(period=3).calculate((5.0, 4.0, 3.0, 2.0, 1.0))

    assert _series(result) == pytest.approx((4.0, 3.0, 2.0))


def test_rolling_sum_replaces_expired_price() -> None:
    """Each new batch window removes the oldest value before averaging."""
    result = SimpleMovingAverage(period=2).calculate((1.0, 3.0, 10.0, 14.0))

    assert _series(result) == pytest.approx((2.0, 6.5, 12.0))


def test_streaming_update_warms_up_then_uses_rolling_sum() -> None:
    """Streaming SMA emits only after warmup and rolls its window in O(1)."""
    indicator = SimpleMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(1.0)
    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(2.0)

    seeded = indicator.update_price(3.0)
    rolled = indicator.update_price(6.0)

    assert seeded.values == pytest.approx(2.0)
    assert rolled.values == pytest.approx(11.0 / 3.0)
    assert indicator.stream_sma == pytest.approx(11.0 / 3.0)


def test_streaming_update_honours_configured_warmup() -> None:
    """A warmup greater than the period delays streaming output."""
    indicator = SimpleMovingAverage(
        period=3,
        config=IndicatorConfig(warmup_bars=5),
    )

    for price in (1.0, 2.0, 3.0, 4.0):
        with pytest.raises(NotEnoughBarsError):
            indicator.update_price(price)

    result = indicator.update_price(5.0)

    assert result.values == pytest.approx(4.0)
    assert result.bars_processed == 5


def test_batch_and_streaming_calculations_have_same_final_value() -> None:
    """Batch and streaming paths finish at the same SMA value."""
    prices = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
    batch_result = SimpleMovingAverage(period=3).calculate(prices)
    streaming = SimpleMovingAverage(period=3)

    for price in prices[:-1]:
        try:
            streaming.update_price(price)
        except NotEnoughBarsError:
            pass

    stream_result = streaming.update_price(prices[-1])

    assert stream_result.values == pytest.approx(_series(batch_result)[-1])


def test_cache_hit_reuses_batch_result() -> None:
    """Cache-enabled repeated calculations return the same immutable result."""
    indicator = SimpleMovingAverage(period=3)
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is first
    assert indicator.cache.count == 1


def test_cache_disabled_does_not_store_batch_results() -> None:
    """Cache-disabled calculations produce fresh results without cache entries."""
    indicator = SimpleMovingAverage(
        period=3,
        config=IndicatorConfig(cache_enabled=False),
    )
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is not first
    assert indicator.cache.count == 0


def test_reset_clears_rolling_stream_state() -> None:
    """Reset removes retained streaming values and the rolling mean."""
    indicator = SimpleMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.reset()

    assert indicator.stream_values == ()
    assert indicator.stream_sma is None
    assert indicator.cache.count == 0


def test_close_clears_rolling_stream_state() -> None:
    """Close releases state and a new stream must warm up again."""
    indicator = SimpleMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.close()

    assert indicator.is_initialized is False
    assert indicator.stream_values == ()
    assert indicator.stream_sma is None

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(10.0)


def test_call_calculates_sma_and_alias_is_exposed() -> None:
    """SMA is callable and the short alias names the concrete implementation."""
    indicator = SMA(period=3)

    result = indicator((1.0, 2.0, 3.0))

    assert isinstance(indicator, SimpleMovingAverage)
    assert _series(result) == pytest.approx((2.0,))


def test_repr_reports_sma_runtime_identity() -> None:
    """The inherited representation includes SMA metadata and cache state."""
    indicator = SimpleMovingAverage(period=3)

    assert repr(indicator) == (
        "SimpleMovingAverage(name='sma', initialized=False, cache_entries=0)"
    )


def test_large_dataset_calculation_is_finite_and_complete() -> None:
    """A large series produces one finite result per completed window."""
    prices = tuple(float(index) for index in range(10_000))
    result = SimpleMovingAverage(period=20).calculate(prices)
    values = _series(result)

    assert len(values) == 9_981
    assert result.bars_processed == 10_000
    assert isfinite(values[-1])


def test_numerical_stability_with_large_price_magnitudes() -> None:
    """Compensated rolling sums retain finite results for large prices."""
    prices = tuple(1_000_000_000_000.0 + float(index) for index in range(100))

    result = SimpleMovingAverage(period=10).calculate(prices)

    assert isfinite(_series(result)[-1])


def test_exception_handling_rejects_short_or_invalid_price_series() -> None:
    """Input validation rejects insufficient and non-finite price series."""
    indicator = SimpleMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.calculate((1.0, 2.0))
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate((1.0, float("nan"), 3.0))
