"""Tests for the thin public BBMA engine delegation boundary."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from src.analysis.bbma.context import BBMAContext, CompletedCandle
from src.analysis.bbma.contracts import BBMAContextIdentity, Direction
from src.analysis.bbma.detector_registry import BBMADetectorRegistry
from src.analysis.bbma.engine import BBMAEngine
from src.analysis.bbma.orchestrator import (
    BBMADetectorOrchestrator,
    BBMAOrchestrationResult,
)

ANALYSIS_TIME = datetime(2026, 7, 15, 12, 0, tzinfo=UTC)


def _context() -> BBMAContext:
    return BBMAContext(
        identity=BBMAContextIdentity(
            "EURUSD", "M15", ANALYSIS_TIME, "bbma-rules-1.0.0"
        ),
        bar_completed=True,
        indicator_snapshot_id="snapshot-1",
        candle=CompletedCandle(99.0, 102.0, 98.0, 101.0),
        reference_value=101.0,
        bollinger_bands=None,
        ema=None,
        momentum=None,
        evidence_ids=(),
    )


def _orchestrator() -> BBMADetectorOrchestrator:
    return BBMADetectorOrchestrator(BBMADetectorRegistry(()))


def test_engine_construction_is_frozen_slotted_and_preserves_delegate() -> None:
    orchestrator = _orchestrator()
    engine = BBMAEngine(orchestrator)
    assert engine.orchestrator is orchestrator
    assert not hasattr(engine, "__dict__")
    with pytest.raises(FrozenInstanceError):
        engine.orchestrator = _orchestrator()  # type: ignore[misc]


def test_analyze_delegates_once_with_exact_context_and_prior_state() -> None:
    orchestrator = _orchestrator()
    engine = BBMAEngine(orchestrator)
    context = _context()
    expected = BBMAOrchestrationResult(())

    with patch.object(
        BBMADetectorOrchestrator,
        "orchestrate",
        autospec=True,
        return_value=expected,
    ) as orchestrate:
        actual = engine.analyze(
            context,
            prior_direction=Direction.SELL,
            prior_state_id="extreme-sell-1",
            prior_context_age=2,
        )

    orchestrate.assert_called_once_with(
        orchestrator,
        context,
        prior_direction=Direction.SELL,
        prior_state_id="extreme-sell-1",
        prior_context_age=2,
    )
    assert actual is expected


def test_analyze_preserves_source_context() -> None:
    context = _context()
    original = repr(context)
    BBMAEngine(_orchestrator()).analyze(
        context,
        prior_direction=None,
        prior_state_id=None,
        prior_context_age=None,
    )
    assert repr(context) == original


def test_empty_registry_compatibility_returns_orchestrator_result_unchanged() -> None:
    orchestrator = _orchestrator()
    context = _context()
    direct = orchestrator.orchestrate(
        context,
        prior_direction=None,
        prior_state_id=None,
        prior_context_age=None,
    )
    through_engine = BBMAEngine(orchestrator).analyze(
        context,
        prior_direction=None,
        prior_state_id=None,
        prior_context_age=None,
    )
    assert through_engine == direct == BBMAOrchestrationResult(())


def test_existing_orchestrator_api_remains_directly_usable() -> None:
    orchestrator = _orchestrator()
    result = orchestrator.orchestrate(
        _context(),
        prior_direction=Direction.BUY,
        prior_state_id="prior-1",
        prior_context_age=1,
    )
    assert isinstance(result, BBMAOrchestrationResult)


def test_repeated_empty_analysis_is_deterministic() -> None:
    engine = BBMAEngine(_orchestrator())
    context = _context()
    first = engine.analyze(
        context,
        prior_direction=None,
        prior_state_id=None,
        prior_context_age=None,
    )
    second = engine.analyze(
        context,
        prior_direction=None,
        prior_state_id=None,
        prior_context_age=None,
    )
    assert first == second
