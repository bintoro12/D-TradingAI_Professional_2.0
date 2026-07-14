"""Tests for the independent BBMA Reentry detector."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from src.analysis.bbma.detectors.momentum import Direction, SignalState
from src.analysis.bbma.detectors.reentry import (
    ReentryContext,
    ReentryDetector,
    ReentryDetectorConfig,
    ReentrySignal,
)
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


def _bands(
    lower: float = 90.0,
    middle: float = 100.0,
    upper: float = 110.0,
    *,
    valid: bool = True,
) -> BollingerBandsResult:
    """Build a completed Bollinger result without calculating an indicator."""
    return BollingerBandsResult(
        values=middle,
        lower_band=lower,
        middle_band=middle,
        upper_band=upper,
        band_width=upper - lower,
        percent_b=0.5,
        is_valid=valid,
    )


def _config(**changes: object) -> ReentryDetectorConfig:
    """Build an enabled and approved Reentry configuration."""
    values: dict[str, object] = {
        "rule_set_id": "reentry-v1",
        "enabled": True,
        "semantics_approved": True,
        "maximum_context_age": 2,
        "minimum_body_ratio": 0.2,
        "doji_ratio": 0.05,
    }
    values.update(changes)
    return ReentryDetectorConfig(**values)  # type: ignore[arg-type]


def _context(
    direction: Direction = Direction.BUY,
    *,
    open_: float = 95.0,
    high: float = 101.0,
    low: float = 94.0,
    close: float = 100.0,
    bands: BollingerBandsResult | None = None,
    ema: IndicatorResult | None = None,
    state_id: str | None = "prior-1",
    age: int | None = 1,
) -> ReentryContext:
    """Build one completed Reentry context."""
    return ReentryContext(
        open_,
        high,
        low,
        close,
        _bands() if bands is None else bands,
        IndicatorResult(values=95.0) if ema is None else ema,
        direction,
        state_id,
        age,
    )


def test_configuration_validation_and_immutability() -> None:
    """Configuration follows the frozen completed-detector convention."""
    config = _config()
    assert ReentryDetector(config).config is config
    assert "reentry-v1" in repr(ReentryDetector(config))
    with pytest.raises(ValueError, match="blank"):
        ReentryDetectorConfig(" ")
    with pytest.raises(ValueError, match="non-negative"):
        _config(maximum_context_age=-1)
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        _config(minimum_body_ratio=float("inf"))
    with pytest.raises(ValueError, match="must not exceed"):
        _config(doji_ratio=0.4, minimum_body_ratio=0.2)
    with pytest.raises(FrozenInstanceError):
        config.enabled = False  # type: ignore[misc]


@pytest.mark.parametrize(
    ("context", "direction"),
    [
        (_context(), Direction.BUY),
        (
            _context(
                Direction.SELL,
                open_=105.0,
                high=106.0,
                low=99.0,
                close=100.0,
                ema=IndicatorResult(values=105.0),
            ),
            Direction.SELL,
        ),
    ],
)
def test_valid_bullish_bearish_reentry_and_symmetry(
    context: ReentryContext, direction: Direction
) -> None:
    """Approved directional fixtures detect symmetrically."""
    signal = ReentryDetector(_config()).detect(context)
    assert signal.state is SignalState.DETECTED
    assert signal.direction is direction
    assert signal.prior_state_id == "prior-1"
    assert signal.reasons == ("REENTRY_DETECTED",)


def test_neutral_touch_context_and_confirmation_failures() -> None:
    """Context, touch, and confirmation failures have distinct neutral reasons."""
    detector = ReentryDetector(_config())
    ordinary = detector.detect(_context(open_=97.0, high=100.0, low=96.0, close=99.0))
    no_confirmation = detector.detect(
        _context(open_=100.0, high=101.0, low=94.0, close=96.0)
    )
    no_context = detector.detect(
        _context(
            ema=IndicatorResult(values=105.0),
            open_=100.0,
            high=106.0,
            close=104.0,
        )
    )
    assert ordinary.reasons == ("NO_REENTRY_TOUCH",)
    assert no_confirmation.reasons == ("NO_REENTRY_CONFIRMATION",)
    assert no_context.reasons == ("NO_REENTRY_CONTEXT",)
    assert all(
        signal.state is SignalState.NOT_DETECTED
        for signal in (ordinary, no_confirmation, no_context)
    )


def test_continuation_momentum_without_retrace_is_not_reentry() -> None:
    """A directional candle entirely beyond EMA lacks the required touch."""
    signal = ReentryDetector(_config()).detect(
        _context(open_=97.0, high=105.0, low=96.0, close=104.0)
    )
    assert signal.state is SignalState.NOT_DETECTED
    assert signal.reasons == ("NO_REENTRY_TOUCH",)


def test_disabled_unapproved_missing_ambiguous_and_expired_prior_state() -> None:
    """Approval and explicit prior-state preconditions fail deterministically."""
    context = _context()
    disabled = ReentryDetector(ReentryDetectorConfig("reentry-v1")).detect(context)
    unapproved = ReentryDetector(
        ReentryDetectorConfig("reentry-v1", enabled=True)
    ).detect(context)
    missing = ReentryDetector(_config()).detect(_context(state_id=None))
    ambiguous = ReentryDetector(_config()).detect(_context(Direction.NEUTRAL))
    expired = ReentryDetector(_config(maximum_context_age=0)).detect(context)
    assert disabled.reasons == ("REENTRY_DISABLED",)
    assert unapproved.reasons == ("REENTRY_SEMANTICS_UNAPPROVED",)
    assert missing.reasons == ("MISSING_PRIOR_STATE",)
    assert ambiguous.reasons == ("DIRECTION_CONFLICT",)
    assert expired.reasons == ("PRIOR_CONTEXT_EXPIRED",)
    assert expired.state is SignalState.NOT_DETECTED


def test_exact_age_touch_body_and_band_boundaries() -> None:
    """Configured equality boundaries are inclusive and deterministic."""
    detector = ReentryDetector(
        _config(maximum_context_age=1, touch_tolerance=1.0, minimum_body_ratio=0.5)
    )
    signal = detector.detect(
        _context(open_=96.0, high=101.0, low=96.0, close=99.0, age=1)
    )
    assert signal.state is SignalState.DETECTED
    assert signal.direction is Direction.BUY


@pytest.mark.parametrize(
    ("context", "reason"),
    [
        (
            _context(open_=100.0, high=100.0, low=100.0, close=100.0),
            "ZERO_CANDLE_RANGE",
        ),
        (_context(high=float("nan")), "INVALID_CANDLE_VALUE"),
        (_context(low=float("inf")), "INVALID_CANDLE_VALUE"),
        (_context(open_=float("-inf")), "INVALID_CANDLE_VALUE"),
        (_context(high=90.0, low=100.0), "INVALID_CANDLE_RANGE"),
        (_context(close=120.0), "INVALID_CANDLE_ORDER"),
        (
            _context(bands=_bands(105.0, 100.0, 95.0)),
            "INVALID_BOLLINGER_BAND_ORDER",
        ),
        (
            _context(bands=_bands(valid=False)),
            "MISSING_OR_INVALID_BOLLINGER_RESULT",
        ),
        (
            _context(ema=IndicatorResult(values=float("nan"))),
            "MISSING_OR_INVALID_EMA_RESULT",
        ),
        (
            _context(ema=IndicatorResult(values=95.0, is_valid=False)),
            "MISSING_OR_INVALID_EMA_RESULT",
        ),
    ],
)
def test_malformed_numeric_and_indicator_inputs_are_unavailable(
    context: ReentryContext, reason: str
) -> None:
    """Unsafe completed inputs return structured unavailable signals."""
    signal = ReentryDetector(_config()).detect(context)
    assert signal.state is SignalState.UNAVAILABLE
    assert signal.direction is Direction.NEUTRAL
    assert signal.reasons == (reason,)


def test_missing_results_and_invalid_prior_age_are_unavailable() -> None:
    """Missing indicator results and malformed prior ages never infer values."""
    detector = ReentryDetector(_config())
    missing_bands = ReentryContext(
        95.0, 101.0, 94.0, 100.0, None, IndicatorResult(values=95.0),
        Direction.BUY, "prior-1", 1
    )
    missing_ema = ReentryContext(
        95.0, 101.0, 94.0, 100.0, _bands(), None,
        Direction.BUY, "prior-1", 1
    )
    invalid_age = _context(age=-1)
    assert detector.detect(missing_bands).reasons == (
        "MISSING_OR_INVALID_BOLLINGER_RESULT",
    )
    assert detector.detect(missing_ema).reasons == ("MISSING_OR_INVALID_EMA_RESULT",)
    assert detector.detect(invalid_age).reasons == ("INVALID_PRIOR_CONTEXT_AGE",)


def test_doji_conflict_signal_contract_and_serialization() -> None:
    """Doji, ambiguity, invariants, and serialization remain explicit."""
    detector = ReentryDetector(_config(doji_ratio=0.1, minimum_body_ratio=0.2))
    doji = detector.detect(_context(open_=98.0, high=101.0, low=94.0, close=98.0))
    assert doji.state is SignalState.NOT_DETECTED
    assert doji.direction is Direction.NEUTRAL
    assert doji.reasons == ("DOJI_CANDLE",)
    detected = ReentryDetector(_config()).detect(_context())
    assert ReentrySignal.from_dict(detected.to_dict()) == detected
    with pytest.raises(ValueError, match="direction"):
        ReentrySignal(
            SignalState.DETECTED, Direction.NEUTRAL, ("reentry-v1",), (),
            "prior-1"
        )


def test_repeatability_statelessness_and_input_output_immutability() -> None:
    """Repeated calls retain no state and never mutate completed inputs."""
    bands = _bands()
    ema = IndicatorResult(values=(94.0, 95.0))
    context = _context(bands=bands, ema=ema)
    detector = ReentryDetector(_config())
    first = detector.detect(context)
    second = detector.detect(context)
    assert first == second
    assert detector.__dict__ == {"_config": detector.config}
    assert context.bollinger_bands is bands
    assert context.ema is ema
    with pytest.raises(FrozenInstanceError):
        context.close = 99.0  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        first.direction = Direction.SELL  # type: ignore[misc]


def test_has_no_calculation_detector_or_external_dependencies() -> None:
    """The implementation respects the frozen detector boundary."""
    source = Path("src/analysis/bbma/detectors/reentry.py").read_text(encoding="utf-8")
    assert "calculate(" not in source
    for detector in ("ExtremeDetector", "MomentumDetector", "MHVDetector"):
        assert detector not in source
    for forbidden in (
        "filesystem", "datetime", "random", "requests", "socket", "os.environ"
    ):
        assert f"import {forbidden}" not in source
