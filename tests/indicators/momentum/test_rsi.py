"""Tests for the Relative Strength Index indicator."""

from __future__ import annotations

import pytest

from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.momentum.rsi import RSI, RelativeStrengthIndex
from src.indicators.result import IndicatorResult


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the immutable batch RSI series."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_metadata_and_validation() -> None:
    """RSI exposes momentum metadata and validates its period."""
    indicator = RelativeStrengthIndex(period=3)
    assert indicator.required_bars == 4
    assert indicator.metadata.name == "rsi"
    with pytest.raises(ValueError):
        RelativeStrengthIndex(period=0)


@pytest.mark.parametrize(
    ("prices", "expected"),
    [
        ((1.0, 1.0, 1.0, 1.0), 50.0),
        ((1.0, 2.0, 3.0, 4.0), 100.0),
        ((4.0, 3.0, 2.0, 1.0), 0.0),
    ],
)
def test_constant_rising_and_falling_edge_cases(
    prices: tuple[float, ...], expected: float
) -> None:
    """RSI handles zero gain, zero loss, and both-zero cases explicitly."""
    assert _series(RelativeStrengthIndex(period=3).calculate(prices)) == pytest.approx(
        (expected,)
    )


def test_manual_formula_streaming_cache_and_lifecycle() -> None:
    """Batch and streaming RSI agree while cache and reset follow lifecycle."""
    prices = (1.0, 3.0, 2.0, 4.0, 3.0)
    indicator = RSI(period=3)
    batch = indicator(prices)
    assert _series(batch)[0] == pytest.approx(80.0)
    assert indicator.calculate(prices) is batch
    stream = RSI(period=3)
    for price in prices[:3]:
        with pytest.raises(NotEnoughBarsError):
            stream.update_price(price)
    stream.update_price(prices[3])
    current = stream.update_price(prices[4])
    assert current.values == pytest.approx(_series(batch)[-1])
    stream.reset()
    assert stream.stream_rsi is None
    stream.close()
    assert stream.is_initialized is False


def test_large_invalid_and_insufficient_inputs() -> None:
    """RSI handles large oscillation data and rejects invalid short inputs."""
    prices = tuple(float(index % 7) for index in range(10_000))
    result = RelativeStrengthIndex(period=14).calculate(prices)
    assert len(_series(result)) == 9_986
    with pytest.raises(NotEnoughBarsError):
        RelativeStrengthIndex(period=3).calculate((1.0, 2.0))
    with pytest.raises(InvalidPriceSeriesError):
        RelativeStrengthIndex(period=3).calculate((1.0, 2.0, float("nan"), 4.0))
