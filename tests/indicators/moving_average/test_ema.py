"""Tests for the exponential moving-average indicator."""

from __future__ import annotations

from math import isfinite

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.moving_average.ema import EMA, ExponentialMovingAverage
from src.indicators.result import IndicatorResult


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the tuple output produced by an EMA batch calculation."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_uses_default_period() -> None:
    """EMA uses the standard fourteen-bar period by default."""
    indicator = ExponentialMovingAverage()

    assert indicator.period == 14
    assert indicator.required_bars == 14
    assert indicator.stream_ema is None


def test_constructor_accepts_custom_period() -> None:
    """EMA stores a caller-supplied positive period."""
    indicator = ExponentialMovingAverage(period=7)

    assert indicator.period == 7
    assert indicator.required_bars == 7


@pytest.mark.parametrize("period", [0, -1, True])
def test_constructor_rejects_invalid_period(period: int) -> None:
    """EMA rejects zero, negative, and boolean periods."""
    with pytest.raises(ValueError, match="positive integer"):
        ExponentialMovingAverage(period=period)


def test_metadata_describes_ema() -> None:
    """Default EMA metadata identifies its name, display name, and category."""
    metadata = ExponentialMovingAverage().metadata

    assert metadata.name == "ema"
    assert metadata.display_name == "Exponential Moving Average"
    assert metadata.category is IndicatorCategory.TREND


def test_alpha_matches_standard_ema_smoothing_factor() -> None:
    """Alpha is calculated as two divided by period plus one."""
    indicator = ExponentialMovingAverage(period=9)

    assert indicator.alpha == pytest.approx(2.0 / 10.0)


def test_batch_calculation_constant_prices() -> None:
    """A constant series produces constant EMA values."""
    result = ExponentialMovingAverage(period=3).calculate((5.0, 5.0, 5.0, 5.0))

    assert _series(result) == pytest.approx((5.0, 5.0))
    assert result.bars_processed == 4


def test_batch_calculation_increasing_prices() -> None:
    """EMA follows an increasing series using the expected recurrence."""
    result = ExponentialMovingAverage(period=3).calculate((1.0, 2.0, 3.0, 4.0, 5.0))

    assert _series(result) == pytest.approx((2.0, 3.0, 4.0))


def test_batch_calculation_decreasing_prices() -> None:
    """EMA follows a decreasing series using the expected recurrence."""
    result = ExponentialMovingAverage(period=3).calculate((5.0, 4.0, 3.0, 2.0, 1.0))

    assert _series(result) == pytest.approx((4.0, 3.0, 2.0))


def test_first_batch_ema_uses_sma_seed() -> None:
    """The first EMA equals the arithmetic mean of the first period prices."""
    result = ExponentialMovingAverage(period=4).calculate((2.0, 4.0, 6.0, 8.0, 10.0))

    assert _series(result)[0] == pytest.approx(5.0)


def test_streaming_update_warms_up_then_calculates_incrementally() -> None:
    """Streaming EMA waits for its seed then applies O(1) recurrence updates."""
    indicator = ExponentialMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(1.0)
    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(2.0)

    seeded = indicator.update_price(3.0)
    updated = indicator.update_price(4.0)

    assert seeded.values == pytest.approx(2.0)
    assert updated.values == pytest.approx(3.0)
    assert indicator.stream_ema == pytest.approx(3.0)
    assert indicator.stream_values == (1.0, 2.0, 3.0, 4.0)


def test_streaming_update_honours_configured_warmup() -> None:
    """A configuration warmup longer than the period delays emitted results."""
    indicator = ExponentialMovingAverage(
        period=3,
        config=IndicatorConfig(warmup_bars=5),
    )

    for price in (1.0, 2.0, 3.0, 4.0):
        with pytest.raises(NotEnoughBarsError):
            indicator.update_price(price)

    result = indicator.update_price(5.0)

    assert result.values == pytest.approx(4.0)
    assert result.bars_processed == 5


def test_batch_and_streaming_calculations_have_same_final_ema() -> None:
    """Batch and incremental paths converge to the same final EMA value."""
    prices = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
    batch_result = ExponentialMovingAverage(period=3).calculate(prices)
    streaming = ExponentialMovingAverage(period=3)

    for price in prices[:-1]:
        try:
            streaming.update_price(price)
        except NotEnoughBarsError:
            pass

    stream_result = streaming.update_price(prices[-1])

    assert stream_result.values == pytest.approx(_series(batch_result)[-1])


def test_cache_enabled_reuses_batch_result() -> None:
    """Cache-enabled repeated batch calculations return the same result object."""
    indicator = ExponentialMovingAverage(period=3)
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is first
    assert indicator.cache.count == 1


def test_cache_disabled_does_not_store_batch_results() -> None:
    """Cache-disabled calculations always produce a fresh result."""
    indicator = ExponentialMovingAverage(
        period=3,
        config=IndicatorConfig(cache_enabled=False),
    )
    prices = (1.0, 2.0, 3.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)

    assert second is not first
    assert indicator.cache.count == 0


def test_reset_clears_ema_streaming_state() -> None:
    """Reset clears retained prices, the incremental EMA, and cached results."""
    indicator = ExponentialMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.reset()

    assert indicator.stream_values == ()
    assert indicator.stream_ema is None
    assert indicator.cache.count == 0


def test_close_clears_ema_streaming_state() -> None:
    """Close releases EMA stream state and permits a new warmup cycle."""
    indicator = ExponentialMovingAverage(period=3)

    for price in (1.0, 2.0, 3.0):
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass

    indicator.close()

    assert indicator.is_initialized is False
    assert indicator.stream_values == ()
    assert indicator.stream_ema is None

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(10.0)


def test_large_dataset_calculation_is_finite_and_complete() -> None:
    """A large series completes with one finite output per completed window."""
    prices = tuple(float(index) for index in range(10_000))
    indicator = ExponentialMovingAverage(period=20)

    result = indicator.calculate(prices)
    values = _series(result)

    assert len(values) == 9_981
    assert result.bars_processed == 10_000
    assert isfinite(values[-1])


def test_numerical_stability_with_large_price_magnitudes() -> None:
    """Stable recurrence keeps large finite inputs numerically finite."""
    prices = tuple(1_000_000_000_000.0 + float(index) for index in range(100))

    result = ExponentialMovingAverage(period=10).calculate(prices)

    assert isfinite(_series(result)[-1])


def test_exception_handling_rejects_short_or_invalid_price_series() -> None:
    """Input validation reports insufficient and non-finite price data."""
    indicator = ExponentialMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.calculate((1.0, 2.0))
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate((1.0, float("nan"), 3.0))


def test_repr_reports_ema_runtime_identity() -> None:
    """The inherited representation includes EMA metadata and cache state."""
    indicator = ExponentialMovingAverage(period=3)

    assert repr(indicator) == (
        "ExponentialMovingAverage(name='ema', initialized=False, cache_entries=0)"
    )


def test_call_calculates_ema_and_alias_is_exposed() -> None:
    """EMA is callable and the short alias names the concrete implementation."""
    indicator = EMA(period=3)

    result = indicator((1.0, 2.0, 3.0))

    assert isinstance(indicator, ExponentialMovingAverage)
    assert _series(result) == pytest.approx((2.0,))
