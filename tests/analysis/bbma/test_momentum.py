"""Tests for the independent BBMA Momentum detector."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from src.analysis.bbma.detectors.momentum import (
    Direction,
    MomentumContext,
    MomentumDetector,
    MomentumDetectorConfig,
    MomentumSignal,
    SignalState,
)
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


def _bands(middle: float = 100.0) -> BollingerBandsResult:
    """Build a completed band result without calculating an indicator."""
    return BollingerBandsResult(
        values=middle,
        middle_band=middle,
        upper_band=middle + 10.0,
        lower_band=middle - 10.0,
        band_width=20.0,
        percent_b=0.5,
        bars_processed=20,
    )


def _context(momentum: float, ema: float = 101.0) -> MomentumContext:
    """Build a context from completed indicator results only."""
    return MomentumContext(
        momentum=IndicatorResult(values=momentum),
        bollinger_bands=_bands(),
        ema=IndicatorResult(values=ema),
    )


def test_construction_configuration_and_repr() -> None:
    """Detector configuration is validated, exposed, and immutable."""
    config = MomentumDetectorConfig("momentum-v1", 2.0, 3.0)
    detector = MomentumDetector(config)
    assert detector.config is config
    assert "momentum-v1" in repr(detector)
    with pytest.raises(ValueError, match="blank"):
        MomentumDetectorConfig("", 1.0, 1.0)
    with pytest.raises(ValueError, match="non-negative"):
        MomentumDetectorConfig("momentum-v1", -1.0, 1.0)


def test_bullish_and_bearish_signals() -> None:
    """Configured thresholds and EMA confirmation produce both directions."""
    detector = MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0))
    bullish = detector.detect(_context(2.5, ema=101.0))
    bearish = detector.detect(_context(-2.5, ema=99.0))
    assert (bullish.state, bullish.direction) == (SignalState.DETECTED, Direction.BUY)
    assert (bearish.state, bearish.direction) == (SignalState.DETECTED, Direction.SELL)
    assert bullish.evidence_ids == (
        "momentum.values",
        "bollinger_bands.middle_band",
        "ema.values",
    )


@pytest.mark.parametrize(
    ("momentum", "ema", "direction"),
    [(2.0, 100.0, Direction.BUY), (-2.0, 100.0, Direction.SELL)],
)
def test_exact_threshold_and_ema_boundaries(
    momentum: float,
    ema: float,
    direction: Direction,
) -> None:
    """Threshold and EMA equality are inclusive, deterministic boundaries."""
    detector = MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0))
    signal = detector.detect(_context(momentum, ema))
    assert signal.state is SignalState.DETECTED
    assert signal.direction is direction


def test_neutral_and_ema_confirmation_failure() -> None:
    """Sub-threshold or unconfirmed inputs return neutral no-signal outcomes."""
    detector = MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0))
    assert detector.detect(_context(1.0)).state is SignalState.NOT_DETECTED
    unconfirmed = detector.detect(_context(3.0, ema=99.0))
    assert unconfirmed.state is SignalState.NOT_DETECTED
    assert unconfirmed.direction is Direction.NEUTRAL
    assert unconfirmed.reasons == ("NO_MOMENTUM",)


@pytest.mark.parametrize(
    "context,reason",
    [
        (
            MomentumContext(None, _bands(), IndicatorResult(values=101.0)),
            "MISSING_OR_INVALID_MOMENTUM_RESULT",
        ),
        (
            MomentumContext(
                IndicatorResult(values=2.0),
                None,
                IndicatorResult(values=101.0),
            ),
            "MISSING_OR_INVALID_BOLLINGER_RESULT",
        ),
        (
            MomentumContext(IndicatorResult(values=2.0), _bands(), None),
            "MISSING_OR_INVALID_EMA_RESULT",
        ),
        (
            MomentumContext(
                IndicatorResult(values=float("nan")),
                _bands(),
                IndicatorResult(values=101.0),
            ),
            "MISSING_OR_INVALID_MOMENTUM_RESULT",
        ),
    ],
)
def test_missing_and_invalid_indicator_inputs(
    context: MomentumContext,
    reason: str,
) -> None:
    """Missing or invalid completed results yield deterministic unavailable signals."""
    signal = MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0)).detect(
        context
    )
    assert signal.state is SignalState.UNAVAILABLE
    assert signal.direction is Direction.NEUTRAL
    assert signal.reasons == (reason,)


def test_repeatability_immutability_and_serialization() -> None:
    """Signals are immutable and preserve their stable payload round trip."""
    detector = MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0))
    first = detector.detect(_context(3.0))
    second = detector.detect(_context(3.0))
    assert first == second
    assert MomentumSignal.from_dict(first.to_dict()) == first
    with pytest.raises(FrozenInstanceError):
        first.direction = Direction.SELL  # type: ignore[misc]


def test_has_no_indicator_or_detector_dependencies() -> None:
    """Implementation imports results only and contains no computation calls."""
    source = Path("src/analysis/bbma/detectors/momentum.py").read_text(encoding="utf-8")
    assert "calculate(" not in source
    assert "ExtremeDetector" not in source
    assert "MHVDetector" not in source
    assert "ReentryDetector" not in source
