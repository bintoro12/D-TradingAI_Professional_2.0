"""Unified detector-result protocol compatibility tests."""

from __future__ import annotations

from src.analysis.bbma.contracts import Direction, SignalState
from src.analysis.bbma.detector_result import BBMADetectorResult
from src.analysis.bbma.detectors.extreme import (
    ExtremeContext,
    ExtremeDetector,
    ExtremeDetectorConfig,
    ExtremeSignal,
)
from src.analysis.bbma.detectors.mhv import MHVSignal
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.detectors.reentry import ReentrySignal
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


def _summarize(
    result: BBMADetectorResult,
) -> tuple[SignalState, Direction, tuple[str, ...]]:
    """Exercise static access through only the unified result surface."""
    return result.state, result.direction, result.rule_ids


def _signals() -> tuple[
    ExtremeSignal, MomentumSignal, MHVSignal, ReentrySignal
]:
    return (
        ExtremeSignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("rule-v1",),
            ("evidence.value",),
            ("NO_MATCH",),
        ),
        MomentumSignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("rule-v1",),
            ("evidence.value",),
            ("NO_MATCH",),
        ),
        MHVSignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("rule-v1",),
            ("evidence.value",),
            ("NO_MATCH",),
        ),
        ReentrySignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("rule-v1",),
            ("evidence.value",),
            "prior-1",
            ("NO_MATCH",),
        ),
    )


def test_all_existing_signal_classes_conform_at_runtime() -> None:
    assert all(isinstance(signal, BBMADetectorResult) for signal in _signals())


def test_all_existing_signal_classes_conform_statically() -> None:
    summaries = tuple(_summarize(signal) for signal in _signals())
    assert summaries == (
        (SignalState.NOT_DETECTED, Direction.NEUTRAL, ("rule-v1",)),
    ) * 4


def test_reentry_extension_remains_additive_and_backward_compatible() -> None:
    reentry = _signals()[-1]
    result: BBMADetectorResult = reentry
    assert result.rule_ids == ("rule-v1",)
    assert reentry.prior_state_id == "prior-1"
    assert reentry.to_dict()["prior_state_id"] == "prior-1"


def test_detector_output_flows_through_unified_result_contract() -> None:
    bands = BollingerBandsResult(
        values=100.0,
        lower_band=90.0,
        middle_band=100.0,
        upper_band=110.0,
    )
    context = ExtremeContext(
        reference_value=89.0,
        bollinger_bands=bands,
        ema=IndicatorResult(values=100.0),
    )
    result: BBMADetectorResult = ExtremeDetector(
        ExtremeDetectorConfig("extreme-v1")
    ).detect(context)
    assert _summarize(result) == (
        SignalState.DETECTED,
        Direction.BUY,
        ("extreme-v1",),
    )


def test_existing_serialized_payloads_remain_unchanged() -> None:
    for signal in _signals()[:-1]:
        assert signal.to_dict() == {
            "contract_version": "1.0.0",
            "state": "not_detected",
            "direction": "neutral",
            "rule_ids": ["rule-v1"],
            "evidence_ids": ["evidence.value"],
            "reasons": ["NO_MATCH"],
        }
