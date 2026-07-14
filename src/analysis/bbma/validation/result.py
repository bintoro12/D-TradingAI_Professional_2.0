"""Immutable BBMA validation result contract."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from src.analysis.bbma.contracts import BBMASignal

from .base import ValidationFinding, ValidationSeverity


class ValidationStatus(StrEnum):
    """Represent the aggregate outcome defined by SDS-103."""

    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Return accepted and rejected original signals with stable findings."""

    status: ValidationStatus
    accepted_signals: tuple[BBMASignal, ...] = ()
    rejected_signals: tuple[BBMASignal, ...] = ()
    findings: tuple[ValidationFinding, ...] = ()

    def __post_init__(self) -> None:
        """Enforce result partition and status consistency."""
        if any(
            accepted is rejected
            for accepted in self.accepted_signals
            for rejected in self.rejected_signals
        ):
            raise ValueError("a signal cannot be both accepted and rejected.")
        severities = {finding.severity for finding in self.findings}
        has_error = ValidationSeverity.ERROR in severities
        has_rejection = ValidationSeverity.REJECTION in severities
        has_warning = ValidationSeverity.WARNING in severities

        if self.status is ValidationStatus.ACCEPTED:
            if has_error or has_rejection or self.rejected_signals:
                raise ValueError(
                    "accepted results cannot contain errors, rejections, "
                    "or rejected signals."
                )
        elif self.status is ValidationStatus.WARNING:
            if not has_warning or has_error or self.rejected_signals:
                raise ValueError(
                    "warning results require a warning and cannot contain "
                    "errors or rejected signals."
                )
        elif self.status is ValidationStatus.REJECTED:
            if not has_rejection and not has_error:
                raise ValueError(
                    "rejected results require a rejection or error finding."
                )
        elif self.status is ValidationStatus.ERROR and (
            not has_error or self.accepted_signals
        ):
            raise ValueError("error results require an error and no accepted signals.")

    @property
    def warnings(self) -> tuple[str, ...]:
        """Return warning codes in deterministic finding order."""
        return tuple(
            finding.code
            for finding in self.findings
            if finding.severity is ValidationSeverity.WARNING
        )

    @property
    def rejection_reasons(self) -> tuple[str, ...]:
        """Return rejection codes in deterministic finding order."""
        return tuple(
            finding.code
            for finding in self.findings
            if finding.severity is ValidationSeverity.REJECTION
        )

    @property
    def errors(self) -> tuple[str, ...]:
        """Return error codes in deterministic finding order."""
        return tuple(
            finding.code
            for finding in self.findings
            if finding.severity is ValidationSeverity.ERROR
        )


__all__ = ["ValidationResult", "ValidationStatus"]
