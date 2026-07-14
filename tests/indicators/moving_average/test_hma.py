"""Tests for the Hull moving-average indicator."""

from __future__ import annotations

import pytest

from src.indicators.exceptions import NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.moving_average.hma import HMA, HullMovingAverage
from src.indicators.result import IndicatorResult


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the immutable numeric series from a batch HMA result."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_exposes_composed_periods_and_metadata() -> None:
    """HMA derives its half and square-root periods from the full period."""
    indicator = HullMovingAverage(period=9)

    assert indicator.half_period == 4
    assert indicator.root_period == 3
    assert indicator.required_bars == 11
    assert indicator.metadata.name == "hma"
    assert indicator.metadata.category is IndicatorCategory.TREND


@pytest.mark.parametrize("period", [0, 1, -1, True])
def test_constructor_rejects_periods_without_a_half_window(period: int) -> None:
    """HMA requires a valid full and non-empty half LWMA window."""
    with pytest.raises(ValueError):
        HullMovingAverage(period=period)


def test_batch_calculation_matches_the_composed_hull_formula() -> None:
    """HMA aligns the short and full LWMAs before final smoothing."""
    result = HullMovingAverage(period=4).calculate((1.0, 2.0, 3.0, 4.0, 5.0))

    assert _series(result) == pytest.approx((5.0,))
    assert result.bars_processed == 5


def test_streaming_calculation_matches_the_batch_result() -> None:
    """Composed streaming LWMAs emit the same latest HMA as the batch path."""
    prices = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0)
    batch = HullMovingAverage(period=4).calculate(prices)
    indicator = HullMovingAverage(period=4)

    for price in prices[:-1]:
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass
    streamed = indicator.update_price(prices[-1])

    assert streamed.values == pytest.approx(_series(batch)[-1])
    assert indicator.stream_hma == pytest.approx(_series(batch)[-1])


def test_cache_and_reset_follow_the_shared_lifecycle() -> None:
    """External HMA cache and all internal streaming stages reset together."""
    indicator = HullMovingAverage(period=4)
    prices = (1.0, 2.0, 3.0, 4.0, 5.0)

    first = indicator.calculate(prices)
    second = indicator.calculate(prices)
    for price in prices:
        try:
            indicator.update_price(price)
        except NotEnoughBarsError:
            pass
    indicator.reset()

    assert second is first
    assert indicator.cache.count == 0
    assert indicator.stream_values == ()
    assert indicator.stream_hma is None


def test_alias_and_call_are_available() -> None:
    """The alias and callable interface use the standard indicator contract."""
    indicator = HMA(period=4)

    result = indicator((1.0, 2.0, 3.0, 4.0, 5.0))

    assert isinstance(indicator, HullMovingAverage)
    assert _series(result) == pytest.approx((5.0,))
