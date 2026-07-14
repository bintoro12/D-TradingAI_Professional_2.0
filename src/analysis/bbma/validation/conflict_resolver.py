"""SDS-103 configured direction-conflict resolution."""

from __future__ import annotations

from dataclasses import dataclass

from src.analysis.bbma.contracts import BBMASignal, Direction

from .base import ValidationCode, ValidationFinding, ValidationSeverity
from .conflict_policy import ConflictMode, ConflictPolicy
from .result import ValidationResult, ValidationStatus


@dataclass(frozen=True, slots=True)
class ConflictResolver:
    """Resolve opposing validated signals without transforming them."""

    policy: ConflictPolicy

    def __post_init__(self) -> None:
        """Reject malformed resolver construction immediately."""
        if not isinstance(self.policy, ConflictPolicy):
            raise ValueError("policy must be a ConflictPolicy.")

    def resolve(self, result: ValidationResult) -> ValidationResult:
        """Resolve opposing accepted candidates while preserving prior facts."""
        if result.status is ValidationStatus.ERROR:
            return result
        candidates = result.accepted_signals
        buy_signals = tuple(
            signal for signal in candidates if signal.direction is Direction.BUY
        )
        sell_signals = tuple(
            signal for signal in candidates if signal.direction is Direction.SELL
        )
        if not buy_signals or not sell_signals:
            return result
        directional_candidates = tuple(
            signal
            for signal in candidates
            if signal.direction in (Direction.BUY, Direction.SELL)
        )

        if self.policy.mode is ConflictMode.DEFAULT_REJECT:
            losers = directional_candidates
        else:
            winner = self._winning_direction(buy_signals, sell_signals)
            if winner is None:
                losers = directional_candidates
            else:
                losers = tuple(
                    signal
                    for signal in directional_candidates
                    if signal.direction is not winner
                )

        accepted = self._canonical_order(
            tuple(
                signal
                for signal in candidates
                if not any(signal is loser for loser in losers)
            )
        )
        rejected = list(result.rejected_signals)
        for loser in losers:
            self._append_identity(rejected, loser)
        rejected_signals = self._canonical_order(tuple(rejected))
        ordered_losers = self._canonical_order(losers)
        conflict_findings = tuple(
            ValidationFinding(
                ValidationCode.DIRECTION_CONFLICT,
                ValidationSeverity.REJECTION,
                self._single_rule_id(signal) or "",
            )
            for signal in ordered_losers
        )
        return ValidationResult(
            ValidationStatus.REJECTED,
            accepted_signals=accepted,
            rejected_signals=rejected_signals,
            findings=result.findings + conflict_findings,
        )

    def _winning_direction(
        self,
        buy_signals: tuple[BBMASignal, ...],
        sell_signals: tuple[BBMASignal, ...],
    ) -> Direction | None:
        """Return a strictly higher configured direction or no unique winner."""
        buy_ranks = tuple(self._rank(signal) for signal in buy_signals)
        sell_ranks = tuple(self._rank(signal) for signal in sell_signals)
        if any(rank is None for rank in buy_ranks + sell_ranks):
            return None
        buy_best = min(rank for rank in buy_ranks if rank is not None)
        sell_best = min(rank for rank in sell_ranks if rank is not None)
        if buy_best < sell_best:
            return Direction.BUY
        if sell_best < buy_best:
            return Direction.SELL
        return None

    def _rank(self, signal: BBMASignal) -> int | None:
        """Return the configured rank for one exact signal rule ID."""
        rule_id = self._single_rule_id(signal)
        if rule_id is None or rule_id not in self.policy.priority_rule_ids:
            return None
        return self.policy.priority_rule_ids.index(rule_id)

    @staticmethod
    def _single_rule_id(signal: BBMASignal) -> str | None:
        """Return an exact single rule ID or mark the signal invalid."""
        if len(signal.rule_ids) != 1:
            return None
        return signal.rule_ids[0]

    @classmethod
    def _canonical_order(
        cls, signals: tuple[BBMASignal, ...]
    ) -> tuple[BBMASignal, ...]:
        """Order signals deterministically by their rule-ID tuple."""
        return tuple(sorted(signals, key=lambda signal: signal.rule_ids))

    @staticmethod
    def _append_identity(signals: list[BBMASignal], signal: BBMASignal) -> None:
        """Append an original signal once without equality-based replacement."""
        if not any(signal is existing for existing in signals):
            signals.append(signal)


__all__ = ["ConflictResolver"]
