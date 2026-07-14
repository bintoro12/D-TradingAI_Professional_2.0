"""Tests for the Donchian Channel indicator."""

from __future__ import annotations

import math

import pytest

from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.result import IndicatorResult
from src.indicators.volatility.donchian import (
    DC,
    DonchianChannel,
    DonchianChannelResult,
)


def _bars(
    *values: tuple[float, float, float],
) -> tuple[tuple[float, float, float], ...]:
    """Return immutable validated-shape OHLC bars."""
    return tuple(values)


def _result(result: IndicatorResult) -> DonchianChannelResult:
    """Narrow an indicator result to the Donchian result contract."""
    assert isinstance(result, DonchianChannelResult)
    return result


def test_constructor_metadata_and_validation() -> None:
    """Donchian exposes volatility metadata and rejects invalid periods."""
    indicator = DonchianChannel(period=3)

    assert indicator.metadata.category is IndicatorCategory.VOLATILITY
    assert indicator.period == 3
    with pytest.raises(ValueError):
        DonchianChannel(period=0)


def test_batch_manual_formula_and_constant_market() -> None:
    """Batch channels use rolling highest highs and lowest lows."""
    result = _result(
        DonchianChannel(period=3).calculate(
            _bars((5.0, 1.0, 3.0), (6.0, 2.0, 4.0), (7.0, 3.0, 5.0), (4.0, 2.0, 3.0))
        )
    )

    assert result.upper_channel == pytest.approx((7.0, 7.0))
    assert result.lower_channel == pytest.approx((1.0, 2.0))
    assert result.middle_channel == pytest.approx((4.0, 4.5))
    assert result.channel_width == pytest.approx((6.0, 5.0))


def test_constant_market_has_zero_width_channel() -> None:
    """A constant market produces identical upper and lower channels."""
    bars = _bars((5.0, 5.0, 5.0), (5.0, 5.0, 5.0), (5.0, 5.0, 5.0))
    result = _result(DonchianChannel(period=3).calculate(bars))

    assert result.channel_width == pytest.approx((0.0,))


def test_streaming_matches_batch_and_supports_lifecycle() -> None:
    """Monotonic streaming extrema match batch values and reset correctly."""
    bars = _bars((5.0, 1.0, 3.0), (6.0, 2.0, 4.0), (7.0, 3.0, 5.0), (4.0, 2.0, 3.0))
    batch = _result(DonchianChannel(period=3).calculate(bars))
    indicator = DC(period=3)

    for bar in bars[:2]:
        with pytest.raises(NotEnoughBarsError):
            indicator.update_bar(*bar)
    indicator.update_bar(*bars[2])
    streamed = indicator.update_bar(*bars[3])

    assert streamed.upper_channel == pytest.approx(batch.upper_channel[-1])
    assert streamed.lower_channel == pytest.approx(batch.lower_channel[-1])
    assert "DonchianChannel(name='dc'" in repr(indicator)
    indicator.reset()
    assert indicator.stream_channel is None
    indicator.close()
    assert indicator.is_initialized is False


def test_cache_call_large_data_and_invalid_inputs() -> None:
    """Cache, callable, large-data, and validation paths follow the contract."""
    bars = _bars((5.0, 1.0, 3.0), (6.0, 2.0, 4.0), (7.0, 3.0, 5.0))
    indicator = DonchianChannel(period=3)
    first = indicator(bars)
    second = indicator.calculate(bars)
    large = _result(
        DonchianChannel(period=20).calculate(
            tuple(
                (float(index + 1), float(index), float(index + 0.5))
                for index in range(10_000)
            )
        )
    )

    assert second is first
    assert len(large.middle_channel) == 9_981
    assert all(math.isfinite(value) for value in large.channel_width)
    with pytest.raises(NotEnoughBarsError):
        indicator.calculate(_bars((5.0, 1.0, 3.0)))
    with pytest.raises(InvalidPriceSeriesError):
        indicator.calculate(
            _bars((1.0, 2.0, 1.5), (3.0, 1.0, 2.0), (4.0, 2.0, float("nan")))
        )
