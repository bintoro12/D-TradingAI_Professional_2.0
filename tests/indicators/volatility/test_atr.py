"""Tests for the Average True Range indicator."""

from __future__ import annotations

import pytest

from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.result import IndicatorResult
from src.indicators.volatility.atr import ATR, AverageTrueRange


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the immutable numeric series from a batch ATR result."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_exposes_volatility_metadata() -> None:
    """ATR initializes with the standard period and volatility metadata."""
    indicator = AverageTrueRange()

    assert indicator.period == 14
    assert indicator.required_bars == 14
    assert indicator.metadata.name == "atr"
    assert indicator.metadata.category is IndicatorCategory.VOLATILITY
    assert indicator.stream_atr is None


def test_batch_calculation_uses_true_range_then_wilder_smoothing() -> None:
    """ATR composes true range with the existing Wilder RMA formula."""
    bars = (
        (10.0, 8.0, 9.0),
        (12.0, 9.0, 11.0),
        (13.0, 10.0, 12.0),
        (15.0, 11.0, 14.0),
    )

    result = AverageTrueRange(period=3).calculate(bars)

    assert _series(result) == pytest.approx((8.0 / 3.0, 28.0 / 9.0))
    assert result.bars_processed == 4


def test_streaming_calculation_matches_the_batch_result() -> None:
    """Streaming true ranges share the final batch ATR value."""
    bars = (
        (10.0, 8.0, 9.0),
        (12.0, 9.0, 11.0),
        (13.0, 10.0, 12.0),
        (15.0, 11.0, 14.0),
    )
    batch = AverageTrueRange(period=3).calculate(bars)
    indicator = AverageTrueRange(period=3)

    for high, low, close in bars[:2]:
        with pytest.raises(NotEnoughBarsError):
            indicator.update_bar(high, low, close)
    indicator.update_bar(*bars[2])
    streamed = indicator.update_bar(*bars[-1])

    assert streamed.values == pytest.approx(_series(batch)[-1])
    assert indicator.stream_atr == pytest.approx(_series(batch)[-1])


def test_cache_and_reset_follow_the_indicator_lifecycle() -> None:
    """ATR reuses batch cache entries and resets its composed state."""
    bars = ((10.0, 8.0, 9.0), (12.0, 9.0, 11.0), (13.0, 10.0, 12.0))
    indicator = AverageTrueRange(period=3)

    first = indicator.calculate(bars)
    second = indicator.calculate(bars)
    for bar in bars:
        try:
            indicator.update_bar(*bar)
        except NotEnoughBarsError:
            pass
    indicator.reset()

    assert second is first
    assert indicator.cache.count == 0
    assert indicator.stream_bars == ()
    assert indicator.stream_atr is None


@pytest.mark.parametrize(
    "bars",
    [
        ((10.0, 11.0, 10.0),),
        ((10.0, 8.0, 11.0),),
        ((10.0, 8.0, float("nan")),),
    ],
)
def test_invalid_ohlc_bars_are_rejected(
    bars: tuple[tuple[float, float, float], ...],
) -> None:
    """ATR rejects inconsistent and non-finite OHLC values."""
    with pytest.raises(InvalidPriceSeriesError):
        AverageTrueRange(period=1).calculate(bars)


def test_alias_and_call_are_available() -> None:
    """The ATR alias supports the normal callable indicator interface."""
    indicator = ATR(period=2)

    result = indicator(((10.0, 8.0, 9.0), (12.0, 9.0, 11.0)))

    assert isinstance(indicator, AverageTrueRange)
    assert _series(result) == pytest.approx((2.5,))
