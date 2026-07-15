"""Detector-signal evidence, availability, and conflict verification."""

from __future__ import annotations

from dataclasses import dataclass

from src.analysis.bbma.contracts import BBMASignal, Direction, SignalState

from .base import ValidationCode, ValidationFinding, ValidationSeverity
from .contract_validator import ContractValidator
from .result import ValidationResult, ValidationStatus


@dataclass(frozen=True, slots=True)
class SignalValidationPolicy:
    """Configure evidence membership without encoding detector semantics."""

    allowed_evidence_ids: frozenset[str]


class SignalValidator:
    """Verify independent signals without transforming or reprioritizing them."""

    def __init__(self, policy: SignalValidationPolicy) -> None:
        """Initialize with immutable evidence policy."""
        self._policy = policy
        self._contract_validator = ContractValidator()

    @property
    def policy(self) -> SignalValidationPolicy:
        """Return the immutable evidence policy."""
        return self._policy

    def validate(
        self,
        signals: tuple[BBMASignal, ...],
        *,
        validate_contracts: bool = True,
        resolve_conflicts: bool = True,
    ) -> ValidationResult:
        """Partition original signals according to ordered SDS-103 checks."""
        findings: list[ValidationFinding] = []
        candidates: list[BBMASignal] = []
        rejected: list[BBMASignal] = []
        contract_error = False

        for signal in signals:
            subject_id = signal.rule_ids[0] if signal.rule_ids else ""
            contract_findings = (
                self._contract_validator.validate(signal) if validate_contracts else ()
            )
            if contract_findings:
                findings.extend(contract_findings)
                rejected.append(signal)
                contract_error = True
                continue
            invalid_evidence = tuple(
                evidence_id
                for evidence_id in signal.evidence_ids
                if evidence_id not in self.policy.allowed_evidence_ids
            )
            if invalid_evidence:
                findings.append(
                    ValidationFinding(
                        ValidationCode.EVIDENCE_OUTSIDE_CONTEXT,
                        ValidationSeverity.REJECTION,
                        subject_id,
                    )
                )
                rejected.append(signal)
                continue
            if signal.state is SignalState.UNAVAILABLE:
                findings.append(
                    ValidationFinding(
                        ValidationCode.SIGNAL_UNAVAILABLE,
                        ValidationSeverity.WARNING,
                        subject_id,
                    )
                )
                continue
            if signal.state is SignalState.DETECTED:
                candidates.append(signal)

        if contract_error:
            return ValidationResult(
                ValidationStatus.ERROR,
                rejected_signals=tuple(rejected),
                findings=tuple(findings),
            )

        directions = {signal.direction for signal in candidates}
        if (
            resolve_conflicts
            and Direction.BUY in directions
            and Direction.SELL in directions
        ):
            for signal in candidates:
                findings.append(
                    ValidationFinding(
                        ValidationCode.DIRECTION_CONFLICT,
                        ValidationSeverity.REJECTION,
                        signal.rule_ids[0],
                    )
                )
            rejected.extend(candidates)
            candidates.clear()

        if any(
            finding.severity is ValidationSeverity.REJECTION for finding in findings
        ):
            status = ValidationStatus.REJECTED
        elif any(
            finding.severity is ValidationSeverity.WARNING for finding in findings
        ):
            status = ValidationStatus.WARNING
        else:
            status = ValidationStatus.ACCEPTED
        return ValidationResult(
            status,
            accepted_signals=tuple(candidates),
            rejected_signals=tuple(rejected),
            findings=tuple(findings),
        )


__all__ = ["SignalValidationPolicy", "SignalValidator"]
