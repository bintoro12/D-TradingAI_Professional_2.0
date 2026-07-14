"""Canonical BBMA signal contract verification."""

from __future__ import annotations

from src.analysis.bbma.contracts import (
    BBMASignal,
    Direction,
    SignalState,
    validate_contract_version,
)

from .base import ValidationCode, ValidationFinding, ValidationSeverity


class ContractValidator:
    """Verify a signal contract without raising or changing the signal."""

    def validate(self, signal: BBMASignal) -> tuple[ValidationFinding, ...]:
        """Return contract errors in stable validation order."""
        subject_id = signal.rule_ids[0] if signal.rule_ids else ""
        findings: list[ValidationFinding] = []
        try:
            validate_contract_version(signal.contract_version)
        except ValueError:
            findings.append(
                ValidationFinding(
                    ValidationCode.CONTRACT_VERSION_INVALID,
                    ValidationSeverity.ERROR,
                    subject_id,
                )
            )
        if (
            signal.state is SignalState.DETECTED
            and signal.direction is Direction.NEUTRAL
        ) or (
            signal.state is not SignalState.DETECTED
            and signal.direction is not Direction.NEUTRAL
        ):
            findings.append(
                ValidationFinding(
                    ValidationCode.INVALID_SIGNAL_STATE,
                    ValidationSeverity.ERROR,
                    subject_id,
                )
            )
        if not signal.rule_ids or any(
            not rule_id.strip() for rule_id in signal.rule_ids
        ):
            findings.append(
                ValidationFinding(
                    ValidationCode.MISSING_RULE_ID,
                    ValidationSeverity.ERROR,
                    subject_id,
                )
            )
        prior_state_id = getattr(signal, "prior_state_id", subject_id)
        if signal.state is SignalState.DETECTED and prior_state_id is None:
            findings.append(
                ValidationFinding(
                    ValidationCode.MISSING_PRIOR_STATE,
                    ValidationSeverity.ERROR,
                    subject_id,
                )
            )
        return tuple(findings)


__all__ = ["ContractValidator"]
