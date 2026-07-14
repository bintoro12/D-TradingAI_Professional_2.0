"""Tests for the volume-weighted moving-average indicator."""

from __future__ import annotations

import pytest

from src.indicators.config import IndicatorConfig
from src.indicators.exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from src.indicators.metadata import IndicatorCategory
from src.indicators.moving_average.vwma import VWMA, VolumeWeightedMovingAverage
from src.indicators.result import IndicatorResult


def _series(result: IndicatorResult) -> tuple[float, ...]:
    """Return the immutable numeric series from a batch VWMA result."""
    assert isinstance(result.values, tuple)
    return result.values


def test_constructor_exposes_volume_metadata_and_default_period() -> None:
    """VWMA initializes with conventional volume-overlay metadata."""
    indicator = VolumeWeightedMovingAverage()

    assert indicator.period == 14
    assert indicator.metadata.name == "vwma"
    assert indicator.metadata.category is IndicatorCategory.VOLUME
    assert indicator.metadata.is_overlay is True
    assert indicator.stream_vwma is None


def test_batch_calculation_uses_price_times_volume_over_total_volume() -> None:
    """VWMA follows its documented weighted-average formula per window."""
    result = VolumeWeightedMovingAverage(period=3).calculate(
        (10.0, 20.0, 30.0, 40.0),
        (1.0, 2.0, 3.0, 4.0),
    )

    assert _series(result) == pytest.approx((140.0 / 6.0, 290.0 / 9.0))
    assert result.bars_processed == 4


def test_streaming_calculation_uses_rolling_sums_after_warmup() -> None:
    """Streaming VWMA produces the same rolling values in constant time."""
    indicator = VolumeWeightedMovingAverage(period=3)

    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(10.0, 1.0)
    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(20.0, 2.0)

    seeded = indicator.update_price(30.0, 3.0)
    rolled = indicator.update_price(40.0, 4.0)

    assert seeded.values == pytest.approx(140.0 / 6.0)
    assert rolled.values == pytest.approx(290.0 / 9.0)
    assert indicator.stream_vwma == pytest.approx(290.0 / 9.0)


def test_batch_and_streaming_final_values_match() -> None:
    """The batch and streaming implementations share one numerical result."""
    prices = (10.0, 20.0, 30.0, 40.0, 50.0)
    volumes = (1.0, 5.0, 2.0, 4.0, 3.0)
    batch = VolumeWeightedMovingAverage(period=3).calculate(prices, volumes)
    streaming = VolumeWeightedMovingAverage(period=3)

    for price, volume in zip(prices, volumes, strict=True):
        try:
            streaming.update_price(price, volume)
        except NotEnoughBarsError:
            pass

    assert streaming.stream_vwma == pytest.approx(_series(batch)[-1])


def test_cache_and_reset_follow_the_base_indicator_lifecycle() -> None:
    """Batch caching and reset use the inherited indicator lifecycle."""
    indicator = VolumeWeightedMovingAverage(period=2)
    prices = (10.0, 20.0)
    volumes = (2.0, 3.0)

    first = indicator.calculate(prices, volumes)
    second = indicator.calculate(prices, volumes)
    with pytest.raises(NotEnoughBarsError):
        indicator.update_price(10.0, 2.0)
    indicator.update_price(20.0, 3.0)
    indicator.reset()

    assert second is first
    assert indicator.cache.count == 0
    assert indicator.stream_values == ()
    assert indicator.stream_volumes == ()
    assert indicator.stream_vwma is None


def test_cache_can_be_disabled() -> None:
    """Disabled cache returns fresh VWMA result objects without stored entries."""
    indicator = VolumeWeightedMovingAverage(
        period=2,
        config=IndicatorConfig(cache_enabled=False),
    )

    first = indicator.calculate((10.0, 20.0), (1.0, 2.0))
    second = indicator.calculate((10.0, 20.0), (1.0, 2.0))

    assert second is not first
    assert indicator.cache.count == 0


@pytest.mark.parametrize(
    ("prices", "volumes"),
    [
        ((10.0, 20.0), (1.0,)),
        ((10.0, 20.0), (0.0, 0.0)),
        ((10.0, 20.0), (1.0, -1.0)),
    ],
)
def test_batch_rejects_invalid_volume_data(
    prices: tuple[float, ...],
    volumes: tuple[float, ...],
) -> None:
    """VWMA rejects unaligned, zero-total, and negative volume inputs."""
    with pytest.raises(InvalidPriceSeriesError):
        VolumeWeightedMovingAverage(period=2).calculate(prices, volumes)


def test_alias_and_call_support_parallel_inputs() -> None:
    """The public alias and callable interface preserve the batch contract."""
    indicator = VWMA(period=2)

    result = indicator((10.0, 20.0), (1.0, 3.0))

    assert isinstance(indicator, VolumeWeightedMovingAverage)
    assert _series(result) == pytest.approx((17.5,))
