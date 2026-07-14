"""Tests for the independent BBMA Extreme detector."""

from __future__ import annotations

import pytest

from src.analysis.bbma.detectors.extreme import (
    Direction,
    ExtremeContext,
    ExtremeDetector,
    ExtremeDetectorConfig,
    ExtremeSignal,
    SignalState,
)
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


def _bands(lower: float = 90.0, upper: float = 110.0) -> BollingerBandsResult:
    """Build a completed scalar band result without calculating an indicator."""
    return BollingerBandsResult(
        values=100.0,
        middle_band=100.0,
        upper_band=upper,
        lower_band=lower,
        band_width=upper - lower,
        percent_b=0.5,
        bars_processed=20,
    )


def test_constructor_configuration_and_representation() -> None:
    """Extreme detector retains immutable, validated configuration."""
    config = ExtremeDetectorConfig("extreme-v1", band_tolerance=0.5)
    detector = ExtremeDetector(config)
    assert detector.config is config
    assert "extreme-v1" in repr(detector)
    with pytest.raises(ValueError, match="blank"):
        ExtremeDetectorConfig(" ")
    with pytest.raises(ValueError, match="non-negative"):
        ExtremeDetectorConfig("extreme-v1", band_tolerance=-0.1)


@pytest.mark.parametrize(
    ("reference", "expected"),
    [(90.0, Direction.BUY), (110.0, Direction.SELL)],
)
def test_detects_outer_band_boundaries(reference: float, expected: Direction) -> None:
    """Inclusive configured outer-band boundaries produce an Extreme signal."""
    detector = ExtremeDetector(ExtremeDetectorConfig("extreme-v1"))
    signal = detector.detect(ExtremeContext(reference, _bands()))
    assert signal.state is SignalState.DETECTED
    assert signal.direction is expected
    assert signal.reasons == ("EXTREME_DETECTED",)
    assert signal.evidence_ids == (
        "context.reference_value",
        "bollinger_bands.lower_band",
        "bollinger_bands.upper_band",
    )


def test_ema_confirmation_and_not_detected_behavior() -> None:
    """Configured EMA confirmation consumes a result and rejects failed candidates."""
    detector = ExtremeDetector(
        ExtremeDetectorConfig("extreme-v1", require_ema_confirmation=True)
    )
    confirmed = detector.detect(
        ExtremeContext(90.0, _bands(), IndicatorResult(values=95.0))
    )
    rejected = detector.detect(
        ExtremeContext(90.0, _bands(), IndicatorResult(values=80.0))
    )
    assert confirmed.direction is Direction.BUY
    assert confirmed.evidence_ids[-1] == "ema.values"
    assert rejected.state is SignalState.NOT_DETECTED
    assert rejected.direction is Direction.NEUTRAL


@pytest.mark.parametrize(
    "context,reason",
    [
        (ExtremeContext(100.0, None), "MISSING_BOLLINGER_BANDS"),
        (
            ExtremeContext(100.0, _bands(), None),
            "MISSING_EMA",
        ),
        (ExtremeContext(100.0, _bands(110.0, 90.0)), "INVALID_BOLLINGER_BAND_ORDER"),
        (
            ExtremeContext(100.0, _bands(), IndicatorResult(values=())),
            "UNAVAILABLE_EMA_VALUE",
        ),
    ],
)
def test_unavailable_inputs_do_not_trigger_calculation(
    context: ExtremeContext,
    reason: str,
) -> None:
    """Unavailable completed inputs return structured signals without fallback work."""
    detector = ExtremeDetector(
        ExtremeDetectorConfig("extreme-v1", require_ema_confirmation=True)
    )
    signal = detector.detect(context)
    assert signal.state is SignalState.UNAVAILABLE
    assert signal.direction is Direction.NEUTRAL
    assert signal.reasons == (reason,)


def test_tolerance_conflict_and_result_invariants() -> None:
    """Tolerance is deterministic and invalid result-state combinations are rejected."""
    detector = ExtremeDetector(ExtremeDetectorConfig("extreme-v1", band_tolerance=0.5))
    assert detector.detect(ExtremeContext(89.5, _bands())).direction is Direction.BUY
    conflict = detector.detect(ExtremeContext(100.0, _bands(100.0, 100.0)))
    assert conflict.state is SignalState.UNAVAILABLE
    assert conflict.reasons == ("DIRECTION_CONFLICT",)
    with pytest.raises(ValueError, match="non-neutral"):
        ExtremeSignal(
            SignalState.DETECTED,
            Direction.NEUTRAL,
            ("extreme-v1",),
            (),
        )


def test_tuple_indicator_outputs_are_consumed_without_mutation() -> None:
    """The detector reads the latest values and leaves inputs unchanged."""
    bands = BollingerBandsResult(
        values=(100.0, 100.0),
        middle_band=(100.0, 100.0),
        upper_band=(109.0, 110.0),
        lower_band=(91.0, 90.0),
        band_width=(18.0, 20.0),
        percent_b=(0.5, 0.5),
        bars_processed=21,
    )
    context = ExtremeContext(90.0, bands, IndicatorResult(values=(96.0, 95.0)))
    signal = ExtremeDetector(
        ExtremeDetectorConfig("extreme-v1", require_ema_confirmation=True)
    ).detect(context)
    assert signal.direction is Direction.BUY
    assert context.bollinger_bands is bands
