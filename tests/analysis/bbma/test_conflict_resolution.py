"""Focused tests for SDS-103 ordered validation step 5."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, dataclass

import pytest

from src.analysis.bbma.contracts import (
    BBMA_CONTRACT_VERSION,
    BBMASignal,
    Direction,
    SignalState,
)
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.validation import (
    ConflictMode,
    ConflictPolicy,
    ConflictResolver,
    ValidationCode,
    ValidationFinding,
    ValidationResult,
    ValidationSeverity,
    ValidationStatus,
)


def _signal(rule_id: str, direction: Direction, *other_rules: str) -> MomentumSignal:
    """Build one immutable signal with auditable rule identity."""
    state = (
        SignalState.NOT_DETECTED
        if direction is Direction.NEUTRAL
        else SignalState.DETECTED
    )
    return MomentumSignal(
        state, direction, (rule_id, *other_rules), ("momentum.values",)
    )


def _accepted(*signals: BBMASignal) -> ValidationResult:
    """Build the valid input partition for conflict resolution."""
    return ValidationResult(ValidationStatus.ACCEPTED, accepted_signals=signals)


@dataclass(frozen=True, slots=True)
class _ProtocolSignal:
    """Provide malformed rule cardinality without changing canonical contracts."""

    state: SignalState
    direction: Direction
    rule_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()
    contract_version: str = BBMA_CONTRACT_VERSION


def test_policy_is_frozen_slotted_and_rejects_malformed_configuration() -> None:
    """Only the two approved modes and valid immutable priorities are accepted."""
    policy = ConflictPolicy()
    assert policy.mode is ConflictMode.DEFAULT_REJECT
    assert not hasattr(policy, "__dict__")
    with pytest.raises(FrozenInstanceError):
        policy.mode = ConflictMode.PRIORITY  # type: ignore[misc]
    with pytest.raises(ValueError, match="ConflictMode"):
        ConflictPolicy("priority")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="immutable tuple"):
        ConflictPolicy(ConflictMode.PRIORITY, ["a"])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="blank"):
        ConflictPolicy(ConflictMode.PRIORITY, (" ",))
    with pytest.raises(ValueError, match="unique"):
        ConflictPolicy(ConflictMode.PRIORITY, ("a", "a"))
    with pytest.raises(ValueError, match="must not define"):
        ConflictPolicy(ConflictMode.DEFAULT_REJECT, ("a",))
    with pytest.raises(ValueError, match="requires"):
        ConflictPolicy(ConflictMode.PRIORITY)
    with pytest.raises(ValueError, match="ConflictPolicy"):
        ConflictResolver("invalid")  # type: ignore[arg-type]


def test_default_reject_preserves_identity_order_and_rejects_both_directions() -> None:
    """Unconfigured opposing directions are rejected in original input order."""
    buy = _signal("buy", Direction.BUY)
    sell = _signal("sell", Direction.SELL)
    result = ConflictResolver(ConflictPolicy()).resolve(_accepted(buy, sell))
    assert result.status is ValidationStatus.REJECTED
    assert result.accepted_signals == ()
    assert result.rejected_signals == (buy, sell)
    assert result.rejected_signals[0] is buy
    assert result.rejected_signals[1] is sell
    assert tuple(finding.code for finding in result.findings) == (
        ValidationCode.DIRECTION_CONFLICT,
        ValidationCode.DIRECTION_CONFLICT,
    )
    assert tuple(finding.subject_id for finding in result.findings) == ("buy", "sell")


@pytest.mark.parametrize(
    ("priorities", "expected_direction"),
    [
        (("buy", "sell"), Direction.BUY),
        (("sell", "buy"), Direction.SELL),
    ],
)
def test_priority_selects_unique_winning_direction(
    priorities: tuple[str, ...], expected_direction: Direction
) -> None:
    """The earliest configured rule ID determines the unique direction winner."""
    buy = _signal("buy", Direction.BUY)
    sell = _signal("sell", Direction.SELL)
    resolver = ConflictResolver(ConflictPolicy(ConflictMode.PRIORITY, priorities))
    result = resolver.resolve(_accepted(buy, sell))
    winner = buy if expected_direction is Direction.BUY else sell
    loser = sell if winner is buy else buy
    assert result.accepted_signals == (winner,)
    assert result.accepted_signals[0] is winner
    assert result.rejected_signals == (loser,)
    assert result.rejected_signals[0] is loser


def test_equal_and_missing_priority_reject_all_directional_candidates() -> None:
    """A tie or incomplete rule mapping has no unique configured winner."""
    tied_buy = _signal("shared", Direction.BUY)
    tied_sell = _signal("shared", Direction.SELL)
    tied = ConflictResolver(
        ConflictPolicy(ConflictMode.PRIORITY, ("shared",))
    ).resolve(_accepted(tied_buy, tied_sell))
    assert tied.rejected_signals == (tied_buy, tied_sell)

    buy = _signal("listed", Direction.BUY)
    sell = _signal("unlisted", Direction.SELL)
    incomplete = ConflictResolver(
        ConflictPolicy(ConflictMode.PRIORITY, ("listed",))
    ).resolve(_accepted(buy, sell))
    assert incomplete.rejected_signals == (buy, sell)


def test_multiple_signals_use_exact_rule_rank_and_canonical_order() -> None:
    """Priority applies to exact IDs and canonically orders the winning side."""
    buy_one = _signal("buy-low", Direction.BUY)
    sell_z = _signal("sell-z", Direction.SELL)
    sell_a = _signal("sell-a", Direction.SELL)
    buy_two = _signal("buy-mid", Direction.BUY)
    policy = ConflictPolicy(
        ConflictMode.PRIORITY,
        ("buy-low", "sell-a", "sell-z", "buy-mid"),
    )
    result = ConflictResolver(policy).resolve(
        _accepted(buy_one, sell_z, buy_two, sell_a)
    )
    assert result.accepted_signals == (buy_one, buy_two)
    assert result.rejected_signals == (sell_a, sell_z)


def test_neutral_candidates_are_preserved_during_conflicts() -> None:
    """Conflict policy partitions only BUY and SELL signals."""
    buy = _signal("buy", Direction.BUY)
    neutral = _signal("neutral", Direction.NEUTRAL)
    sell = _signal("sell", Direction.SELL)
    source = _accepted(buy, neutral, sell)

    resolved = ConflictResolver(
        ConflictPolicy(ConflictMode.PRIORITY, ("buy", "sell"))
    ).resolve(source)
    assert resolved.accepted_signals == (buy, neutral)
    assert resolved.accepted_signals[1] is neutral

    unresolved = ConflictResolver(ConflictPolicy()).resolve(source)
    assert unresolved.accepted_signals == (neutral,)
    assert unresolved.accepted_signals[0] is neutral
    assert unresolved.rejected_signals == (buy, sell)


def test_no_opposition_and_error_results_are_returned_unchanged() -> None:
    """Resolution does nothing unless accepted BUY and SELL signals coexist."""
    buy = _signal("buy", Direction.BUY)
    one_side = _accepted(buy)
    resolver = ConflictResolver(ConflictPolicy())
    assert resolver.resolve(one_side) is one_side

    error = ValidationResult(
        ValidationStatus.ERROR,
        findings=(ValidationFinding("UPSTREAM_ERROR", ValidationSeverity.ERROR),),
    )
    assert resolver.resolve(error) is error


def test_existing_findings_warnings_and_rejected_partition_are_preserved() -> None:
    """Step 5 appends conflict facts without discarding earlier validation facts."""
    buy = _signal("buy", Direction.BUY)
    sell = _signal("sell", Direction.SELL)
    old_rejected = _signal("old", Direction.NEUTRAL)
    warning = ValidationFinding("EARLIER_WARNING", ValidationSeverity.WARNING)
    rejection = ValidationFinding("EARLIER_REJECTION", ValidationSeverity.REJECTION)
    source = ValidationResult(
        ValidationStatus.REJECTED,
        accepted_signals=(buy, sell),
        rejected_signals=(old_rejected,),
        findings=(warning, rejection),
    )
    result = ConflictResolver(
        ConflictPolicy(ConflictMode.PRIORITY, ("buy", "sell"))
    ).resolve(source)
    assert result.accepted_signals == (buy,)
    assert result.rejected_signals == (old_rejected, sell)
    assert result.rejected_signals[0] is old_rejected
    assert result.findings[:2] == (warning, rejection)
    assert result.warnings == (warning.code,)


def test_resolution_is_repeatable_and_does_not_mutate_input_or_resolver() -> None:
    """Repeated calls yield equal facts while retaining original signal objects."""
    buy = _signal("buy", Direction.BUY)
    sell = _signal("sell", Direction.SELL)
    source = _accepted(buy, sell)
    resolver = ConflictResolver(
        ConflictPolicy(ConflictMode.PRIORITY, ("buy", "sell"))
    )
    first = resolver.resolve(source)
    second = resolver.resolve(source)
    assert first == second
    assert source.status is ValidationStatus.ACCEPTED
    assert source.accepted_signals == (buy, sell)
    assert first.accepted_signals[0] is buy
    with pytest.raises(FrozenInstanceError):
        resolver.policy = ConflictPolicy()  # type: ignore[misc]


def test_input_permutations_produce_canonical_partitions_and_findings() -> None:
    """Conflict outputs are independent of candidate input order."""
    buy_z = _signal("z-buy", Direction.BUY)
    sell_m = _signal("m-sell", Direction.SELL)
    buy_a = _signal("a-buy", Direction.BUY)
    resolver = ConflictResolver(ConflictPolicy())
    first = resolver.resolve(_accepted(buy_z, sell_m, buy_a))
    second = resolver.resolve(_accepted(buy_a, buy_z, sell_m))
    assert first.rejected_signals == (buy_a, sell_m, buy_z)
    assert second.rejected_signals == first.rejected_signals
    assert tuple(finding.subject_id for finding in first.findings) == (
        "a-buy",
        "m-sell",
        "z-buy",
    )
    assert second.findings == first.findings


@pytest.mark.parametrize("rule_ids", [(), ("buy", "alias")])
def test_invalid_rule_cardinality_is_rejected_safely(
    rule_ids: tuple[str, ...],
) -> None:
    """Zero- and multi-ID signals cannot become priority candidates."""
    invalid = _ProtocolSignal(SignalState.DETECTED, Direction.BUY, rule_ids)
    sell = _signal("sell", Direction.SELL)
    result = ConflictResolver(
        ConflictPolicy(ConflictMode.PRIORITY, ("buy", "alias", "sell"))
    ).resolve(_accepted(invalid, sell))
    assert result.status is ValidationStatus.REJECTED
    assert set(map(id, result.rejected_signals)) == {id(invalid), id(sell)}
    assert len(result.findings) == 2


@pytest.mark.parametrize(
    "signals",
    [
        (),
        (_signal("buy", Direction.BUY),),
        (_signal("sell", Direction.SELL),),
        (_signal("neutral", Direction.NEUTRAL),),
        (
            MomentumSignal(
                SignalState.UNAVAILABLE,
                Direction.NEUTRAL,
                ("unavailable",),
                (),
            ),
        ),
    ],
)
def test_non_conflicting_inputs_are_returned_unchanged(
    signals: tuple[BBMASignal, ...],
) -> None:
    """Empty, one-sided, neutral, and unavailable inputs are not conflicts."""
    source = _accepted(*signals)
    assert ConflictResolver(ConflictPolicy()).resolve(source) is source
