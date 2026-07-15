"""Versioned external serialization envelope for BBMA validation results."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, cast

from src.analysis.bbma.contracts import (
    BBMA_CONTRACT_VERSION,
    BBMASignal,
    validate_contract_version,
)
from src.analysis.bbma.detectors.extreme import ExtremeSignal
from src.analysis.bbma.detectors.mhv import MHVSignal
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.detectors.reentry import ReentrySignal

from .base import ValidationFinding, ValidationSeverity
from .result import ValidationResult, ValidationStatus


class SignalType(StrEnum):
    """Identify serialized detector signal contracts without class names."""

    EXTREME = "EXTREME"
    MOMENTUM = "MOMENTUM"
    MHV = "MHV"
    REENTRY = "REENTRY"


@dataclass(frozen=True, slots=True)
class ValidationResultEnvelope:
    """Carry version metadata outside the frozen runtime result contract."""

    result: ValidationResult
    contract_version: str = BBMA_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Reject incompatible envelopes without changing the runtime result."""
        if not isinstance(self.result, ValidationResult):
            raise ValueError("result must be a ValidationResult.")
        if not isinstance(self.contract_version, str):
            raise ValueError("contract_version must be a string.")
        validate_contract_version(self.contract_version)

    def to_dict(self) -> dict[str, object]:
        """Return JSON-compatible primitives with only authoritative fields."""
        return {
            "contract_version": self.contract_version,
            "result": {
                "status": self.result.status.value,
                "accepted_signals": [
                    _serialize_signal(signal)
                    for signal in self.result.accepted_signals
                ],
                "rejected_signals": [
                    _serialize_signal(signal)
                    for signal in self.result.rejected_signals
                ],
                "findings": [
                    {
                        "code": finding.code,
                        "severity": finding.severity.value,
                        "subject_id": finding.subject_id,
                    }
                    for finding in self.result.findings
                ],
            },
        }

    def to_json(self) -> str:
        """Emit canonical deterministic JSON for transport or persistence."""
        return json.dumps(
            self.to_dict(),
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        )

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> ValidationResultEnvelope:
        """Deserialize known fields and ignore supported optional additions."""
        try:
            version_value = payload.get("contract_version", BBMA_CONTRACT_VERSION)
            if not isinstance(version_value, str):
                raise ValueError("contract_version must be a string.")
            validate_contract_version(version_value)
            result_payload = _mapping(payload["result"], "result")
            accepted_signals = _deserialize_signals(
                result_payload.get("accepted_signals", []),
                "accepted_signals",
            )
            rejected_signals = _deserialize_signals(
                result_payload.get("rejected_signals", []),
                "rejected_signals",
            )
            if _signal_keys(accepted_signals) & _signal_keys(rejected_signals):
                raise ValueError(
                    "a signal cannot be both accepted and rejected."
                )
            result = ValidationResult(
                status=ValidationStatus(_string(result_payload["status"], "status")),
                accepted_signals=accepted_signals,
                rejected_signals=rejected_signals,
                findings=_deserialize_findings(result_payload.get("findings", [])),
            )
        except (KeyError, TypeError) as error:
            raise ValueError("invalid validation result envelope.") from error
        return cls(result=result, contract_version=version_value)

    @classmethod
    def from_json(cls, payload: str) -> ValidationResultEnvelope:
        """Parse a JSON object and reapply every runtime result invariant."""
        try:
            decoded = json.loads(payload)
        except (json.JSONDecodeError, TypeError) as error:
            raise ValueError("invalid validation result JSON.") from error
        return cls.from_dict(_mapping(decoded, "envelope"))


def _serialize_signal(signal: BBMASignal) -> dict[str, object]:
    signal_type: SignalType
    payload: Mapping[str, object]
    if isinstance(signal, ExtremeSignal):
        signal_type = SignalType.EXTREME
        payload = signal.to_dict()
    elif isinstance(signal, MomentumSignal):
        signal_type = SignalType.MOMENTUM
        payload = signal.to_dict()
    elif isinstance(signal, MHVSignal):
        signal_type = SignalType.MHV
        payload = signal.to_dict()
    elif isinstance(signal, ReentrySignal):
        signal_type = SignalType.REENTRY
        payload = signal.to_dict()
    else:
        raise ValueError("unsupported BBMA signal type.")
    return {"signal_type": signal_type.value, "payload": dict(payload)}


def _deserialize_signals(value: object, field: str) -> tuple[BBMASignal, ...]:
    entries = _list(value, field)
    return tuple(_deserialize_signal(_mapping(entry, field)) for entry in entries)


def _deserialize_signal(entry: Mapping[str, object]) -> BBMASignal:
    signal_type = SignalType(_string(entry["signal_type"], "signal_type"))
    payload = _mapping(entry["payload"], "payload")
    typed_payload = cast(Any, payload)
    if signal_type is SignalType.EXTREME:
        return ExtremeSignal.from_dict(typed_payload)
    if signal_type is SignalType.MOMENTUM:
        return MomentumSignal.from_dict(typed_payload)
    if signal_type is SignalType.MHV:
        return MHVSignal.from_dict(typed_payload)
    return ReentrySignal.from_dict(typed_payload)


def _signal_keys(signals: tuple[BBMASignal, ...]) -> frozenset[str]:
    """Return stable semantic keys without using runtime object identity."""
    return frozenset(
        json.dumps(
            _serialize_signal(signal),
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        )
        for signal in signals
    )


def _deserialize_findings(value: object) -> tuple[ValidationFinding, ...]:
    entries = _list(value, "findings")
    return tuple(
        ValidationFinding(
            code=_string(finding["code"], "code"),
            severity=ValidationSeverity(
                _string(finding["severity"], "severity")
            ),
            subject_id=_string(finding.get("subject_id", ""), "subject_id"),
        )
        for finding in (_mapping(entry, "finding") for entry in entries)
    )


def _mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be an object.")
    if not all(isinstance(key, str) for key in value):
        raise ValueError(f"{field} keys must be strings.")
    return cast(Mapping[str, object], value)


def _list(value: object, field: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{field} must be an array.")
    return value


def _string(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string.")
    return value


__all__ = ["SignalType", "ValidationResultEnvelope"]
