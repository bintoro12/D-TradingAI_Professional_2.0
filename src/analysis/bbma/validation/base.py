"""Shared immutable primitives for BBMA validation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, TypeVar


class ValidationSeverity(StrEnum):
    """Classify one validation finding without assigning a score."""

    ERROR = "error"
    REJECTION = "rejection"
    WARNING = "warning"


class ValidationCode:
    """Centralize stable validation reason identifiers."""

    CONTRACT_VERSION_INVALID = "CONTRACT_VERSION_INVALID"
    CONTEXT_CONFIGURATION_MISMATCH = "CONTEXT_CONFIGURATION_MISMATCH"
    CONTEXT_INSTRUMENT_MISMATCH = "CONTEXT_INSTRUMENT_MISMATCH"
    CONTEXT_TIMEFRAME_MISMATCH = "CONTEXT_TIMEFRAME_MISMATCH"
    CONTEXT_TIMESTAMP_MISMATCH = "CONTEXT_TIMESTAMP_MISMATCH"
    DIRECTION_CONFLICT = "DIRECTION_CONFLICT"
    EVIDENCE_OUTSIDE_CONTEXT = "EVIDENCE_OUTSIDE_CONTEXT"
    INVALID_SIGNAL_STATE = "INVALID_SIGNAL_STATE"
    MISSING_CONTEXT_IDENTITY = "MISSING_CONTEXT_IDENTITY"
    MISSING_PRIOR_STATE = "MISSING_PRIOR_STATE"
    MISSING_RULE_ID = "MISSING_RULE_ID"
    SIGNAL_UNAVAILABLE = "SIGNAL_UNAVAILABLE"


@dataclass(frozen=True, slots=True)
class ValidationFinding:
    """Describe one deterministic validation observation."""

    code: str
    severity: ValidationSeverity
    subject_id: str = ""

    def __post_init__(self) -> None:
        """Reject blank machine-stable finding codes."""
        if not self.code.strip():
            raise ValueError("validation finding code must not be blank.")


SubjectT = TypeVar("SubjectT", contravariant=True)


class Validator(Protocol[SubjectT]):
    """Describe a stateless validator that only reports findings."""

    def validate(self, subject: SubjectT) -> tuple[ValidationFinding, ...]: ...


__all__ = [
    "ValidationCode",
    "ValidationFinding",
    "ValidationSeverity",
    "Validator",
]
