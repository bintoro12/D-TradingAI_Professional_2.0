"""SDS-103 step-4 freshness, timeframe, and confirmation verification."""

from __future__ import annotations

from src.analysis.bbma.contracts import BBMAContext, BBMASignal, SignalState

from .base import ValidationCode, ValidationFinding, ValidationSeverity
from .policy import (
    ConfirmationPolicy,
    OptionalEvidencePolicy,
    PolicyValidationCode,
    ValidationPolicy,
)
from .result import ValidationResult, ValidationStatus


class PolicyValidator:
    """Apply immutable validation policy without transforming any signal."""

    def __init__(self, policy: ValidationPolicy) -> None:
        """Initialize with caller-supplied immutable policy."""
        self._policy = policy

    @property
    def policy(self) -> ValidationPolicy:
        """Return the immutable validation policy."""
        return self._policy

    def validate(
        self,
        context: BBMAContext,
        signals: tuple[BBMASignal, ...],
    ) -> ValidationResult:
        """Verify step-4 policy in deterministic context-then-signal order."""
        identity = context.identity
        if identity is None:
            return ValidationResult(
                ValidationStatus.ERROR,
                findings=(
                    ValidationFinding(
                        ValidationCode.MISSING_CONTEXT_IDENTITY,
                        ValidationSeverity.ERROR,
                    ),
                ),
            )

        findings: list[ValidationFinding] = []
        rejected: list[BBMASignal] = []
        candidates = [
            signal for signal in signals if signal.state is SignalState.DETECTED
        ]

        age = self.policy.reference_time - identity.timestamp
        if age.total_seconds() < 0.0:
            findings.append(
                ValidationFinding(
                    PolicyValidationCode.CONTEXT_FROM_FUTURE,
                    ValidationSeverity.REJECTION,
                    identity.instrument,
                )
            )
        elif age > self.policy.maximum_age:
            findings.append(
                ValidationFinding(
                    PolicyValidationCode.CONTEXT_STALE,
                    ValidationSeverity.REJECTION,
                    identity.instrument,
                )
            )
        if identity.timeframe not in self.policy.allowed_timeframes:
            findings.append(
                ValidationFinding(
                    PolicyValidationCode.TIMEFRAME_NOT_ALLOWED,
                    ValidationSeverity.REJECTION,
                    identity.instrument,
                )
            )

        context_rejected = any(
            finding.severity is ValidationSeverity.REJECTION for finding in findings
        )
        if context_rejected:
            rejected.extend(candidates)

        for signal in candidates:
            confirmation = self._confirmation_policy(signal)
            if confirmation is None:
                continue
            available = frozenset(signal.evidence_ids)
            if not confirmation.mandatory_evidence_ids.issubset(available):
                findings.append(
                    ValidationFinding(
                        PolicyValidationCode.MANDATORY_CONFIRMATION_MISSING,
                        ValidationSeverity.REJECTION,
                        confirmation.rule_id,
                    )
                )
                self._append_identity(rejected, signal)
            if not confirmation.optional_evidence_ids.issubset(available):
                severity = (
                    ValidationSeverity.WARNING
                    if confirmation.optional_evidence_policy
                    is OptionalEvidencePolicy.WARN
                    else ValidationSeverity.REJECTION
                )
                findings.append(
                    ValidationFinding(
                        PolicyValidationCode.OPTIONAL_EVIDENCE_UNAVAILABLE,
                        severity,
                        confirmation.rule_id,
                    )
                )
                if severity is ValidationSeverity.REJECTION:
                    self._append_identity(rejected, signal)

        accepted = tuple(
            signal
            for signal in candidates
            if not any(signal is rejected_signal for rejected_signal in rejected)
        )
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
            accepted_signals=accepted,
            rejected_signals=tuple(rejected),
            findings=tuple(findings),
        )

    def _confirmation_policy(
        self, signal: BBMASignal
    ) -> ConfirmationPolicy | None:
        """Return the first configured rule match in declared policy order."""
        for policy in self.policy.confirmation_policies:
            if policy.rule_id in signal.rule_ids:
                return policy
        return None

    @staticmethod
    def _append_identity(signals: list[BBMASignal], signal: BBMASignal) -> None:
        """Append an original signal once without equality-based normalization."""
        if not any(signal is existing for existing in signals):
            signals.append(signal)


__all__ = ["PolicyValidator"]
