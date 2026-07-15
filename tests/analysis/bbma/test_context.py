"""Focused tests for the unified immutable BBMA context contract."""

from __future__ import annotations

from collections.abc import Hashable, Iterable
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from src.analysis.bbma.context import BBMAContext, CompletedCandle
from src.analysis.bbma.contracts import BBMAContextIdentity
from src.analysis.bbma.detectors.extreme import ExtremeDetector
from src.analysis.bbma.detectors.mhv import MHVDetector
from src.analysis.bbma.detectors.momentum import MomentumDetector
from src.analysis.bbma.detectors.reentry import ReentryDetector
from src.analysis.bbma.validation.orchestrator import ValidationOrchestrator
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBands, BollingerBandsResult

ANALYSIS_TIME = datetime(2026, 7, 15, 12, 0, tzinfo=UTC)


def _identity(*, timestamp: datetime = ANALYSIS_TIME) -> BBMAContextIdentity:
    return BBMAContextIdentity(
        "EURUSD",
        "M15",
        timestamp,
        "bbma-rules-1.0.0",
    )


def _bands() -> BollingerBandsResult:
    return BollingerBandsResult(
        values=100.0,
        lower_band=90.0,
        middle_band=100.0,
        upper_band=110.0,
        band_width=20.0,
        percent_b=0.5,
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )


def _context(
    *,
    identity: BBMAContextIdentity | None = None,
    bar_completed: bool = True,
    snapshot_id: str = "indicator-snapshot-001",
    evidence_ids: Iterable[str] = (
        "ema.values",
        "bollinger_bands.upper_band",
        "bollinger_bands.lower_band",
        "momentum.values",
    ),
) -> BBMAContext:
    return BBMAContext(
        identity=identity or _identity(),
        bar_completed=bar_completed,
        indicator_snapshot_id=snapshot_id,
        candle=CompletedCandle(99.0, 102.0, 98.0, 101.0),
        reference_value=101.0,
        bollinger_bands=_bands(),
        ema=IndicatorResult(
            values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME
        ),
        momentum=IndicatorResult(
            values=2.5, bars_processed=20, timestamp=ANALYSIS_TIME
        ),
        evidence_ids=evidence_ids,
    )


def _malformed_context(**changes: object) -> BBMAContext:
    values: dict[str, object] = {
        "identity": _identity(),
        "bar_completed": True,
        "indicator_snapshot_id": "snapshot-1",
        "candle": CompletedCandle(99.0, 102.0, 98.0, 101.0),
        "reference_value": 101.0,
        "bollinger_bands": _bands(),
        "ema": IndicatorResult(
            values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME
        ),
        "momentum": IndicatorResult(
            values=2.5, bars_processed=20, timestamp=ANALYSIS_TIME
        ),
        "evidence_ids": ("ema.values",),
    }
    values.update(changes)
    return BBMAContext(**values)


def _with_malformed_field(
    result: IndicatorResult, field: str, value: object
) -> IndicatorResult:
    """Bypass the weaker upstream boundary to test BBMAContext defensively."""
    object.__setattr__(result, field, value)
    return result


def test_valid_construction_retains_exact_indicator_results() -> None:
    """The contract stores caller-owned results without replacement."""
    bands = _bands()
    ema = IndicatorResult(
        values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME
    )
    momentum = IndicatorResult(
        values=2.5, bars_processed=20, timestamp=ANALYSIS_TIME
    )
    context = BBMAContext(
        _identity(),
        True,
        "snapshot-1",
        CompletedCandle(99.0, 102.0, 98.0, 101.0),
        101.0,
        bands,
        ema,
        momentum,
        ("ema.values",),
    )
    assert context.identity == _identity()
    assert context.bollinger_bands is bands
    assert context.ema is ema
    assert context.momentum is momentum


def test_context_and_candle_are_frozen_and_slotted() -> None:
    """Neither public contract exposes mutable instance attributes."""
    context = _context()
    assert not hasattr(context, "__dict__")
    assert not hasattr(context.candle, "__dict__")
    context_field = "reference_value"
    candle_field = "close"
    with pytest.raises(FrozenInstanceError):
        setattr(context, context_field, 99.0)
    with pytest.raises(FrozenInstanceError):
        setattr(context.candle, candle_field, 99.0)


def test_equivalent_inputs_have_structural_equality_and_deterministic_repr() -> None:
    """Independent equivalent construction has stable value semantics."""
    first = _context()
    second = _context()
    assert first == second
    assert repr(first) == repr(second)
    assert "indicator-snapshot-001" in repr(first)


def test_evidence_inventory_is_trimmed_sorted_and_detached_from_input() -> None:
    """Caller mutation cannot alter the normalized evidence tuple."""
    supplied = [" z.evidence ", "a.evidence"]
    context = _context(evidence_ids=supplied)
    supplied.append("later.evidence")
    assert context.evidence_ids == ("a.evidence", "z.evidence")
    assert isinstance(context.evidence_ids, tuple)


def test_duplicate_and_empty_evidence_identifiers_are_rejected() -> None:
    """Normalization never silently drops ambiguous or blank identifiers."""
    with pytest.raises(
        ValueError, match="evidence identifiers must not contain duplicates"
    ):
        _context(evidence_ids=("ema.values", " ema.values "))
    with pytest.raises(
        ValueError, match="evidence identifiers must not be empty"
    ):
        _context(evidence_ids=("ema.values", "  "))


@pytest.mark.parametrize("snapshot_id", ["", "   "])
def test_empty_indicator_snapshot_identifier_is_rejected(snapshot_id: str) -> None:
    """Replay identity must be explicit and non-empty."""
    with pytest.raises(ValueError, match="indicator_snapshot_id must not be empty"):
        _context(snapshot_id=snapshot_id)


def test_snapshot_identifier_is_normalized_deterministically() -> None:
    """Normalization trims only surrounding whitespace and uses no generated ID."""
    assert _context(snapshot_id=" snapshot-A ").indicator_snapshot_id == "snapshot-A"


def test_completed_bar_contract_rejects_incomplete_state() -> None:
    """A unified analysis point never silently assumes bar completion."""
    with pytest.raises(ValueError, match="BBMAContext requires a completed bar"):
        _context(bar_completed=False)


def test_identity_timestamp_must_be_timezone_aware_utc() -> None:
    """The aggregate strengthens aware identity timestamps to UTC."""
    with pytest.raises(ValueError, match="timezone-aware"):
        _identity(timestamp=datetime(2026, 7, 15, 12, 0))
    bangkok = timezone(timedelta(hours=7))
    with pytest.raises(ValueError, match="identity timestamp must use UTC"):
        _context(identity=_identity(timestamp=ANALYSIS_TIME.astimezone(bangkok)))


def test_context_is_intentionally_unhashable() -> None:
    """Borrowed indicator results are not represented as hash-safe snapshots."""
    context = _context()
    assert not isinstance(context, Hashable)
    with pytest.raises(TypeError, match="unhashable type"):
        hash(context)


@pytest.mark.parametrize("bar_completed", [0, 1])
def test_completed_bar_rejects_integer_bool_subclasses(
    bar_completed: int,
) -> None:
    """Integer truthiness cannot substitute for the explicit boolean contract."""
    with pytest.raises(ValueError, match="bar_completed must be a bool"):
        _malformed_context(bar_completed=bar_completed)


def test_snapshot_identifier_rejects_wrong_type() -> None:
    """Snapshot identity never relies on implicit string conversion."""
    with pytest.raises(ValueError, match="indicator_snapshot_id must be a string"):
        _malformed_context(indicator_snapshot_id=1)


@pytest.mark.parametrize(
    "evidence_ids",
    ["ABC", [1], None],
)
def test_evidence_inventory_rejects_malformed_container_boundaries(
    evidence_ids: object,
) -> None:
    """Malformed inventories fail with deterministic contract errors."""
    message = (
        "evidence identifiers must be strings"
        if isinstance(evidence_ids, list)
        else "evidence_ids must be a non-string iterable"
    )
    with pytest.raises(ValueError, match=message):
        _malformed_context(evidence_ids=evidence_ids)


def test_identity_and_candle_reject_wrong_contract_types() -> None:
    """Required aggregate contracts are validated before they are retained."""
    with pytest.raises(ValueError, match="identity must be a BBMAContextIdentity"):
        _malformed_context(identity=object())
    with pytest.raises(ValueError, match="candle must be a CompletedCandle"):
        _malformed_context(candle=object())


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("bollinger_bands", "BollingerBandsResult or None"),
        ("ema", "ema must be an IndicatorResult or None"),
        ("momentum", "momentum must be an IndicatorResult or None"),
    ],
)
def test_indicator_fields_reject_wrong_result_types(
    field: str,
    message: str,
) -> None:
    """Each optional result slot accepts only its established result contract."""
    with pytest.raises(ValueError, match=message):
        _malformed_context(**{field: object()})


@pytest.mark.parametrize("reference_value", [True, "101.0", object()])
def test_reference_value_rejects_unsupported_values(
    reference_value: object,
) -> None:
    """Only project-compatible real scalars are normalized to float."""
    with pytest.raises(ValueError, match="reference_value must be a real number"):
        _malformed_context(reference_value=reference_value)


def test_reference_value_accepts_project_compatible_real_scalar() -> None:
    """Supported integral real input is normalized without weakening output type."""
    context = _malformed_context(reference_value=101)
    assert context.reference_value == 101.0
    assert isinstance(context.reference_value, float)


def test_repeated_construction_is_deterministic() -> None:
    """No clock, randomness, or process identity contributes to the context."""
    results = tuple(_context() for _ in range(3))
    assert results[0] == results[1] == results[2]


def test_construction_invokes_no_detector_or_validation_orchestrator() -> None:
    """The aggregate remains a data contract without pipeline behavior."""
    with (
        patch.object(ExtremeDetector, "detect") as extreme,
        patch.object(MomentumDetector, "detect") as momentum,
        patch.object(MHVDetector, "detect") as mhv,
        patch.object(ReentryDetector, "detect") as reentry,
        patch.object(ValidationOrchestrator, "validate") as validate,
    ):
        _context()
    for collaborator in (extreme, momentum, mhv, reentry, validate):
        collaborator.assert_not_called()


def test_construction_performs_no_indicator_calculation() -> None:
    """Existing result objects are retained without invoking an indicator."""
    with patch.object(BollingerBands, "calculate") as calculate:
        _context()
    calculate.assert_not_called()


def test_context_accepts_missing_optional_results_without_repair() -> None:
    """Availability policy remains deferred rather than inferred by the contract."""
    context = BBMAContext(
        _identity(),
        True,
        "snapshot-missing-results",
        CompletedCandle(99.0, 102.0, 98.0, 101.0),
        101.0,
        None,
        None,
        None,
        (),
    )
    assert context.bollinger_bands is None
    assert context.ema is None
    assert context.momentum is None


@pytest.mark.parametrize(
    ("field", "result"),
    [
        ("bollinger_bands", replace(_bands(), is_valid=False)),
        (
            "ema",
            IndicatorResult(
                values=100.0,
                bars_processed=20,
                timestamp=ANALYSIS_TIME,
                is_valid=False,
            ),
        ),
        (
            "momentum",
            IndicatorResult(
                values=2.5,
                bars_processed=20,
                timestamp=ANALYSIS_TIME,
                is_valid=False,
            ),
        ),
    ],
)
def test_unsuccessful_indicator_results_are_rejected(
    field: str,
    result: IndicatorResult,
) -> None:
    """Every supplied result must report successful execution."""
    with pytest.raises(ValueError, match=rf"{field} result must be successful"):
        _malformed_context(**{field: result})


def test_indicator_execution_errors_are_rejected_before_validity() -> None:
    """Error-bearing results cannot enter the authoritative input boundary."""
    result = IndicatorResult(
        values=100.0,
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
        is_valid=False,
        errors=("UPSTREAM_FAILURE",),
    )
    with pytest.raises(ValueError, match="ema result must not contain errors"):
        _malformed_context(ema=result)


@pytest.mark.parametrize("field", ["bollinger_bands", "ema", "momentum"])
def test_indicator_timestamps_must_match_context_identity(field: str) -> None:
    """All supplied results identify the same exact analysis point."""
    misaligned = ANALYSIS_TIME + timedelta(seconds=1)
    if field == "bollinger_bands":
        result: IndicatorResult = replace(_bands(), timestamp=misaligned)
    else:
        result = IndicatorResult(
            values=100.0,
            bars_processed=20,
            timestamp=misaligned,
        )
    with pytest.raises(ValueError, match=rf"{field} timestamp must match"):
        _malformed_context(**{field: result})


def test_results_must_represent_completed_calculations() -> None:
    """A completed context cannot contain a zero-bar indicator result."""
    result = IndicatorResult(
        values=100.0,
        bars_processed=0,
        timestamp=ANALYSIS_TIME,
    )
    with pytest.raises(ValueError, match="completed calculation"):
        _malformed_context(ema=result)


def test_results_must_share_minimum_input_alignment_bar_count() -> None:
    """Available metadata establishes only minimum input alignment."""
    result = IndicatorResult(
        values=100.0,
        bars_processed=21,
        timestamp=ANALYSIS_TIME,
    )
    with pytest.raises(ValueError, match="must share bars_processed"):
        _malformed_context(ema=result)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_reference_and_candle_values_must_be_finite(value: float) -> None:
    """Non-finite direct market inputs are rejected deterministically."""
    with pytest.raises(ValueError, match="reference_value must be finite"):
        _malformed_context(reference_value=value)
    with pytest.raises(ValueError, match="candle close must be finite"):
        CompletedCandle(99.0, 102.0, 98.0, value)


@pytest.mark.parametrize(
    "values",
    [float("nan"), (1.0, float("inf"))],
)
def test_indicator_values_must_be_finite(values: object) -> None:
    """Scalar and series outputs are scanned without calculation or repair."""
    result = IndicatorResult(
        values=values,
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )
    with pytest.raises(ValueError, match="ema.values must contain only finite"):
        _malformed_context(ema=result)


def test_indicator_execution_time_must_be_finite() -> None:
    """Execution metadata cannot introduce a non-finite context value."""
    result = IndicatorResult(
        values=100.0,
        execution_time=float("nan"),
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )
    with pytest.raises(ValueError, match="ema execution_time must be finite"):
        _malformed_context(ema=result)


@pytest.mark.parametrize("bars_processed", [True, False, 1.5, "20"])
def test_bars_processed_requires_an_exact_integer(bars_processed: object) -> None:
    result = _with_malformed_field(
        IndicatorResult(values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME),
        "bars_processed",
        bars_processed,
    )
    with pytest.raises(ValueError, match="ema bars_processed must be an int"):
        _malformed_context(ema=result)


def test_result_timestamp_requires_utc_before_instant_comparison() -> None:
    bangkok = timezone(timedelta(hours=7))
    non_utc_same_instant = replace(
        IndicatorResult(values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME),
        timestamp=ANALYSIS_TIME.astimezone(bangkok),
    )
    with pytest.raises(ValueError, match="ema timestamp must use UTC"):
        _malformed_context(ema=non_utc_same_instant)

    malformed = replace(non_utc_same_instant, timestamp="2026-07-15T12:00:00Z")
    with pytest.raises(ValueError, match="ema timestamp must be a datetime"):
        _malformed_context(ema=malformed)


@pytest.mark.parametrize("execution_time", [True, "0.1", object()])
def test_execution_time_rejects_malformed_values(execution_time: object) -> None:
    result = _with_malformed_field(
        IndicatorResult(values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME),
        "execution_time",
        execution_time,
    )
    with pytest.raises(ValueError, match="execution_time must be a real number"):
        _malformed_context(ema=result)


def test_is_valid_requires_an_exact_boolean() -> None:
    result = replace(
        IndicatorResult(values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME),
        is_valid=1,
    )
    with pytest.raises(ValueError, match="ema is_valid must be a bool"):
        _malformed_context(ema=result)


@pytest.mark.parametrize("values", [{"value": 1.0}, iter((1.0,)), {1.0}])
def test_indicator_values_reject_unsupported_iterables(values: object) -> None:
    result = IndicatorResult(
        values=values, bars_processed=20, timestamp=ANALYSIS_TIME
    )
    with pytest.raises(ValueError, match="numeric scalar or series"):
        _malformed_context(ema=result)


def test_indicator_values_reject_nested_series() -> None:
    result = IndicatorResult(
        values=((1.0,),), bars_processed=20, timestamp=ANALYSIS_TIME
    )
    with pytest.raises(ValueError, match="only numeric scalars"):
        _malformed_context(ema=result)


def test_signals_require_a_mapping() -> None:
    result = replace(
        IndicatorResult(values=100.0, bars_processed=20, timestamp=ANALYSIS_TIME),
        signals=[("score", 1.0)],
    )
    with pytest.raises(ValueError, match="ema signals must be a mapping"):
        _malformed_context(ema=result)


@pytest.mark.parametrize("signal_value", [True, 1, 1.5])
def test_signals_accept_boolean_and_finite_numeric_values(
    signal_value: object,
) -> None:
    result = IndicatorResult(
        values=100.0,
        signals={"metadata": signal_value},
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )
    assert _malformed_context(ema=result).ema is result


def test_signals_reject_non_numeric_metadata() -> None:
    result = IndicatorResult(
        values=100.0,
        signals={"metadata": "high"},
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )
    with pytest.raises(ValueError, match="numeric or boolean value"):
        _malformed_context(ema=result)


def test_indicator_signal_values_must_be_finite() -> None:
    """Numeric diagnostic signal values are part of finite result validation."""
    result = IndicatorResult(
        values=100.0,
        signals={"unstable": float("nan")},
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )
    with pytest.raises(ValueError, match="ema.signals.*finite"):
        _malformed_context(ema=result)


def test_bollinger_fields_must_be_finite_and_ordered() -> None:
    """Bands retain supplied values but must satisfy their structural contract."""
    non_finite = replace(_bands(), upper_band=float("nan"))
    with pytest.raises(ValueError, match="upper_band must contain only finite"):
        _malformed_context(bollinger_bands=non_finite)
    unordered = replace(
        _bands(),
        lower_band=105.0,
        middle_band=100.0,
        upper_band=95.0,
    )
    with pytest.raises(ValueError, match="lower <= middle <= upper"):
        _malformed_context(bollinger_bands=unordered)
    unordered_series = replace(
        _bands(),
        values=(100.0, 100.0),
        lower_band=(105.0, 90.0),
        middle_band=(100.0, 100.0),
        upper_band=(110.0, 110.0),
    )
    with pytest.raises(ValueError, match="lower <= middle <= upper"):
        _malformed_context(bollinger_bands=unordered_series)
    unequal_series = replace(
        _bands(),
        values=(100.0, 100.0),
        lower_band=(90.0,),
        middle_band=(100.0, 100.0),
        upper_band=(110.0, 110.0),
    )
    with pytest.raises(ValueError, match="series must have equal lengths"):
        _malformed_context(bollinger_bands=unequal_series)


def test_bollinger_values_must_mirror_middle_band() -> None:
    malformed = replace(_bands(), values=99.0)
    with pytest.raises(ValueError, match="values must equal middle_band"):
        _malformed_context(bollinger_bands=malformed)


@pytest.mark.parametrize(
    "changes",
    [
        {"lower_band": [90.0]},
        {"middle_band": (100.0,), "values": 100.0},
        {"upper_band": ((110.0,),)},
    ],
)
def test_bollinger_rejects_malformed_scalar_series_combinations(
    changes: dict[str, object],
) -> None:
    malformed = replace(_bands(), **changes)
    with pytest.raises(ValueError):
        _malformed_context(bollinger_bands=malformed)


@pytest.mark.parametrize(
    "candle",
    [
        CompletedCandle(98.0, 98.0, 98.0, 98.0),
        CompletedCandle(99.0, 102.0, 98.0, 101.0),
    ],
)
def test_valid_completed_candle_boundaries_are_accepted(
    candle: CompletedCandle,
) -> None:
    """Equal boundaries and ordinary ordered OHLC values remain valid."""
    context = _malformed_context(candle=candle)
    assert context.candle is candle


def test_completed_candle_rejects_invalid_ohlc_order() -> None:
    """A completed bar must be internally consistent before retention."""
    with pytest.raises(ValueError, match="high must be greater"):
        CompletedCandle(100.0, 90.0, 110.0, 100.0)
    with pytest.raises(ValueError, match="open must be within"):
        CompletedCandle(111.0, 110.0, 90.0, 100.0)
    with pytest.raises(ValueError, match="close must be within"):
        CompletedCandle(100.0, 110.0, 90.0, 111.0)


def test_result_contract_has_no_timeframe_or_snapshot_metadata() -> None:
    """Unsupported alignment dimensions are not inferred by BBMAContext."""
    result = IndicatorResult(
        values=100.0,
        bars_processed=20,
        timestamp=ANALYSIS_TIME,
    )
    assert not hasattr(result, "timeframe")
    assert not hasattr(result, "snapshot_id")
