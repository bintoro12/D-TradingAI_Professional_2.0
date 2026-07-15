"""Public delegation boundary for the BBMA analysis subsystem."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.analysis.bbma.context import BBMAContext
from src.analysis.bbma.contracts import Direction
from src.analysis.bbma.execution_policy import (
    BBMAExecutionPolicy,
    BBMAPolicyExecutionResult,
)
from src.analysis.bbma.orchestrator import (
    BBMADetectorOrchestrator,
    BBMAOrchestrationResult,
)


@dataclass(frozen=True, slots=True)
class BBMAEngine:
    """Expose BBMA analysis through one immutable orchestration delegate."""

    orchestrator: BBMADetectorOrchestrator
    execution_policy: BBMAExecutionPolicy = field(
        default_factory=BBMAExecutionPolicy
    )

    def analyze(
        self,
        context: BBMAContext,
        *,
        prior_direction: Direction | None,
        prior_state_id: str | None,
        prior_context_age: int | None,
    ) -> BBMAOrchestrationResult:
        """Run the backward-compatible sequential fail-fast analysis path."""
        return self.orchestrator.orchestrate(
            context,
            prior_direction=prior_direction,
            prior_state_id=prior_state_id,
            prior_context_age=prior_context_age,
        )

    def execute(
        self,
        context: BBMAContext,
        *,
        prior_direction: Direction | None,
        prior_state_id: str | None,
        prior_context_age: int | None,
    ) -> BBMAPolicyExecutionResult:
        """Run the explicit policy-aware execution path."""
        return self.orchestrator.orchestrate_with_policy(
            context,
            policy=self.execution_policy,
            prior_direction=prior_direction,
            prior_state_id=prior_state_id,
            prior_context_age=prior_context_age,
        )


__all__ = ["BBMAEngine"]
