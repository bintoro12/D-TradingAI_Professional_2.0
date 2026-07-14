"""BBMA context identity and alignment verification."""

from __future__ import annotations

from src.analysis.bbma.contracts import (
    BBMAContext,
    BBMAContextIdentity,
    validate_contract_version,
)

from .base import ValidationCode, ValidationFinding, ValidationSeverity


class ContextValidator:
    """Verify supplied context identity against an optional expected identity."""

    def __init__(self, expected: BBMAContextIdentity | None = None) -> None:
        """Store immutable caller-supplied alignment expectations."""
        self._expected = expected

    @property
    def expected(self) -> BBMAContextIdentity | None:
        """Return the immutable expected identity."""
        return self._expected

    def validate(self, context: BBMAContext) -> tuple[ValidationFinding, ...]:
        """Return identity and alignment errors in deterministic order."""
        identity = context.identity
        if identity is None:
            return (
                ValidationFinding(
                    ValidationCode.MISSING_CONTEXT_IDENTITY,
                    ValidationSeverity.ERROR,
                ),
            )
        findings: list[ValidationFinding] = []
        try:
            validate_contract_version(identity.contract_version)
        except ValueError:
            findings.append(
                ValidationFinding(
                    ValidationCode.CONTRACT_VERSION_INVALID,
                    ValidationSeverity.ERROR,
                    identity.instrument,
                )
            )
        expected = self.expected
        if expected is None:
            return tuple(findings)
        comparisons = (
            (
                identity.instrument,
                expected.instrument,
                ValidationCode.CONTEXT_INSTRUMENT_MISMATCH,
            ),
            (
                identity.timeframe,
                expected.timeframe,
                ValidationCode.CONTEXT_TIMEFRAME_MISMATCH,
            ),
            (
                identity.timestamp,
                expected.timestamp,
                ValidationCode.CONTEXT_TIMESTAMP_MISMATCH,
            ),
            (
                identity.configuration_version,
                expected.configuration_version,
                ValidationCode.CONTEXT_CONFIGURATION_MISMATCH,
            ),
        )
        for actual, wanted, code in comparisons:
            if actual != wanted:
                findings.append(
                    ValidationFinding(
                        code,
                        ValidationSeverity.ERROR,
                        identity.instrument,
                    )
                )
        return tuple(findings)


__all__ = ["ContextValidator"]
