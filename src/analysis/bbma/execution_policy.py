"""Immutable execution-policy contracts for deterministic BBMA flow control."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from src.analysis.bbma.detector_registry import BBMADetectorId

if TYPE_CHECKING:
    from src.analysis.bbma.orchestrator import BBMADetectorExecution


class BBMAExecutionMode(StrEnum):
    """Identify supported detector execution ordering semantics."""

    SEQUENTIAL = "SEQUENTIAL"


class BBMAFailureMode(StrEnum):
    """Identify deterministic behavior after one detector execution failure."""

    FAIL_FAST = "FAIL_FAST"
    CONTINUE = "CONTINUE"


@dataclass(frozen=True, slots=True)
class BBMAExecutionFailure:
    """Record stable caller-supplied metadata for one execution failure."""

    identifier: BBMADetectorId
    error_type: str
    message: str

    def __post_init__(self) -> None:
        """Validate stable failure metadata without inspecting exceptions."""
        if not isinstance(self.identifier, BBMADetectorId):
            raise TypeError("identifier must be a BBMADetectorId.")
        for name, value in (
            ("error_type", self.error_type),
            ("message", self.message),
        ):
            if not isinstance(value, str):
                raise TypeError(f"{name} must be a string.")
            if not value.strip():
                raise ValueError(f"{name} must not be blank.")


@dataclass(frozen=True, slots=True)
class BBMAExecutionOutcome:
    """Represent exactly one successful execution or one recorded failure."""

    execution: BBMADetectorExecution | None = None
    failure: BBMAExecutionFailure | None = None

    def __post_init__(self) -> None:
        """Require one and only one typed outcome partition."""
        from src.analysis.bbma.orchestrator import BBMADetectorExecution

        if self.execution is not None and not isinstance(
            self.execution, BBMADetectorExecution
        ):
            raise TypeError("execution must be a BBMADetectorExecution or None.")
        if self.failure is not None and not isinstance(
            self.failure, BBMAExecutionFailure
        ):
            raise TypeError("failure must be a BBMAExecutionFailure or None.")
        if (self.execution is None) == (self.failure is None):
            raise ValueError("outcome requires exactly one execution or failure.")

    @classmethod
    def succeeded(cls, execution: BBMADetectorExecution) -> BBMAExecutionOutcome:
        """Wrap a successful execution without copying or transforming it."""
        return cls(execution=execution)

    @classmethod
    def failed(cls, failure: BBMAExecutionFailure) -> BBMAExecutionOutcome:
        """Wrap one stable failure record without interpreting it."""
        return cls(failure=failure)

    @property
    def identifier(self) -> BBMADetectorId:
        """Return the identifier of either outcome partition."""
        if self.execution is not None:
            return self.execution.identifier
        if self.failure is None:
            raise RuntimeError("validated outcome has no partition.")
        return self.failure.identifier


@dataclass(frozen=True, slots=True)
class BBMAPolicyExecutionResult:
    """Contain policy outcomes in unchanged registry execution order."""

    outcomes: tuple[BBMAExecutionOutcome, ...]

    def __post_init__(self) -> None:
        """Validate the immutable policy-result collection."""
        if not isinstance(self.outcomes, tuple):
            raise TypeError("outcomes must be a tuple.")
        if not all(
            isinstance(outcome, BBMAExecutionOutcome) for outcome in self.outcomes
        ):
            raise TypeError("outcomes must contain BBMAExecutionOutcome values.")


@dataclass(frozen=True, slots=True)
class BBMAExecutionPolicy:
    """Configure ordering and failure control without trading intelligence."""

    execution_mode: BBMAExecutionMode = BBMAExecutionMode.SEQUENTIAL
    failure_mode: BBMAFailureMode = BBMAFailureMode.FAIL_FAST

    def __post_init__(self) -> None:
        """Reject malformed policy modes immediately."""
        if not isinstance(self.execution_mode, BBMAExecutionMode):
            raise TypeError("execution_mode must be a BBMAExecutionMode.")
        if not isinstance(self.failure_mode, BBMAFailureMode):
            raise TypeError("failure_mode must be a BBMAFailureMode.")

    def should_continue_after_failure(self) -> bool:
        """Return the configured deterministic failure-flow decision."""
        return self.failure_mode is BBMAFailureMode.CONTINUE


__all__ = [
    "BBMAExecutionFailure",
    "BBMAExecutionMode",
    "BBMAExecutionOutcome",
    "BBMAExecutionPolicy",
    "BBMAFailureMode",
    "BBMAPolicyExecutionResult",
]
