"""Deterministic execution boundary for registered independent BBMA detectors."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from src.analysis.bbma.context import BBMAContext
from src.analysis.bbma.context_views import BBMADetectorContextViews
from src.analysis.bbma.contracts import Direction
from src.analysis.bbma.detector_registry import (
    BBMADetectorId,
    BBMADetectorRegistry,
    BBMADetectorRegistryEntry,
)
from src.analysis.bbma.detector_result import BBMADetectorResult
from src.analysis.bbma.detectors.extreme import ExtremeDetector
from src.analysis.bbma.detectors.mhv import MHVDetector
from src.analysis.bbma.detectors.momentum import MomentumDetector
from src.analysis.bbma.detectors.reentry import ReentryDetector
from src.analysis.bbma.execution_policy import (
    BBMAExecutionFailure,
    BBMAExecutionOutcome,
    BBMAExecutionPolicy,
    BBMAPolicyExecutionResult,
)


@dataclass(frozen=True, slots=True)
class BBMADetectorExecution:
    """Pair one registry identifier with its unmodified detector result."""

    identifier: BBMADetectorId
    result: BBMADetectorResult

    def __post_init__(self) -> None:
        """Validate the public execution-record boundary."""
        if not isinstance(self.identifier, BBMADetectorId):
            raise TypeError("identifier must be a BBMADetectorId.")
        if not isinstance(self.result, BBMADetectorResult):
            raise TypeError("result must implement BBMADetectorResult.")


@dataclass(frozen=True, slots=True)
class BBMAOrchestrationResult:
    """Contain immutable executions in their original registry order."""

    executions: tuple[BBMADetectorExecution, ...]

    def __post_init__(self) -> None:
        """Reject malformed result collections deterministically."""
        if not isinstance(self.executions, tuple):
            raise TypeError("executions must be a tuple.")
        if not all(
            isinstance(execution, BBMADetectorExecution)
            for execution in self.executions
        ):
            raise TypeError("executions must contain BBMADetectorExecution values.")

    def __iter__(self) -> Iterator[BBMADetectorExecution]:
        """Iterate executions in deterministic registry order."""
        return iter(self.executions)

    def __len__(self) -> int:
        """Return the number of detector executions."""
        return len(self.executions)


@dataclass(frozen=True, slots=True)
class BBMADetectorOrchestrator:
    """Execute each explicitly registered detector once in registry order."""

    registry: BBMADetectorRegistry

    def __post_init__(self) -> None:
        """Validate the immutable registry dependency immediately."""
        if not isinstance(self.registry, BBMADetectorRegistry):
            raise TypeError("registry must be a BBMADetectorRegistry.")

    def orchestrate(
        self,
        context: BBMAContext,
        *,
        prior_direction: Direction | None,
        prior_state_id: str | None,
        prior_context_age: int | None,
    ) -> BBMAOrchestrationResult:
        """Build one view bundle and execute the canonical registry exactly once."""
        if not isinstance(context, BBMAContext):
            raise TypeError("context must be a BBMAContext.")
        views = BBMADetectorContextViews.from_context(
            context,
            prior_direction=prior_direction,
            prior_state_id=prior_state_id,
            prior_context_age=prior_context_age,
        )
        executions = tuple(
            self._execute(entry, views) for entry in self.registry
        )
        return BBMAOrchestrationResult(executions)

    def orchestrate_with_policy(
        self,
        context: BBMAContext,
        *,
        policy: BBMAExecutionPolicy,
        prior_direction: Direction | None,
        prior_state_id: str | None,
        prior_context_age: int | None,
    ) -> BBMAPolicyExecutionResult:
        """Execute sequentially and apply only the configured failure handling."""
        if not isinstance(context, BBMAContext):
            raise TypeError("context must be a BBMAContext.")
        if not isinstance(policy, BBMAExecutionPolicy):
            raise TypeError("policy must be a BBMAExecutionPolicy.")
        views = BBMADetectorContextViews.from_context(
            context,
            prior_direction=prior_direction,
            prior_state_id=prior_state_id,
            prior_context_age=prior_context_age,
        )
        outcomes: list[BBMAExecutionOutcome] = []
        for entry in self.registry:
            try:
                execution = self._execute(entry, views)
            except Exception as error:
                if not policy.should_continue_after_failure():
                    raise
                failure = BBMAExecutionFailure(
                    entry.identifier,
                    "DETECTOR_EXECUTION_FAILURE",
                    str(error) or "detector execution failed",
                )
                outcomes.append(BBMAExecutionOutcome.failed(failure))
            else:
                outcomes.append(BBMAExecutionOutcome.succeeded(execution))
        return BBMAPolicyExecutionResult(tuple(outcomes))

    @staticmethod
    def _execute(
        entry: BBMADetectorRegistryEntry,
        views: BBMADetectorContextViews,
    ) -> BBMADetectorExecution:
        """Dispatch one validated registry entry through an explicit mapping."""
        if not isinstance(entry, BBMADetectorRegistryEntry):
            raise TypeError("registry must contain BBMADetectorRegistryEntry values.")

        detector = entry.detector
        result: BBMADetectorResult
        if entry.identifier is BBMADetectorId.EXTREME:
            if not isinstance(detector, ExtremeDetector):
                raise TypeError("EXTREME registry entry requires ExtremeDetector.")
            result = detector.detect(views.extreme)
        elif entry.identifier is BBMADetectorId.MOMENTUM:
            if not isinstance(detector, MomentumDetector):
                raise TypeError("MOMENTUM registry entry requires MomentumDetector.")
            result = detector.detect(views.momentum)
        elif entry.identifier is BBMADetectorId.MHV:
            if not isinstance(detector, MHVDetector):
                raise TypeError("MHV registry entry requires MHVDetector.")
            result = detector.detect(views.mhv)
        elif entry.identifier is BBMADetectorId.REENTRY:
            if not isinstance(detector, ReentryDetector):
                raise TypeError("REENTRY registry entry requires ReentryDetector.")
            result = detector.detect(views.reentry)
        else:
            raise ValueError("unsupported BBMA detector identifier.")
        return BBMADetectorExecution(entry.identifier, result)


__all__ = [
    "BBMADetectorExecution",
    "BBMADetectorOrchestrator",
    "BBMAOrchestrationResult",
]
