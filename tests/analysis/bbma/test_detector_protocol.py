"""Unified BBMA detector protocol and context compatibility tests."""

from __future__ import annotations

from datetime import UTC, datetime

from src.analysis.bbma.context import BBMAContext, CompletedCandle
from src.analysis.bbma.context_views import BBMADetectorContextViews
from src.analysis.bbma.contracts import BBMAContextIdentity, BBMASignal, Direction
from src.analysis.bbma.detector_protocol import (
    BBMADetector,
    ExtremeDetectorContext,
    MHVDetectorContext,
    MomentumDetectorContext,
    ReentryDetectorContext,
)
from src.analysis.bbma.detectors.extreme import (
    ExtremeContext,
    ExtremeDetector,
    ExtremeDetectorConfig,
    ExtremeSignal,
)
from src.analysis.bbma.detectors.mhv import (
    MHVContext,
    MHVDetector,
    MHVDetectorConfig,
    MHVSignal,
)
from src.analysis.bbma.detectors.momentum import (
    MomentumContext,
    MomentumDetector,
    MomentumDetectorConfig,
    MomentumSignal,
)
from src.analysis.bbma.detectors.reentry import (
    ReentryContext,
    ReentryDetector,
    ReentryDetectorConfig,
    ReentrySignal,
)
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult

ANALYSIS_TIME = datetime(2026, 7, 15, 12, 0, tzinfo=UTC)


def _context() -> BBMAContext:
    bands = BollingerBandsResult(
        values=100.0,
        lower_band=90.0,
        middle_band=100.0,
        upper_band=110.0,
        band_width=20.0,
        percent_b=0.5,
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )
    return BBMAContext(
        identity=BBMAContextIdentity(
            "EURUSD", "M15", ANALYSIS_TIME, "bbma-rules-1.0.0"
        ),
        bar_completed=True,
        indicator_snapshot_id="snapshot-1",
        candle=CompletedCandle(99.0, 102.0, 98.0, 101.0),
        reference_value=101.0,
        bollinger_bands=bands,
        ema=IndicatorResult(
            values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME
        ),
        momentum=IndicatorResult(
            values=2.5, bars_processed=20, timestamp=ANALYSIS_TIME
        ),
        evidence_ids=(),
    )


def _invoke[C, S: BBMASignal](detector: BBMADetector[C, S], context: C) -> S:
    """Exercise the common strongly typed invocation contract."""
    return detector.detect(context)


def test_all_detectors_conform_to_runtime_protocol() -> None:
    detectors = (
        ExtremeDetector(ExtremeDetectorConfig("extreme-v1")),
        MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0)),
        MHVDetector(MHVDetectorConfig("mhv-v1")),
        ReentryDetector(ReentryDetectorConfig("reentry-v1")),
    )
    assert all(isinstance(detector, BBMADetector) for detector in detectors)


def test_context_views_support_typed_standard_invocation_without_casts() -> None:
    views = BBMADetectorContextViews.from_context(
        _context(),
        prior_direction=Direction.BUY,
        prior_state_id="extreme-buy-1",
        prior_context_age=1,
    )
    extreme: ExtremeSignal = _invoke(
        ExtremeDetector(ExtremeDetectorConfig("extreme-v1")), views.extreme
    )
    momentum: MomentumSignal = _invoke(
        MomentumDetector(MomentumDetectorConfig("momentum-v1", 2.0, 2.0)),
        views.momentum,
    )
    mhv: MHVSignal = _invoke(
        MHVDetector(MHVDetectorConfig("mhv-v1")), views.mhv
    )
    reentry: ReentrySignal = _invoke(
        ReentryDetector(
            ReentryDetectorConfig(
                "reentry-v1", enabled=True, semantics_approved=True
            )
        ),
        views.reentry,
    )
    signals = (extreme, momentum, mhv, reentry)
    assert all(isinstance(signal, BBMASignal) for signal in signals)


def test_legacy_contexts_remain_structurally_compatible() -> None:
    context = _context()
    legacy_extreme: ExtremeDetectorContext = ExtremeContext(
        context.reference_value, context.bollinger_bands, context.ema
    )
    legacy_momentum: MomentumDetectorContext = MomentumContext(
        context.momentum, context.bollinger_bands, context.ema
    )
    legacy_mhv: MHVDetectorContext = MHVContext(
        context.candle.open,
        context.candle.high,
        context.candle.low,
        context.candle.close,
        context.bollinger_bands,
        context.ema,
    )
    legacy_reentry: ReentryDetectorContext = ReentryContext(
        context.candle.open,
        context.candle.high,
        context.candle.low,
        context.candle.close,
        context.bollinger_bands,
        context.ema,
        Direction.BUY,
        "extreme-buy-1",
        1,
    )
    assert ExtremeDetector(ExtremeDetectorConfig("extreme-v1")).detect(
        legacy_extreme
    ) == ExtremeDetector(ExtremeDetectorConfig("extreme-v1")).detect(
        ExtremeContext(context.reference_value, context.bollinger_bands, context.ema)
    )
    assert MomentumDetector(
        MomentumDetectorConfig("momentum-v1", 2.0, 2.0)
    ).detect(legacy_momentum).rule_ids == ("momentum-v1",)
    assert MHVDetector(MHVDetectorConfig("mhv-v1")).detect(legacy_mhv).rule_ids == (
        "mhv-v1",
    )
    assert ReentryDetector(ReentryDetectorConfig("reentry-v1")).detect(
        legacy_reentry
    ).rule_ids == ("reentry-v1",)
