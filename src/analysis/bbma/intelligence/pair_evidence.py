"""Immutable detector-pair evidence aligned from stable execution outcomes."""

from __future__ import annotations

from dataclasses import dataclass

from src.analysis.bbma.detector_registry import BBMADetectorId
from src.analysis.bbma.detector_result import BBMADetectorResult
from src.analysis.bbma.execution_policy import (
    BBMAExecutionOutcome,
    BBMAPolicyExecutionResult,
)

from .contracts import DetectorPair
from .exceptions import DetectorPairEvidenceError


@dataclass(frozen=True, slots=True)
class DetectorPairEvidence:
    """Bind a canonical detector pair to both successful detector results."""

    pair: DetectorPair
    first_result: BBMADetectorResult
    second_result: BBMADetectorResult

    def __post_init__(self) -> None:
        """Validate the immutable evidence boundary without copying results."""
        if not isinstance(self.pair, DetectorPair):
            raise TypeError("pair must be a DetectorPair.")
        if not isinstance(self.first_result, BBMADetectorResult):
            raise TypeError("first_result must implement BBMADetectorResult.")
        if not isinstance(self.second_result, BBMADetectorResult):
            raise TypeError("second_result must implement BBMADetectorResult.")


@dataclass(frozen=True, slots=True)
class DetectorPairEvidenceFactory:
    """Align successful policy outcomes to one canonical detector pair."""

    def build(
        self,
        pair: DetectorPair,
        execution_result: BBMAPolicyExecutionResult,
    ) -> DetectorPairEvidence:
        """Return exactly one successful result for each pair identity."""
        if not isinstance(pair, DetectorPair):
            raise TypeError("pair must be a DetectorPair.")
        if not isinstance(execution_result, BBMAPolicyExecutionResult):
            raise TypeError("execution_result must be a BBMAPolicyExecutionResult.")

        first_outcomes = self._outcomes_for(pair.first, execution_result.outcomes)
        second_outcomes = self._outcomes_for(pair.second, execution_result.outcomes)
        relevant = (
            (pair.first, first_outcomes),
            (pair.second, second_outcomes),
        )

        for identifier, outcomes in relevant:
            if len(outcomes) > 1:
                raise DetectorPairEvidenceError(
                    f"Duplicate detector evidence for {identifier.value}"
                )
        for identifier, outcomes in relevant:
            if outcomes and outcomes[0].failure is not None:
                failure = outcomes[0].failure
                raise DetectorPairEvidenceError(
                    f"Detector evidence for {identifier.value} failed: "
                    f"{failure.error_type}: {failure.message}"
                )
        for identifier, outcomes in relevant:
            if not outcomes:
                raise DetectorPairEvidenceError(
                    f"Missing successful detector evidence for {identifier.value}"
                )

        return DetectorPairEvidence(
            pair,
            self._successful_result(first_outcomes[0]),
            self._successful_result(second_outcomes[0]),
        )

    @staticmethod
    def _outcomes_for(
        identifier: BBMADetectorId,
        outcomes: tuple[BBMAExecutionOutcome, ...],
    ) -> tuple[BBMAExecutionOutcome, ...]:
        """Select relevant outcomes without exposing a mutable lookup mapping."""
        return tuple(
            outcome for outcome in outcomes if outcome.identifier is identifier
        )

    @staticmethod
    def _successful_result(outcome: BBMAExecutionOutcome) -> BBMADetectorResult:
        """Return the result after validated success partition checks."""
        execution = outcome.execution
        assert execution is not None
        return execution.result


__all__ = ["DetectorPairEvidence", "DetectorPairEvidenceFactory"]
