"""Tests for immutable detector-specific BBMA context projections."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, fields
from datetime import UTC, datetime
from typing import cast

import pytest

from src.analysis.bbma.context import BBMAContext, CompletedCandle
from src.analysis.bbma.context_views import (
    BBMADetectorContextViews,
    ExtremeContextView,
    MHVContextView,
    MomentumContextView,
    ReentryContextView,
)
from src.analysis.bbma.contracts import BBMAContextIdentity, Direction
from src.analysis.bbma.detectors.extreme import (
    ExtremeContext,
    ExtremeDetector,
    ExtremeDetectorConfig,
)
from src.analysis.bbma.detectors.mhv import MHVContext, MHVDetector, MHVDetectorConfig
from src.analysis.bbma.detectors.momentum import (
    MomentumContext,
    MomentumDetector,
    MomentumDetectorConfig,
)
from src.analysis.bbma.detectors.reentry import (
    ReentryContext,
    ReentryDetector,
    ReentryDetectorConfig,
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
        evidence_ids=("ema.values", "momentum.values"),
    )


def _views(context: BBMAContext | None = None) -> BBMADetectorContextViews:
    return BBMADetectorContextViews.from_context(
        context or _context(),
        prior_direction=Direction.BUY,
        prior_state_id="extreme-buy-1",
        prior_context_age=1,
    )


def test_views_are_frozen_slotted_and_deterministic() -> None:
    first = _views()
    second = _views()
    assert first == second
    assert repr(first) == repr(second)
    for view in (first, first.extreme, first.momentum, first.mhv, first.reentry):
        assert not hasattr(view, "__dict__")
    with pytest.raises(FrozenInstanceError):
        first.extreme.reference_value = 99.0  # type: ignore[misc]


def test_each_view_exposes_only_detector_read_dependencies() -> None:
    assert tuple(field.name for field in fields(ExtremeContextView)) == (
        "reference_value",
        "bollinger_bands",
        "ema",
    )
    assert tuple(field.name for field in fields(MomentumContextView)) == (
        "momentum",
        "bollinger_bands",
        "ema",
    )
    assert tuple(field.name for field in fields(MHVContextView)) == (
        "open",
        "high",
        "low",
        "close",
        "bollinger_bands",
        "ema",
    )
    assert tuple(field.name for field in fields(ReentryContextView)) == (
        "open",
        "high",
        "low",
        "close",
        "bollinger_bands",
        "ema",
        "prior_direction",
        "prior_state_id",
        "prior_context_age",
    )


def test_views_map_exact_values_and_preserve_domain_object_identity() -> None:
    context = _context()
    original = repr(context)
    views = _views(context)

    assert views.extreme.reference_value == context.reference_value
    assert views.extreme.bollinger_bands is context.bollinger_bands
    assert views.extreme.ema is context.ema
    assert views.momentum.momentum is context.momentum
    assert views.momentum.bollinger_bands is context.bollinger_bands
    assert views.mhv.bollinger_bands is context.bollinger_bands
    assert views.mhv.ema is context.ema
    assert (views.mhv.open, views.mhv.high, views.mhv.low, views.mhv.close) == (
        context.candle.open,
        context.candle.high,
        context.candle.low,
        context.candle.close,
    )
    assert views.reentry.prior_direction is Direction.BUY
    assert views.reentry.prior_state_id == "extreme-buy-1"
    assert views.reentry.prior_context_age == 1
    assert repr(context) == original


@pytest.mark.parametrize(
    "factory",
    [
        ExtremeContextView.from_context,
        MomentumContextView.from_context,
        MHVContextView.from_context,
    ],
)
def test_view_factories_reject_wrong_source_contract(factory: object) -> None:
    callable_factory = cast("object", factory)
    with pytest.raises(TypeError, match="context must be a BBMAContext"):
        callable_factory(object())  # type: ignore[operator]


def test_reentry_and_aggregate_factories_reject_wrong_source_contract() -> None:
    with pytest.raises(TypeError, match="context must be a BBMAContext"):
        ReentryContextView.from_context(  # type: ignore[arg-type]
            object(),
            prior_direction=None,
            prior_state_id=None,
            prior_context_age=None,
        )
    with pytest.raises(TypeError, match="context must be a BBMAContext"):
        BBMADetectorContextViews.from_context(  # type: ignore[arg-type]
            object(),
            prior_direction=None,
            prior_state_id=None,
            prior_context_age=None,
        )


def test_extreme_view_preserves_existing_detector_behavior() -> None:
    context = _context()
    view = ExtremeContextView.from_context(context)
    legacy = ExtremeContext(
        context.reference_value, context.bollinger_bands, context.ema
    )
    detector = ExtremeDetector(ExtremeDetectorConfig("extreme-v1"))
    assert detector.detect(cast(ExtremeContext, view)) == detector.detect(legacy)


def test_momentum_view_preserves_existing_detector_behavior() -> None:
    context = _context()
    view = MomentumContextView.from_context(context)
    legacy = MomentumContext(
        context.momentum, context.bollinger_bands, context.ema
    )
    detector = MomentumDetector(
        MomentumDetectorConfig("momentum-v1", 2.0, 2.0)
    )
    assert detector.detect(cast(MomentumContext, view)) == detector.detect(legacy)


def test_mhv_view_preserves_existing_detector_behavior() -> None:
    context = _context()
    view = MHVContextView.from_context(context)
    legacy = MHVContext(
        context.candle.open,
        context.candle.high,
        context.candle.low,
        context.candle.close,
        context.bollinger_bands,
        context.ema,
    )
    detector = MHVDetector(MHVDetectorConfig("mhv-v1"))
    assert detector.detect(cast(MHVContext, view)) == detector.detect(legacy)


def test_reentry_view_preserves_existing_detector_behavior() -> None:
    context = _context()
    view = ReentryContextView.from_context(
        context,
        prior_direction=Direction.BUY,
        prior_state_id="extreme-buy-1",
        prior_context_age=1,
    )
    legacy = ReentryContext(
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
    detector = ReentryDetector(
        ReentryDetectorConfig(
            "reentry-v1", enabled=True, semantics_approved=True
        )
    )
    assert detector.detect(cast(ReentryContext, view)) == detector.detect(legacy)
