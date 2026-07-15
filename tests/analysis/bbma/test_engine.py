"""Tests for the thin public BBMA engine delegation boundary."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from src.analysis.bbma.context import BBMAContext, CompletedCandle
from src.analysis.bbma.contracts import BBMAContextIdentity, Direction, SignalState
from src.analysis.bbma.detector_registry import (
    BBMADetectorId,
    BBMADetectorRegistry,
    BBMADetectorRegistryEntry,
)
from src.analysis.bbma.detectors.extreme import (
    ExtremeDetector,
    ExtremeDetectorConfig,
)
from src.analysis.bbma.detectors.momentum import (
    MomentumDetector,
    MomentumDetectorConfig,
    MomentumSignal,
)
from src.analysis.bbma.engine import BBMAEngine
from src.analysis.bbma.execution_policy import (
    BBMAExecutionPolicy,
    BBMAFailureMode,
    BBMAPolicyExecutionResult,
)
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


def _failing_orchestrator() -> BBMADetectorOrchestrator:
    registry = BBMADetectorRegistry(
        (
            BBMADetectorRegistryEntry(
                BBMADetectorId.EXTREME,
                ExtremeDetector(ExtremeDetectorConfig("extreme-v1")),
            ),
            BBMADetectorRegistryEntry(
                BBMADetectorId.MOMENTUM,
                MomentumDetector(
                    MomentumDetectorConfig("momentum-v1", 2.0, 2.0)
                ),
            ),
        )
    )
    return BBMADetectorOrchestrator(registry)


def _typed_analyze(engine: BBMAEngine) -> BBMAOrchestrationResult:
    """Prove the public fail-fast return contract without a cast."""
    return engine.analyze(
        _context(),
        prior_direction=None,
        prior_state_id=None,
        prior_context_age=None,
    )


def _typed_execute(engine: BBMAEngine) -> BBMAPolicyExecutionResult:
    """Prove the public policy-aware return contract without a cast."""
    return engine.execute(
        _context(),
        prior_direction=None,
        prior_state_id=None,
        prior_context_age=None,
    )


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


def test_analyze_and_execute_have_single_static_return_contracts() -> None:
    engine = BBMAEngine(_orchestrator())
    assert _typed_analyze(engine) == BBMAOrchestrationResult(())
    assert _typed_execute(engine) == BBMAPolicyExecutionResult(())


def test_explicit_fail_fast_policy_preserves_existing_failure_behavior() -> None:
    orchestrator = _failing_orchestrator()
    engine = BBMAEngine(
        orchestrator,
        BBMAExecutionPolicy(failure_mode=BBMAFailureMode.FAIL_FAST),
    )
    with (
        patch.object(ExtremeDetector, "detect", side_effect=RuntimeError("failed")),
        patch.object(MomentumDetector, "detect") as momentum,
        pytest.raises(RuntimeError, match="failed"),
    ):
        engine.analyze(
            _context(),
            prior_direction=None,
            prior_state_id=None,
            prior_context_age=None,
        )
    momentum.assert_not_called()

    with (
        patch.object(ExtremeDetector, "detect", side_effect=RuntimeError("failed")),
        patch.object(MomentumDetector, "detect") as momentum,
        pytest.raises(RuntimeError, match="failed"),
    ):
        engine.execute(
            _context(),
            prior_direction=None,
            prior_state_id=None,
            prior_context_age=None,
        )
    momentum.assert_not_called()


def test_continue_policy_records_failure_and_preserves_later_result_identity() -> None:
    orchestrator = _failing_orchestrator()
    policy = BBMAExecutionPolicy(failure_mode=BBMAFailureMode.CONTINUE)
    engine = BBMAEngine(orchestrator, policy)
    momentum_result = MomentumSignal(
        state=SignalState.NOT_DETECTED,
        direction=Direction.NEUTRAL,
        rule_ids=("momentum-v1",),
        evidence_ids=("momentum.values",),
        reasons=("NO_MOMENTUM",),
    )
    context = _context()
    context_repr = repr(context)
    registry_entries = tuple(orchestrator.registry)

    with (
        patch.object(ExtremeDetector, "detect", side_effect=RuntimeError("failed")),
        patch.object(MomentumDetector, "detect", return_value=momentum_result),
    ):
        result = engine.execute(
            context,
            prior_direction=None,
            prior_state_id=None,
            prior_context_age=None,
        )

    assert isinstance(result, BBMAPolicyExecutionResult)
    assert tuple(outcome.identifier for outcome in result.outcomes) == (
        BBMADetectorId.EXTREME,
        BBMADetectorId.MOMENTUM,
    )
    assert result.outcomes[0].failure is not None
    assert result.outcomes[1].execution is not None
    assert result.outcomes[1].execution.result is momentum_result
    assert repr(context) == context_repr
    assert tuple(orchestrator.registry) == registry_entries


def test_execute_forwards_policy_context_and_reentry_state_exactly() -> None:
    orchestrator = _orchestrator()
    policy = BBMAExecutionPolicy(failure_mode=BBMAFailureMode.CONTINUE)
    engine = BBMAEngine(orchestrator, policy)
    context = _context()
    expected = BBMAPolicyExecutionResult(())

    with patch.object(
        BBMADetectorOrchestrator,
        "orchestrate_with_policy",
        autospec=True,
        return_value=expected,
    ) as execute:
        result = engine.execute(
            context,
            prior_direction=Direction.SELL,
            prior_state_id="extreme-sell-1",
            prior_context_age=3,
        )

    execute.assert_called_once_with(
        orchestrator,
        context,
        policy=policy,
        prior_direction=Direction.SELL,
        prior_state_id="extreme-sell-1",
        prior_context_age=3,
    )
    assert result is expected


def test_analyze_remains_fail_fast_when_engine_policy_is_continue() -> None:
    engine = BBMAEngine(
        _failing_orchestrator(),
        BBMAExecutionPolicy(failure_mode=BBMAFailureMode.CONTINUE),
    )
    with (
        patch.object(ExtremeDetector, "detect", side_effect=RuntimeError("failed")),
        patch.object(MomentumDetector, "detect") as momentum,
        pytest.raises(RuntimeError, match="failed"),
    ):
        engine.analyze(
            _context(),
            prior_direction=None,
            prior_state_id=None,
            prior_context_age=None,
        )
    momentum.assert_not_called()
