"""SDS-103 ordered BBMA validation orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from src.analysis.bbma.contracts import BBMAContext, BBMASignal

from .base import ValidationFinding, ValidationSeverity
from .conflict_resolver import ConflictResolver
from .context_validator import ContextValidator
from .contract_validator import ContractValidator
from .policy_validator import PolicyValidator
from .result import ValidationResult, ValidationStatus
from .signal_validator import SignalValidator


@dataclass(frozen=True, slots=True)
class ValidationOrchestrator:
    """Run independent validators in the SDS-103 sequence without semantics."""

    contract_validator: ContractValidator
    context_validator: ContextValidator
    signal_validator: SignalValidator
    policy_validator: PolicyValidator
    conflict_resolver: ConflictResolver

    def __post_init__(self) -> None:
        """Reject malformed dependency composition at the public boundary."""
        dependencies = (
            ("contract_validator", self.contract_validator, ContractValidator),
            ("context_validator", self.context_validator, ContextValidator),
            ("signal_validator", self.signal_validator, SignalValidator),
            ("policy_validator", self.policy_validator, PolicyValidator),
            ("conflict_resolver", self.conflict_resolver, ConflictResolver),
        )
        for name, dependency, expected_type in dependencies:
            if not isinstance(dependency, expected_type):
                raise ValueError(
                    f"{name} must be an instance of {expected_type.__name__}."
                )

    def validate(
        self,
        context: BBMAContext,
        signals: tuple[BBMASignal, ...],
    ) -> ValidationResult:
        """Return one deterministic result assembled from ordered stage facts."""
        duplicate_rule_ids = self._duplicate_rule_ids(signals)
        if duplicate_rule_ids:
            return ValidationResult(
                ValidationStatus.ERROR,
                findings=tuple(
                    ValidationFinding(
                        "DUPLICATE_RULE_ID",
                        ValidationSeverity.ERROR,
                        rule_id,
                    )
                    for rule_id in duplicate_rule_ids
                ),
            )
        ordered_signals = self._order_signals(signals)
        signal_structural: list[tuple[BBMASignal, tuple[ValidationFinding, ...]]] = []
        for signal in ordered_signals:
            signal_structural.append(
                (signal, self.contract_validator.validate(signal))
            )
        context_findings = tuple(
            sorted(self.context_validator.validate(context), key=lambda item: item.code)
        )
        structural_signal_findings = tuple(
            finding for _, findings in signal_structural for finding in findings
        )
        structural_findings = context_findings + structural_signal_findings
        if self._has_severity(structural_findings, ValidationSeverity.ERROR):
            return ValidationResult(
                ValidationStatus.ERROR,
                rejected_signals=ordered_signals,
                findings=structural_findings,
            )

        signal_result = self.signal_validator.validate(
            ordered_signals,
            validate_contracts=False,
            resolve_conflicts=False,
        )
        policy_result = self.policy_validator.validate(
            context,
            signal_result.accepted_signals,
        )
        accepted = self._order_signals(policy_result.accepted_signals)
        rejected = self._merge_signals(
            signal_result.rejected_signals,
            policy_result.rejected_signals,
        )
        findings = (
            context_findings
            + signal_result.findings
            + policy_result.findings
        )
        intermediate = ValidationResult(
            self._status(findings),
            accepted_signals=accepted,
            rejected_signals=rejected,
            findings=findings,
        )
        return self.conflict_resolver.resolve(intermediate)

    @staticmethod
    def _has_severity(
        findings: tuple[ValidationFinding, ...],
        severity: ValidationSeverity,
    ) -> bool:
        return any(finding.severity is severity for finding in findings)

    @classmethod
    def _status(cls, findings: tuple[ValidationFinding, ...]) -> ValidationStatus:
        if cls._has_severity(findings, ValidationSeverity.ERROR):
            return ValidationStatus.ERROR
        if cls._has_severity(findings, ValidationSeverity.REJECTION):
            return ValidationStatus.REJECTED
        if cls._has_severity(findings, ValidationSeverity.WARNING):
            return ValidationStatus.WARNING
        return ValidationStatus.ACCEPTED

    @staticmethod
    def _order_signals(signals: tuple[BBMASignal, ...]) -> tuple[BBMASignal, ...]:
        return tuple(sorted(signals, key=lambda signal: signal.rule_ids))

    @staticmethod
    def _duplicate_rule_ids(signals: tuple[BBMASignal, ...]) -> tuple[str, ...]:
        owners: dict[str, int] = {}
        for signal_index, signal in enumerate(signals):
            for rule_id in signal.rule_ids:
                owners.setdefault(rule_id, signal_index)
                if owners[rule_id] != signal_index:
                    owners[rule_id] = -1
        return tuple(
            sorted(rule_id for rule_id, owner in owners.items() if owner == -1)
        )

    @classmethod
    def _merge_signals(
        cls,
        *partitions: tuple[BBMASignal, ...],
    ) -> tuple[BBMASignal, ...]:
        merged: list[BBMASignal] = []
        for partition in partitions:
            for signal in partition:
                if not any(signal is existing for existing in merged):
                    merged.append(signal)
        return cls._order_signals(tuple(merged))


__all__ = ["ValidationOrchestrator"]
