"""Immutable configuration for SDS-103 ordered validation step 4."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum


class OptionalEvidencePolicy(StrEnum):
    """Define the configured outcome for unavailable optional evidence."""

    WARN = "warn"
    REJECT = "reject"


class PolicyValidationCode:
    """Centralize stable step-4 validation reason identifiers."""

    CONTEXT_FROM_FUTURE = "CONTEXT_FROM_FUTURE"
    CONTEXT_STALE = "CONTEXT_STALE"
    MANDATORY_CONFIRMATION_MISSING = "MANDATORY_CONFIRMATION_MISSING"
    OPTIONAL_EVIDENCE_UNAVAILABLE = "OPTIONAL_EVIDENCE_UNAVAILABLE"
    TIMEFRAME_NOT_ALLOWED = "TIMEFRAME_NOT_ALLOWED"


@dataclass(frozen=True, slots=True)
class ConfirmationPolicy:
    """Declare mandatory and optional evidence for one configured rule set."""

    rule_id: str
    mandatory_evidence_ids: frozenset[str] = frozenset()
    optional_evidence_ids: frozenset[str] = frozenset()
    optional_evidence_policy: OptionalEvidencePolicy = OptionalEvidencePolicy.WARN

    def __post_init__(self) -> None:
        """Validate stable rule and evidence identifiers."""
        if not self.rule_id.strip():
            raise ValueError("rule_id must not be blank.")
        if any(
            not evidence_id.strip()
            for evidence_id in self.mandatory_evidence_ids
            | self.optional_evidence_ids
        ):
            raise ValueError("evidence identifiers must not be blank.")
        if self.mandatory_evidence_ids & self.optional_evidence_ids:
            raise ValueError("mandatory and optional evidence must not overlap.")


@dataclass(frozen=True, slots=True)
class ValidationPolicy:
    """Configure freshness, timeframe, and confirmation verification."""

    reference_time: datetime
    maximum_age: timedelta
    allowed_timeframes: frozenset[str]
    confirmation_policies: tuple[ConfirmationPolicy, ...] = ()

    def __post_init__(self) -> None:
        """Validate immutable policy boundaries without consulting a clock."""
        if (
            self.reference_time.tzinfo is None
            or self.reference_time.utcoffset() is None
        ):
            raise ValueError("reference_time must be timezone-aware.")
        if self.maximum_age < timedelta(0):
            raise ValueError("maximum_age must be non-negative.")
        if not self.allowed_timeframes or any(
            not timeframe.strip() for timeframe in self.allowed_timeframes
        ):
            raise ValueError("allowed_timeframes must contain non-blank values.")
        rule_ids = tuple(policy.rule_id for policy in self.confirmation_policies)
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("confirmation policy rule_id values must be unique.")


__all__ = [
    "ConfirmationPolicy",
    "OptionalEvidencePolicy",
    "PolicyValidationCode",
    "ValidationPolicy",
]
