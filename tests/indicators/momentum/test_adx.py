"""Tests for the Average Directional Index indicator."""

from __future__ import annotations

from math import isfinite

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.momentum.adx import ADX, ADXResult, AverageDirectionalIndex


def _series(value: float | tuple[float, ...]) -> tuple[float, ...]:
    """Return a batch ADX component as an immutable series."""
    assert isinstance(value, tuple)
    return value


def _market(length: int, direction: float = 1.0) -> tuple[tuple[float, ...], ...]:
    """Build deterministic, valid OHLC sequences for ADX tests."""
    closes = tuple(100.0 + direction * index for index in range(length))
    highs = tuple(value + 1.0 for value in closes)
    lows = tuple(value - 1.0 for value in closes)
    return highs, lows, closes


def test_constructor_metadata_parameters_and_repr() -> None:
    """ADX exposes metadata, its period, alias, and validation behavior."""
    indicator = AverageDirectionalIndex()
    assert indicator.period == 14
    assert indicator.required_bars == 27
    assert indicator.metadata.name == "adx"
    assert "AverageDirectionalIndex" in repr(indicator)
    assert ADX is AverageDirectionalIndex
    with pytest.raises(ValueError, match="positive integer"):
        ADX(0)


def test_manual_formula_and_reference_dataset_validation() -> None:
    """ADX follows Wilder's directional movement formula on a known uptrend."""
    highs = (30.0, 32.0, 33.0, 34.0, 35.0)
    lows = (28.0, 29.0, 30.0, 31.0, 32.0)
    closes = (29.0, 31.0, 32.0, 33.0, 34.0)
    result = ADX(period=2).calculate(highs, lows, closes)

    assert _series(result.positive_di) == pytest.approx(
        (36.3636363636, 34.7826086957, 34.0425531915)
    )
    assert _series(result.negative_di) == pytest.approx((0.0, 0.0, 0.0))
    assert _series(result.dx) == pytest.approx((100.0, 100.0, 100.0))
    assert _series(result.adx) == pytest.approx((100.0, 100.0, 100.0))


@pytest.mark.parametrize(
    "highs,lows,closes",
    [
        ((5.0,) * 7, (5.0,) * 7, (5.0,) * 7),
        _market(7, direction=1.0),
        _market(7, direction=-1.0),
        (
            (11.0, 13.0, 12.0, 14.0, 12.0, 15.0, 13.0),
            (9.0, 10.0, 9.0, 11.0, 9.0, 12.0, 10.0),
            (10.0, 12.0, 10.0, 13.0, 10.0, 14.0, 11.0),
        ),
    ],
)
def test_market_shapes_batch_streaming_and_consistency(
    highs: tuple[float, ...],
    lows: tuple[float, ...],
    closes: tuple[float, ...],
) -> None:
    """Constant, trending, and ranging markets agree in both execution modes."""
    batch = ADX(period=3)(highs, lows, closes)
    stream_indicator = ADX(period=3)
    for index, bar in enumerate(zip(highs, lows, closes, strict=True)):
        if index < stream_indicator.required_bars - 1:
            with pytest.raises(NotEnoughBarsError):
                stream_indicator.update_bar(*bar)
        else:
            stream = stream_indicator.update_bar(*bar)

    assert stream.adx == pytest.approx(_series(batch.adx)[-1])
    assert stream.positive_di == pytest.approx(_series(batch.positive_di)[-1])
    assert stream.negative_di == pytest.approx(_series(batch.negative_di)[-1])
    assert stream.dx == pytest.approx(_series(batch.dx)[-1])
    if len(set(closes)) == 1:
        assert stream.adx == pytest.approx(0.0)


def test_cache_call_reset_close_and_cache_disabled() -> None:
    """ADX honors cache policy and clears composed state in lifecycle calls."""
    highs, lows, closes = _market(5)
    indicator = ADX(period=3)
    first = indicator(highs, lows, closes)
    assert indicator.calculate(highs, lows, closes) is first
    assert indicator.cache.count == 1
    indicator.reset()
    assert indicator.stream_adx is None
    assert indicator.cache.count == 0
    indicator.close()
    assert not indicator.is_initialized

    uncached = ADX(period=3, config=IndicatorConfig(cache_enabled=False))
    uncached.calculate(highs, lows, closes)
    assert uncached.cache.count == 0


def test_invalid_insufficient_and_large_numerically_stable_inputs() -> None:
    """ADX rejects malformed inputs and remains finite for a large market series."""
    indicator = ADX(period=3)
    with pytest.raises(NotEnoughBarsError):
        indicator.calculate((1.0, 2.0), (0.0, 1.0), (0.5, 1.5))
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate((2.0,) * 5, (3.0,) * 5, (2.0,) * 5)
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate((2.0,) * 5, (1.0,) * 4, (1.5,) * 5)

    closes = tuple(100.0 + (index % 23) * 0.1 for index in range(20_000))
    highs = tuple(value + 0.4 for value in closes)
    lows = tuple(value - 0.4 for value in closes)
    result: ADXResult = ADX().calculate(highs, lows, closes)
    assert len(_series(result.adx)) == len(closes) - 27 + 1
    assert all(isfinite(value) for value in _series(result.adx))
