"""Tests for the Bollinger Bands volatility indicator."""

from __future__ import annotations

import math

import pytest

from src.indicators.exceptions import NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.volatility.bollinger import BB, BollingerBands, BollingerBandsResult


def _bars(*closes: float) -> tuple[tuple[float, float, float], ...]:
    """Create valid OHLC bars whose close prices are supplied values."""
    return tuple((close + 1.0, close - 1.0, close) for close in closes)


def test_constructor_exposes_volatility_metadata_and_multiplier() -> None:
    """Bands use standard volatility metadata and a two-deviation default."""
    indicator = BollingerBands()

    assert indicator.period == 20
    assert indicator.standard_deviations == pytest.approx(2.0)
    assert indicator.metadata.category is IndicatorCategory.VOLATILITY
    assert indicator.metadata.is_overlay is True


def test_batch_calculation_exposes_all_band_series() -> None:
    """Batch calculation returns middle, bands, width, and percent B series."""
    result = BollingerBands(period=3).calculate(_bars(1.0, 2.0, 3.0, 4.0))
    deviation = math.sqrt(2.0 / 3.0)

    assert isinstance(result, BollingerBandsResult)
    assert result.middle_band == pytest.approx((2.0, 3.0))
    assert result.upper_band == pytest.approx(
        (2.0 + 2.0 * deviation, 3.0 + 2.0 * deviation)
    )
    assert result.lower_band == pytest.approx(
        (2.0 - 2.0 * deviation, 3.0 - 2.0 * deviation)
    )
    assert result.band_width == pytest.approx((4.0 * deviation, 4.0 * deviation))
    assert result.percent_b == pytest.approx((0.8061862178, 0.8061862178))


def test_streaming_calculation_matches_the_last_batch_values() -> None:
    """Streaming rolling moments match the final batch band values."""
    bars = _bars(1.0, 2.0, 3.0, 4.0)
    batch = BollingerBands(period=3).calculate(bars)
    indicator = BollingerBands(period=3)

    for bar in bars[:2]:
        with pytest.raises(NotEnoughBarsError):
            indicator.update_bar(*bar)
    indicator.update_bar(*bars[2])
    streamed = indicator.update_bar(*bars[3])

    assert streamed.middle_band == pytest.approx(3.0)
    assert streamed.upper_band == pytest.approx(batch.upper_band[-1])
    assert streamed.lower_band == pytest.approx(batch.lower_band[-1])
    assert streamed.band_width == pytest.approx(batch.band_width[-1])
    assert streamed.percent_b == pytest.approx(batch.percent_b[-1])


def test_cache_and_reset_follow_the_shared_lifecycle() -> None:
    """Batch cache entries and composed SMA state reset together."""
    bars = _bars(1.0, 2.0, 3.0)
    indicator = BollingerBands(period=3)

    first = indicator.calculate(bars)
    second = indicator.calculate(bars)
    with pytest.raises(NotEnoughBarsError):
        indicator.update_bar(*bars[0])
    with pytest.raises(NotEnoughBarsError):
        indicator.update_bar(*bars[1])
    indicator.update_bar(*bars[2])
    indicator.reset()

    assert second is first
    assert indicator.cache.count == 0
    assert indicator.stream_bars == ()
    assert indicator.stream_bands is None


@pytest.mark.parametrize("multiplier", [-1.0, float("inf"), float("nan")])
def test_constructor_rejects_invalid_standard_deviation_multiplier(
    multiplier: float,
) -> None:
    """Band multipliers must be finite and non-negative."""
    with pytest.raises(ValueError, match="standard_deviations"):
        BollingerBands(standard_deviations=multiplier)


def test_alias_and_call_are_available() -> None:
    """The BB alias supports the standard callable indicator interface."""
    result = BB(period=2)(_bars(1.0, 3.0))

    assert isinstance(result, BollingerBandsResult)
    assert result.middle_band == pytest.approx((2.0,))
