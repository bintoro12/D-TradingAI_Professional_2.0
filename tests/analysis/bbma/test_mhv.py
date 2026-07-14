"""Tests for the independent BBMA MHV detector."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from src.analysis.bbma.detectors.mhv import (
    MHVContext,
    MHVDetector,
    MHVDetectorConfig,
    MHVSignal,
)
from src.analysis.bbma.detectors.momentum import Direction, SignalState
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


def _bands(
    lower: float = 90.0,
    middle: float = 100.0,
    upper: float = 110.0,
) -> BollingerBandsResult:
    """Build a completed band result without calculating an indicator."""
    return BollingerBandsResult(
        values=middle,
        lower_band=lower,
        middle_band=middle,
        upper_band=upper,
        band_width=upper - lower,
        percent_b=0.5,
        bars_processed=20,
    )


def _config(**changes: object) -> MHVDetectorConfig:
    """Build an enabled, approved test configuration."""
    values: dict[str, object] = {
        "rule_set_id": "mhv-v1",
        "enabled": True,
        "semantics_approved": True,
        "minimum_wick_ratio": 0.25,
        "maximum_body_ratio": 0.5,
    }
    values.update(changes)
    return MHVDetectorConfig(**values)  # type: ignore[arg-type]


def test_configuration_is_validated_immutable_and_represented() -> None:
    """Configuration follows existing detector validation and immutability."""
    config = _config()
    detector = MHVDetector(config)
    assert detector.config is config
    assert "mhv-v1" in repr(detector)
    with pytest.raises(ValueError, match="blank"):
        MHVDetectorConfig(" ")
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        _config(minimum_wick_ratio=float("inf"))
    with pytest.raises(ValueError, match="must not exceed"):
        _config(doji_ratio=0.6, maximum_body_ratio=0.5)
    with pytest.raises(FrozenInstanceError):
        config.enabled = False  # type: ignore[misc]


@pytest.mark.parametrize(
    ("context", "direction"),
    [
        (MHVContext(96.0, 104.0, 88.0, 102.0, _bands()), Direction.BUY),
        (MHVContext(104.0, 112.0, 96.0, 98.0, _bands()), Direction.SELL),
    ],
)
def test_detects_approved_bullish_and_bearish_fixtures(
    context: MHVContext,
    direction: Direction,
) -> None:
    """Approved outer-band rejection fixtures produce symmetric directions."""
    signal = MHVDetector(_config()).detect(context)
    assert signal.state is SignalState.DETECTED
    assert signal.direction is direction
    assert signal.reasons == ("MHV_DETECTED",)
    assert signal.evidence_ids == (
        "candle.open",
        "candle.high",
        "candle.low",
        "candle.close",
        "bollinger_bands.lower_band",
        "bollinger_bands.middle_band",
        "bollinger_bands.upper_band",
    )


def test_disabled_and_unapproved_semantics_are_unavailable() -> None:
    """SDS-required approval gates prevent implicit MHV semantics."""
    context = MHVContext(96.0, 104.0, 88.0, 102.0, _bands())
    disabled = MHVDetector(MHVDetectorConfig("mhv-v1")).detect(context)
    unapproved = MHVDetector(
        MHVDetectorConfig("mhv-v1", enabled=True)
    ).detect(context)
    assert disabled.reasons == ("MHV_DISABLED",)
    assert unapproved.reasons == ("MHV_SEMANTICS_UNAPPROVED",)
    assert disabled.state is unapproved.state is SignalState.UNAVAILABLE


def test_neutral_failed_predicate_and_ema_confirmation() -> None:
    """Available failed predicates and optional EMA confirmation stay neutral."""
    neutral = MHVDetector(_config()).detect(
        MHVContext(99.0, 104.0, 96.0, 101.0, _bands())
    )
    detector = MHVDetector(_config(require_ema_confirmation=True))
    rejected = detector.detect(
        MHVContext(96.0, 104.0, 88.0, 102.0, _bands(), IndicatorResult(values=103.0))
    )
    confirmed = detector.detect(
        MHVContext(96.0, 104.0, 88.0, 102.0, _bands(), IndicatorResult(values=101.0))
    )
    assert (neutral.state, neutral.direction, neutral.reasons) == (
        SignalState.NOT_DETECTED,
        Direction.NEUTRAL,
        ("NO_MHV",),
    )
    assert rejected.state is SignalState.NOT_DETECTED
    assert confirmed.direction is Direction.BUY
    assert confirmed.evidence_ids[-1] == "ema.values"


def test_inclusive_boundaries_and_direction_conflict() -> None:
    """Configured equality is inclusive and opposing matches never pick a side."""
    boundary = MHVDetector(_config(minimum_wick_ratio=0.25)).detect(
        MHVContext(94.0, 106.0, 90.0, 102.0, _bands(lower=90.0, middle=100.0))
    )
    conflict = MHVDetector(_config(minimum_wick_ratio=0.2)).detect(
        MHVContext(104.0, 115.0, 85.0, 100.0, _bands())
    )
    assert boundary.direction is Direction.BUY
    assert conflict.state is SignalState.UNAVAILABLE
    assert conflict.direction is Direction.NEUTRAL
    assert conflict.reasons == ("DIRECTION_CONFLICT",)


@pytest.mark.parametrize(
    ("context", "reason"),
    [
        (MHVContext(100.0, 100.0, 100.0, 100.0, _bands()), "ZERO_CANDLE_RANGE"),
        (
            MHVContext(100.0, float("nan"), 90.0, 100.0, _bands()),
            "INVALID_CANDLE_VALUE",
        ),
        (
            MHVContext(100.0, float("inf"), 90.0, 100.0, _bands()),
            "INVALID_CANDLE_VALUE",
        ),
        (MHVContext(100.0, 90.0, 110.0, 100.0, _bands()), "INVALID_CANDLE_RANGE"),
        (
            MHVContext(100.0, 110.0, 90.0, 111.0, _bands()),
            "INVALID_CANDLE_ORDER",
        ),
        (
            MHVContext(100.0, 110.0, 90.0, 102.0, _bands(105.0, 100.0, 95.0)),
            "INVALID_BOLLINGER_BAND_ORDER",
        ),
        (
            MHVContext(100.0, 110.0, 90.0, 102.0, None),
            "MISSING_OR_INVALID_BOLLINGER_RESULT",
        ),
    ],
)
def test_numerically_unsafe_inputs_are_unavailable(
    context: MHVContext,
    reason: str,
) -> None:
    """Malformed completed inputs return safe deterministic unavailable results."""
    signal = MHVDetector(_config()).detect(context)
    assert signal.state is SignalState.UNAVAILABLE
    assert signal.direction is Direction.NEUTRAL
    assert signal.reasons == (reason,)


def test_doji_and_large_body_are_explicit_neutral_results() -> None:
    """Doji and oversized-body candles avoid division and direction ambiguity."""
    doji = MHVDetector(_config(doji_ratio=0.05)).detect(
        MHVContext(100.0, 112.0, 88.0, 100.0, _bands())
    )
    large_body = MHVDetector(_config(maximum_body_ratio=0.3)).detect(
        MHVContext(92.0, 112.0, 88.0, 108.0, _bands())
    )
    assert doji.reasons == ("DOJI_CANDLE",)
    assert large_body.reasons == ("BODY_RATIO_EXCEEDED",)
    assert doji.state is large_body.state is SignalState.NOT_DETECTED
    assert doji.direction is large_body.direction is Direction.NEUTRAL


def test_tuple_results_no_mutation_repeatability_and_serialization() -> None:
    """Latest completed values are read without mutation and output is repeatable."""
    bands = BollingerBandsResult(
        values=(99.0, 100.0),
        lower_band=(89.0, 90.0),
        middle_band=(99.0, 100.0),
        upper_band=(109.0, 110.0),
        band_width=(20.0, 20.0),
        percent_b=(0.5, 0.5),
    )
    ema = IndicatorResult(values=(100.0, 101.0))
    context = MHVContext(96.0, 104.0, 88.0, 102.0, bands, ema)
    detector = MHVDetector(_config(require_ema_confirmation=True))
    first = detector.detect(context)
    second = detector.detect(context)
    assert first == second
    assert MHVSignal.from_dict(first.to_dict()) == first
    assert context.bollinger_bands is bands
    assert context.ema is ema
    with pytest.raises(FrozenInstanceError):
        context.close = 99.0  # type: ignore[misc]
    with pytest.raises(ValueError, match="non-neutral"):
        MHVSignal(SignalState.DETECTED, Direction.NEUTRAL, ("mhv-v1",), ())


def test_has_no_calculation_detector_or_external_dependencies() -> None:
    """The implementation respects the frozen detector dependency boundary."""
    source = Path("src/analysis/bbma/detectors/mhv.py").read_text(encoding="utf-8")
    assert "calculate(" not in source
    assert "ExtremeDetector" not in source
    assert "MomentumDetector" not in source
    assert "ReentryDetector" not in source
    for forbidden in ("filesystem", "datetime", "random", "requests", "socket"):
        assert f"import {forbidden}" not in source
