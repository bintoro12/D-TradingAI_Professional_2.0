"""Tests for the SuperTrend indicator."""

from __future__ import annotations

import math

import pytest

from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.volatility.supertrend import ST, SuperTrend, SuperTrendResult


def _bars(*closes: float) -> tuple[tuple[float, float, float], ...]:
    """Create valid fixed-range OHLC bars from close prices."""
    return tuple((close + 1.0, close - 1.0, close) for close in closes)


def _result(result: SuperTrendResult) -> SuperTrendResult:
    """Return a result while documenting the expected typed contract."""
    return result


def test_constructor_metadata_and_validation() -> None:
    """SuperTrend exposes configuration and rejects invalid parameters."""
    indicator = SuperTrend(atr_period=3, multiplier=2.0)

    assert indicator.metadata.name == "supertrend"
    assert indicator.atr_period == 3
    with pytest.raises(ValueError):
        SuperTrend(multiplier=0.0)
    with pytest.raises(ValueError):
        SuperTrend(atr_period=0)


def test_manual_formula_constant_market_and_trending_market() -> None:
    """Constant ranges produce known basic/final bands and finite trend values."""
    constant = _result(
        SuperTrend(atr_period=2, multiplier=3.0).calculate(_bars(10.0, 10.0, 10.0))
    )
    trending = _result(SuperTrend(atr_period=2).calculate(_bars(1.0, 2.0, 3.0, 4.0)))

    assert constant.basic_upper_band == pytest.approx((16.0, 16.0))
    assert constant.basic_lower_band == pytest.approx((4.0, 4.0))
    assert constant.supertrend == pytest.approx((16.0, 16.0))
    assert all(math.isfinite(value) for value in trending.supertrend)


def test_streaming_batch_consistency_reversal_cache_and_lifecycle() -> None:
    """Streaming state matches batch values and supports cache/reset/close APIs."""
    bars = _bars(10.0, 11.0, 12.0, 20.0, 5.0, 4.0)
    batch = _result(SuperTrend(atr_period=2).calculate(bars))
    indicator = ST(atr_period=2)

    with pytest.raises(NotEnoughBarsError):
        indicator.update_bar(*bars[0])
    for bar in bars[1:-1]:
        indicator.update_bar(*bar)
    streamed = indicator.update_bar(*bars[-1])

    assert streamed.supertrend == pytest.approx(batch.supertrend[-1])
    assert streamed.direction == batch.direction[-1]
    assert "SuperTrend(name='supertrend'" in repr(indicator)
    first = indicator.calculate(bars)
    second = indicator.calculate(bars)
    assert second is first
    indicator.reset()
    assert indicator.stream_supertrend is None
    indicator.close()
    assert indicator.is_initialized is False


def test_call_large_data_and_invalid_or_insufficient_inputs() -> None:
    """Callable, large-input, invalid-input, and short-input paths are covered."""
    result = ST(atr_period=2)(_bars(1.0, 2.0))
    large = SuperTrend(atr_period=14).calculate(
        _bars(*(float(index) for index in range(1, 1_001)))
    )

    assert isinstance(result, SuperTrendResult)
    assert len(large.supertrend) == 987
    with pytest.raises(NotEnoughBarsError):
        SuperTrend(atr_period=3).calculate(_bars(1.0, 2.0))
    with pytest.raises(InvalidPriceSeriesError):
        SuperTrend(atr_period=2).calculate(((1.0, 2.0, 1.5), (3.0, 1.0, 2.0)))
