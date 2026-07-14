"""Tests for the Keltner Channel indicator."""

from __future__ import annotations

import math

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.volatility.keltner import KC, KeltnerChannel, KeltnerChannelResult


def _market(
    *closes: float,
) -> tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]]:
    """Return aligned constant-range high, low, and close sequences."""
    return (
        tuple(close + 1.0 for close in closes),
        tuple(close - 1.0 for close in closes),
        tuple(closes),
    )


def test_constructor_metadata_and_parameter_validation() -> None:
    """Keltner exposes volatility metadata and validates its parameters."""
    indicator = KeltnerChannel(ema_period=3, atr_period=2, multiplier=1.5)

    assert indicator.period == 3
    assert indicator.metadata.category is IndicatorCategory.VOLATILITY
    assert indicator.ema_period == 3
    assert indicator.atr_period == 2
    assert indicator.multiplier == pytest.approx(1.5)
    with pytest.raises(ValueError):
        KeltnerChannel(multiplier=0.0)
    with pytest.raises(ValueError):
        KeltnerChannel(ema_period=0)


def test_manual_formula_and_constant_market_data() -> None:
    """A constant two-point range has constant ATR offsets around EMA close."""
    highs, lows, closes = _market(10.0, 10.0, 10.0)
    result = KeltnerChannel(ema_period=2, atr_period=2).calculate(highs, lows, closes)

    assert isinstance(result, KeltnerChannelResult)
    assert result.middle_band == pytest.approx((10.0, 10.0))
    assert result.upper_band == pytest.approx((14.0, 14.0))
    assert result.lower_band == pytest.approx((6.0, 6.0))
    assert result.channel_width == pytest.approx((8.0, 8.0))


@pytest.mark.parametrize("closes", [(1.0, 2.0, 3.0, 4.0), (4.0, 3.0, 2.0, 1.0)])
def test_batch_calculation_handles_trending_markets(closes: tuple[float, ...]) -> None:
    """Increasing and decreasing markets yield finite aligned channel series."""
    result = KeltnerChannel(ema_period=3, atr_period=2).calculate(*_market(*closes))

    assert isinstance(result.middle_band, tuple)
    assert len(result.middle_band) == 2
    assert all(math.isfinite(value) for value in result.channel_width)


def test_streaming_matches_batch_and_uses_composed_components() -> None:
    """Streaming EMA and ATR composition matches the final batch channel."""
    highs, lows, closes = _market(1.0, 2.0, 3.0, 4.0)
    batch = KeltnerChannel(ema_period=3, atr_period=2).calculate(highs, lows, closes)
    indicator = KeltnerChannel(ema_period=3, atr_period=2)

    for values in zip(highs[:2], lows[:2], closes[:2], strict=True):
        with pytest.raises(NotEnoughBarsError):
            indicator.update_bar(*values)
    indicator.update_bar(highs[2], lows[2], closes[2])
    streamed = indicator.update_bar(highs[3], lows[3], closes[3])

    assert streamed.middle_band == pytest.approx(batch.middle_band[-1])
    assert streamed.upper_band == pytest.approx(batch.upper_band[-1])
    assert streamed.lower_band == pytest.approx(batch.lower_band[-1])
    assert streamed.channel_width == pytest.approx(batch.channel_width[-1])


def test_cache_reset_close_call_and_repr() -> None:
    """Keltner supports cache lifecycle, close, callable, and representation APIs."""
    highs, lows, closes = _market(1.0, 2.0, 3.0)
    indicator = KC(ema_period=2, atr_period=2)
    first = indicator(highs, lows, closes)
    second = indicator.calculate(highs, lows, closes)

    assert second is first
    assert "KeltnerChannel(name='kc'" in repr(indicator)
    indicator.reset()
    assert indicator.cache.count == 0
    assert indicator.stream_channel is None
    indicator.close()
    assert indicator.is_initialized is False


def test_cache_disabled_large_data_and_invalid_inputs() -> None:
    """Disabled cache, large inputs, and invalid inputs follow the contract."""
    highs, lows, closes = _market(*(float(index) for index in range(1, 1_001)))
    uncached = KeltnerChannel(
        ema_period=20,
        atr_period=14,
        config=IndicatorConfig(cache_enabled=False),
    )
    first = uncached.calculate(highs, lows, closes)
    second = uncached.calculate(highs, lows, closes)

    assert first is not second
    assert uncached.cache.count == 0
    assert len(first.middle_band) == 981
    assert all(math.isfinite(value) for value in first.channel_width)
    with pytest.raises(InvalidPriceSeriesError):
        uncached.calculate((1.0,), (0.0, 0.0), (0.5,))
    with pytest.raises(NotEnoughBarsError):
        uncached.calculate((1.0,), (0.0,), (0.5,))
