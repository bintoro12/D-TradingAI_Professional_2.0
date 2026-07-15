"""Public delegation boundary for the BBMA analysis subsystem."""

from __future__ import annotations

from dataclasses import dataclass

from src.analysis.bbma.context import BBMAContext
from src.analysis.bbma.contracts import Direction
from src.analysis.bbma.orchestrator import (
    BBMADetectorOrchestrator,
    BBMAOrchestrationResult,
)


@dataclass(frozen=True, slots=True)
class BBMAEngine:
    """Expose BBMA analysis through one immutable orchestration delegate."""

    orchestrator: BBMADetectorOrchestrator

    def analyze(
        self,
        context: BBMAContext,
        *,
        prior_direction: Direction | None,
        prior_state_id: str | None,
        prior_context_age: int | None,
    ) -> BBMAOrchestrationResult:
        """Delegate one analysis call and return its result unchanged."""
        return self.orchestrator.orchestrate(
            context,
            prior_direction=prior_direction,
            prior_state_id=prior_state_id,
            prior_context_age=prior_context_age,
        )


__all__ = ["BBMAEngine"]
