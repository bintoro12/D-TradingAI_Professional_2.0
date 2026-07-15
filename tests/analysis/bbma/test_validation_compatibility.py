"""SDS-103 validation envelope backward-compatibility tests."""

from __future__ import annotations

import copy
from dataclasses import FrozenInstanceError

import pytest

from src.analysis.bbma.contracts import BBMA_CONTRACT_VERSION, Direction, SignalState
from src.analysis.bbma.detectors.extreme import ExtremeSignal
from src.analysis.bbma.detectors.mhv import MHVSignal
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.detectors.reentry import ReentrySignal
from src.analysis.bbma.validation.base import ValidationFinding, ValidationSeverity
from src.analysis.bbma.validation.result import ValidationResult, ValidationStatus
from src.analysis.bbma.validation.serialization import (
    SignalType,
    ValidationResultEnvelope,
)


def _envelope() -> ValidationResultEnvelope:
    signal = MomentumSignal(
        SignalState.DETECTED,
        Direction.BUY,
        ("momentum-v1",),
        ("momentum.values",),
    )
    finding = ValidationFinding(
        "UNKNOWN_OPTIONAL_CODE",
        ValidationSeverity.WARNING,
        "momentum-v1",
    )
    return ValidationResultEnvelope(
        ValidationResult(
            ValidationStatus.WARNING,
            accepted_signals=(signal,),
            findings=(finding,),
        )
    )


def test_supported_major_and_unknown_optional_fields_are_compatible() -> None:
    """Same-major payload additions do not affect authoritative fields."""
    payload = _envelope().to_dict()
    payload["contract_version"] = "1.9.7"
    payload["future_envelope_field"] = {"ignored": True}
    result = payload["result"]
    assert isinstance(result, dict)
    result["future_result_field"] = [1, 2, 3]
    accepted = result["accepted_signals"]
    assert isinstance(accepted, list)
    accepted[0]["future_wrapper_field"] = "ignored"
    accepted[0]["payload"]["future_signal_field"] = "ignored"
    findings = result["findings"]
    assert isinstance(findings, list)
    findings[0]["future_finding_field"] = "ignored"
    restored = ValidationResultEnvelope.from_dict(payload)
    assert restored.contract_version == "1.9.7"
    assert restored.result == _envelope().result


@pytest.mark.parametrize("version", ["2.0.0", "0.9.0", "bad", "1.0", 1])
def test_unsupported_or_malformed_envelope_versions_are_rejected(
    version: object,
) -> None:
    """The envelope accepts only semantic versions in the supported major."""
    payload = _envelope().to_dict()
    payload["contract_version"] = version
    with pytest.raises(ValueError):
        ValidationResultEnvelope.from_dict(payload)


def test_version_absent_legacy_envelope_uses_canonical_version() -> None:
    """Version omission retains the established BBMA legacy convention."""
    payload = _envelope().to_dict()
    del payload["contract_version"]
    restored = ValidationResultEnvelope.from_dict(payload)
    assert restored.contract_version == BBMA_CONTRACT_VERSION
    assert restored.result == _envelope().result


def test_unknown_finding_code_is_retained_for_audit() -> None:
    """Compatibility never filters machine-stable codes it does not know."""
    restored = ValidationResultEnvelope.from_json(_envelope().to_json()).result
    assert restored.warnings == ("UNKNOWN_OPTIONAL_CODE",)


def test_invalid_or_unknown_signal_discriminator_is_rejected() -> None:
    """Only the four architecture-approved discriminators are accepted."""
    payload = _envelope().to_dict()
    changed = copy.deepcopy(payload)
    result = changed["result"]
    assert isinstance(result, dict)
    accepted = result["accepted_signals"]
    assert isinstance(accepted, list)
    accepted[0]["signal_type"] = "UNKNOWN"
    with pytest.raises(ValueError):
        ValidationResultEnvelope.from_dict(changed)


def test_public_discriminator_values_remain_stable() -> None:
    """Serialized signal categories are stable data rather than class names."""
    assert tuple(member.value for member in SignalType) == (
        "EXTREME",
        "MOMENTUM",
        "MHV",
        "REENTRY",
    )


def test_heterogeneous_partitions_preserve_type_order_and_contract_fields() -> None:
    """Accepted and rejected detector contracts round-trip without mixing."""
    extreme = ExtremeSignal(
        SignalState.DETECTED,
        Direction.BUY,
        ("extreme-v1",),
        ("bollinger.lower",),
        contract_version="1.2.3",
    )
    reentry = ReentrySignal(
        SignalState.DETECTED,
        Direction.SELL,
        ("reentry-v1",),
        ("ema.values",),
        "prior-state-42",
        contract_version="1.4.5",
    )
    momentum = MomentumSignal(
        SignalState.DETECTED,
        Direction.BUY,
        ("momentum-v1",),
        ("momentum.values",),
        contract_version="1.6.7",
    )
    mhv = MHVSignal(
        SignalState.DETECTED,
        Direction.SELL,
        ("mhv-v1",),
        ("candle.close",),
        contract_version="1.8.9",
    )
    finding = ValidationFinding(
        "PARTIAL_REJECTION",
        ValidationSeverity.REJECTION,
        "momentum-v1",
    )
    envelope = ValidationResultEnvelope(
        ValidationResult(
            ValidationStatus.REJECTED,
            accepted_signals=(extreme, reentry),
            rejected_signals=(momentum, mhv),
            findings=(finding,),
        )
    )
    restored = ValidationResultEnvelope.from_json(envelope.to_json()).result
    assert tuple(type(signal) for signal in restored.accepted_signals) == (
        ExtremeSignal,
        ReentrySignal,
    )
    assert tuple(type(signal) for signal in restored.rejected_signals) == (
        MomentumSignal,
        MHVSignal,
    )
    assert restored == envelope.result
    assert restored.accepted_signals[1].prior_state_id == "prior-state-42"
    assert tuple(
        signal.contract_version
        for signal in restored.accepted_signals + restored.rejected_signals
    ) == ("1.2.3", "1.4.5", "1.6.7", "1.8.9")


def test_equivalent_envelopes_have_identical_canonical_bytes() -> None:
    """Semantic equality does not depend on runtime object identity."""
    first = _envelope()
    second = ValidationResultEnvelope.from_dict(copy.deepcopy(first.to_dict()))
    assert first is not second
    assert first.result.accepted_signals[0] is not second.result.accepted_signals[0]
    assert first.to_json().encode() == second.to_json().encode()


def test_semantic_partition_overlap_is_rejected() -> None:
    """Logical overlap is invalid even when deserialization creates new objects."""
    payload = _envelope().to_dict()
    result = payload["result"]
    assert isinstance(result, dict)
    result["status"] = "rejected"
    result["rejected_signals"] = copy.deepcopy(result["accepted_signals"])
    with pytest.raises(ValueError, match="both accepted and rejected"):
        ValidationResultEnvelope.from_dict(payload)


@pytest.mark.parametrize("version", [None, 1, object(), "bad", "2.0.0"])
def test_malformed_direct_envelope_construction_raises_value_error(
    version: object,
) -> None:
    """Every malformed direct version fails immediately and consistently."""
    with pytest.raises(ValueError):
        ValidationResultEnvelope(
            ValidationResult(ValidationStatus.ACCEPTED),
            version,  # type: ignore[arg-type]
        )


def test_envelope_is_frozen_and_slotted() -> None:
    """The external contract has no mutable instance state."""
    envelope = _envelope()
    assert not hasattr(envelope, "__dict__")
    with pytest.raises(FrozenInstanceError):
        envelope.contract_version = "1.0.1"  # type: ignore[misc]
