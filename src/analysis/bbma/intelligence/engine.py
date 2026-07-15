"""Stateless empty-confluence pipeline above stable BBMA execution results."""

from __future__ import annotations

from dataclasses import dataclass

from src.analysis.bbma.detector_result import BBMADetectorResult
from src.analysis.bbma.execution_policy import BBMAPolicyExecutionResult

from .contracts import DetectorConfluence
from .exceptions import InvalidDetectorContractError, InvalidExecutionResultError


@dataclass(frozen=True, slots=True)
class DetectorConfluenceEngine:
    """Produce empty structural confluence without relationship interpretation."""

    def analyze(
        self, execution_result: BBMAPolicyExecutionResult
    ) -> DetectorConfluence:
        """Validate execution facts and return the empty confluence foundation.

        Failure outcomes are valid execution facts. This foundation deliberately
        excludes them, along with successful results, because it performs no
        relationship classification or graph membership yet.
        """
        self._validate_execution_result(execution_result)
        return DetectorConfluence()

    @staticmethod
    def _validate_execution_result(
        execution_result: object,
    ) -> None:
        """Validate invariants exposed by the policy execution contract."""
        if not isinstance(execution_result, BBMAPolicyExecutionResult):
            raise InvalidExecutionResultError()
        outcomes = execution_result.outcomes
        for outcome in outcomes:
            execution = outcome.execution
            if execution is not None and not isinstance(
                execution.result, BBMADetectorResult
            ):
                raise InvalidDetectorContractError()
        identifiers = tuple(outcome.identifier for outcome in outcomes)
        if len(identifiers) != len(set(identifiers)):
            raise InvalidExecutionResultError(
                "Execution result contains duplicate detector identifiers"
            )


__all__ = ["DetectorConfluenceEngine"]
