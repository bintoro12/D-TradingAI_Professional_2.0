"""Tests for the Moving Average Convergence Divergence indicator."""

from __future__ import annotations

from math import isfinite

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.momentum.macd import (
    MACD,
    MACDResult,
    MovingAverageConvergenceDivergence,
)
from src.indicators.moving_average.ema import ExponentialMovingAverage


def _series(value: float | tuple[float, ...]) -> tuple[float, ...]:
    """Return a batch MACD component as a tuple."""
    assert isinstance(value, tuple)
    return value


def test_constructor_metadata_parameters_and_repr() -> None:
    """MACD exposes documented defaults, metadata, and a useful representation."""
    indicator = MovingAverageConvergenceDivergence()
    assert (indicator.fast_period, indicator.slow_period, indicator.signal_period) == (
        12,
        26,
        9,
    )
    assert indicator.required_bars == 34
    assert indicator.metadata.name == "macd"
    assert "MovingAverageConvergenceDivergence" in repr(indicator)
    assert MACD is MovingAverageConvergenceDivergence

    with pytest.raises(ValueError, match="positive integer"):
        MACD(fast_period=0)
    with pytest.raises(ValueError, match="less than"):
        MACD(fast_period=3, slow_period=3)


def test_manual_formula_and_ema_composition() -> None:
    """MACD aligns composed EMA outputs and derives every component correctly."""
    prices = (1.0, 2.0, 3.0, 4.0, 5.0)
    result = MACD(fast_period=2, slow_period=3, signal_period=2).calculate(prices)

    fast = ExponentialMovingAverage(2).calculate(prices).values
    slow = ExponentialMovingAverage(3).calculate(prices).values
    assert isinstance(fast, tuple)
    assert isinstance(slow, tuple)
    raw_macd = tuple(fast[index + 1] - value for index, value in enumerate(slow))
    signal = ExponentialMovingAverage(2).calculate(raw_macd).values
    assert isinstance(signal, tuple)
    expected_macd = raw_macd[1:]

    assert _series(result.macd_line) == pytest.approx(expected_macd)
    assert _series(result.signal_line) == pytest.approx(signal)
    assert _series(result.histogram) == pytest.approx(
        tuple(left - right for left, right in zip(expected_macd, signal, strict=True))
    )


@pytest.mark.parametrize(
    "prices",
    [
        (10.0, 10.0, 10.0, 10.0),
        (1.0, 2.0, 3.0, 4.0, 5.0, 6.0),
        (6.0, 5.0, 4.0, 3.0, 2.0, 1.0),
        (1.0, 3.0, 2.0, 4.0, 1.0, 5.0),
    ],
)
def test_market_shapes_batch_and_streaming_consistency(
    prices: tuple[float, ...],
) -> None:
    """Constant, trending, and oscillating markets agree in both execution modes."""
    batch_indicator = MACD(fast_period=2, slow_period=3, signal_period=2)
    batch = batch_indicator(prices)
    stream_indicator = MACD(fast_period=2, slow_period=3, signal_period=2)
    for price in prices[:-1]:
        if len(stream_indicator.stream_prices) < stream_indicator.required_bars - 1:
            with pytest.raises(NotEnoughBarsError):
                stream_indicator.update_price(price)
        else:
            stream_indicator.update_price(price)
    stream = stream_indicator.update_price(prices[-1])

    assert stream.macd_line == pytest.approx(_series(batch.macd_line)[-1])
    assert stream.signal_line == pytest.approx(_series(batch.signal_line)[-1])
    assert stream.histogram == pytest.approx(_series(batch.histogram)[-1])
    if len(set(prices)) == 1:
        assert stream.macd_line == pytest.approx(0.0)
        assert stream.signal_line == pytest.approx(0.0)
        assert stream.histogram == pytest.approx(0.0)


def test_batch_cache_call_reset_and_close_lifecycle() -> None:
    """MACD honors cache configuration and correctly resets and closes state."""
    prices = (1.0, 2.0, 3.0, 4.0)
    indicator = MACD(fast_period=2, slow_period=3, signal_period=2)
    first = indicator(prices)
    assert indicator.calculate(prices) is first
    assert indicator.cache.count == 1
    indicator.reset()
    assert indicator.stream_macd is None
    assert indicator.cache.count == 0
    indicator.close()
    assert not indicator.is_initialized

    uncached = MACD(
        fast_period=2,
        slow_period=3,
        signal_period=2,
        config=IndicatorConfig(cache_enabled=False),
    )
    uncached.calculate(prices)
    uncached.calculate(prices)
    assert uncached.cache.count == 0


def test_invalid_insufficient_and_large_numerically_stable_inputs() -> None:
    """MACD rejects invalid data and remains finite for a large price series."""
    indicator = MACD(fast_period=2, slow_period=3, signal_period=2)
    with pytest.raises(NotEnoughBarsError):
        indicator.calculate((1.0, 2.0, 3.0))
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate((1.0, 2.0, float("nan"), 4.0))

    prices = tuple(100.0 + (index % 19) * 0.1 for index in range(20_000))
    result: MACDResult = MACD().calculate(prices)
    assert len(_series(result.values)) == len(prices) - 34 + 1
    assert all(isfinite(value) for value in _series(result.histogram))
