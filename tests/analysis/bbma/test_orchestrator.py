"""Tests for deterministic BBMA detector orchestration."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from unittest.mock import patch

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
from src.analysis.bbma.detector_registry import (
    BBMADetectorId,
    BBMADetectorRegistry,
    BBMADetectorRegistryEntry,
)
from src.analysis.bbma.detectors.extreme import (
    ExtremeDetector,
    ExtremeDetectorConfig,
)
from src.analysis.bbma.detectors.mhv import MHVDetector, MHVDetectorConfig
from src.analysis.bbma.detectors.momentum import (
    MomentumDetector,
    MomentumDetectorConfig,
)
from src.analysis.bbma.detectors.reentry import (
    ReentryDetector,
    ReentryDetectorConfig,
)
from src.analysis.bbma.orchestrator import (
    BBMADetectorExecution,
    BBMADetectorOrchestrator,
    BBMAOrchestrationResult,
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
        BBMAContextIdentity(
            "EURUSD", "M15", ANALYSIS_TIME, "bbma-rules-1.0.0"
        ),
        True,
        "snapshot-1",
        CompletedCandle(99.0, 102.0, 98.0, 101.0),
        101.0,
        bands,
        IndicatorResult(values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME),
        IndicatorResult(values=2.5, bars_processed=20, timestamp=ANALYSIS_TIME),
        (),
    )


def _registry() -> BBMADetectorRegistry:
    return BBMADetectorRegistry(
        (
            BBMADetectorRegistryEntry(
                BBMADetectorId.REENTRY,
                ReentryDetector(
                    ReentryDetectorConfig(
                        "reentry-v1", enabled=True, semantics_approved=True
                    )
                ),
            ),
            BBMADetectorRegistryEntry(
                BBMADetectorId.MOMENTUM,
                MomentumDetector(
                    MomentumDetectorConfig("momentum-v1", 2.0, 2.0)
                ),
            ),
            BBMADetectorRegistryEntry(
                BBMADetectorId.EXTREME,
                ExtremeDetector(ExtremeDetectorConfig("extreme-v1")),
            ),
            BBMADetectorRegistryEntry(
                BBMADetectorId.MHV,
                MHVDetector(MHVDetectorConfig("mhv-v1")),
            ),
        )
    )


def _orchestrate(
    orchestrator: BBMADetectorOrchestrator, context: BBMAContext
) -> BBMAOrchestrationResult:
    return orchestrator.orchestrate(
        context,
        prior_direction=Direction.BUY,
        prior_state_id="extreme-buy-1",
        prior_context_age=1,
    )


def test_construction_and_result_structures_are_frozen_and_slotted() -> None:
    orchestrator = BBMADetectorOrchestrator(_registry())
    result = _orchestrate(orchestrator, _context())
    assert not hasattr(orchestrator, "__dict__")
    assert not hasattr(result, "__dict__")
    assert all(not hasattr(execution, "__dict__") for execution in result)
    with pytest.raises(FrozenInstanceError):
        orchestrator.registry = BBMADetectorRegistry(())  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        result.executions = ()  # type: ignore[misc]


def test_execution_follows_registry_order_and_preserves_result_identity() -> None:
    registry = _registry()
    result = _orchestrate(BBMADetectorOrchestrator(registry), _context())
    assert tuple(execution.identifier for execution in result) == tuple(
        entry.identifier for entry in registry
    )
    assert len(result) == len(registry) == 4


def test_each_detector_runs_once_with_its_exact_view_type() -> None:
    registry = _registry()
    with (
        patch.object(
            ExtremeDetector,
            "detect",
            autospec=True,
            side_effect=ExtremeDetector.detect,
        ) as extreme,
        patch.object(
            MomentumDetector,
            "detect",
            autospec=True,
            side_effect=MomentumDetector.detect,
        ) as momentum,
        patch.object(
            MHVDetector,
            "detect",
            autospec=True,
            side_effect=MHVDetector.detect,
        ) as mhv,
        patch.object(
            ReentryDetector,
            "detect",
            autospec=True,
            side_effect=ReentryDetector.detect,
        ) as reentry,
    ):
        result = _orchestrate(BBMADetectorOrchestrator(registry), _context())
    assert len(result) == 4
    for detector_call in (extreme, momentum, mhv, reentry):
        detector_call.assert_called_once()
    assert isinstance(extreme.call_args.args[1], ExtremeContextView)
    assert isinstance(momentum.call_args.args[1], MomentumContextView)
    assert isinstance(mhv.call_args.args[1], MHVContextView)
    assert isinstance(reentry.call_args.args[1], ReentryContextView)


def test_context_view_bundle_is_built_exactly_once() -> None:
    with patch.object(
        BBMADetectorContextViews,
        "from_context",
        wraps=BBMADetectorContextViews.from_context,
    ) as build_views:
        _orchestrate(BBMADetectorOrchestrator(_registry()), _context())
    build_views.assert_called_once()


def test_results_are_returned_unmodified_by_identity() -> None:
    registry = _registry()
    baseline = _orchestrate(
        BBMADetectorOrchestrator(registry), _context()
    )
    expected = tuple(execution.result for execution in baseline)
    with (
        patch.object(ExtremeDetector, "detect", return_value=expected[0]),
        patch.object(MHVDetector, "detect", return_value=expected[1]),
        patch.object(MomentumDetector, "detect", return_value=expected[2]),
        patch.object(ReentryDetector, "detect", return_value=expected[3]),
    ):
        result = _orchestrate(BBMADetectorOrchestrator(registry), _context())
    assert tuple(execution.result for execution in result) == expected
    assert all(
        execution.result is expected[index]
        for index, execution in enumerate(result)
    )


def test_source_context_registry_and_detectors_remain_unchanged() -> None:
    context = _context()
    registry = _registry()
    context_repr = repr(context)
    entries = tuple(registry)
    detectors = tuple(entry.detector for entry in entries)
    _orchestrate(BBMADetectorOrchestrator(registry), context)
    assert repr(context) == context_repr
    assert tuple(registry) == entries
    assert tuple(entry.detector for entry in registry) == detectors


def test_reentry_receives_explicit_prior_state_values() -> None:
    registry = BBMADetectorRegistry((tuple(_registry())[-1],))
    expected = tuple(
        _orchestrate(BBMADetectorOrchestrator(_registry()), _context())
    )[-1].result
    with patch.object(ReentryDetector, "detect", autospec=True) as detect:
        detect.return_value = expected
        _orchestrate(BBMADetectorOrchestrator(registry), _context())
    view = detect.call_args.args[1]
    assert isinstance(view, ReentryContextView)
    assert view.prior_direction is Direction.BUY
    assert view.prior_state_id == "extreme-buy-1"
    assert view.prior_context_age == 1


def test_empty_registry_returns_an_empty_immutable_result() -> None:
    result = _orchestrate(
        BBMADetectorOrchestrator(BBMADetectorRegistry(())), _context()
    )
    assert result == BBMAOrchestrationResult(())


def test_malformed_registry_entry_fails_deterministically() -> None:
    registry = BBMADetectorRegistry(())
    object.__setattr__(registry, "_entries", (object(),))
    with pytest.raises(TypeError, match="registry must contain"):
        _orchestrate(BBMADetectorOrchestrator(registry), _context())


def test_existing_registry_lookup_and_detector_api_remain_compatible() -> None:
    registry = _registry()
    entry = registry.lookup(BBMADetectorId.EXTREME)
    assert isinstance(entry.detector, ExtremeDetector)
    assert entry.detector.config.rule_set_id == "extreme-v1"


def test_public_result_boundaries_reject_malformed_values() -> None:
    result = _orchestrate(BBMADetectorOrchestrator(_registry()), _context())
    with pytest.raises(TypeError, match="executions must be a tuple"):
        BBMAOrchestrationResult(list(result))  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="identifier must be a BBMADetectorId"):
        BBMADetectorExecution("EXTREME", result.executions[0].result)  # type: ignore[arg-type]
