"""Canonical immutable contracts shared by the BBMA analysis layer."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol, TypedDict, runtime_checkable

BBMA_CONTRACT_VERSION = "1.0.0"


class Direction(StrEnum):
    """Represent a directional analysis classification, not an order."""

    BUY = "buy"
    SELL = "sell"
    NEUTRAL = "neutral"


class SignalState(StrEnum):
    """Represent the availability and detection state of one setup."""

    DETECTED = "detected"
    NOT_DETECTED = "not_detected"
    UNAVAILABLE = "unavailable"


class LegacyBBMASignalPayload(TypedDict):
    """Define required fields accepted from pre-versioning signal payloads."""

    state: str
    direction: str
    rule_ids: list[str]
    evidence_ids: list[str]
    reasons: list[str]


class BBMASignalPayload(LegacyBBMASignalPayload):
    """Define the current versioned JSON-compatible detector signal payload."""

    contract_version: str


@runtime_checkable
class BBMASignal(Protocol):
    """Describe the versioned immutable fields exposed by every detector signal."""

    @property
    def contract_version(self) -> str: ...

    @property
    def state(self) -> SignalState: ...

    @property
    def direction(self) -> Direction: ...

    @property
    def rule_ids(self) -> tuple[str, ...]: ...

    @property
    def evidence_ids(self) -> tuple[str, ...]: ...

    @property
    def reasons(self) -> tuple[str, ...]: ...


@dataclass(frozen=True, slots=True)
class BBMAContextIdentity:
    """Identify one aligned BBMA analysis context without market calculations."""

    instrument: str
    timeframe: str
    timestamp: datetime
    configuration_version: str
    contract_version: str = BBMA_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Validate stable identity and timezone-aware timestamp fields."""
        for name, value in (
            ("instrument", self.instrument),
            ("timeframe", self.timeframe),
            ("configuration_version", self.configuration_version),
        ):
            if not value.strip():
                raise ValueError(f"{name} must not be blank.")
        validate_contract_version(self.contract_version)
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware.")


@runtime_checkable
class BBMAContext(Protocol):
    """Describe detector contexts carrying optional shared identity metadata."""

    @property
    def identity(self) -> BBMAContextIdentity | None: ...


class ReasonCode:
    """Centralize stable detector reason identifiers."""

    DIRECTION_CONFLICT = "DIRECTION_CONFLICT"
    DOJI_CANDLE = "DOJI_CANDLE"
    INVALID_BOLLINGER_BAND_ORDER = "INVALID_BOLLINGER_BAND_ORDER"
    INVALID_CANDLE_ORDER = "INVALID_CANDLE_ORDER"
    INVALID_CANDLE_RANGE = "INVALID_CANDLE_RANGE"
    INVALID_CANDLE_VALUE = "INVALID_CANDLE_VALUE"
    MISSING_OR_INVALID_BOLLINGER_RESULT = "MISSING_OR_INVALID_BOLLINGER_RESULT"
    MISSING_OR_INVALID_EMA_RESULT = "MISSING_OR_INVALID_EMA_RESULT"
    ZERO_CANDLE_RANGE = "ZERO_CANDLE_RANGE"


class EvidenceId:
    """Centralize evidence identifiers shared by multiple detectors."""

    CANDLE_OPEN = "candle.open"
    CANDLE_HIGH = "candle.high"
    CANDLE_LOW = "candle.low"
    CANDLE_CLOSE = "candle.close"
    BOLLINGER_LOWER = "bollinger_bands.lower_band"
    BOLLINGER_MIDDLE = "bollinger_bands.middle_band"
    BOLLINGER_UPPER = "bollinger_bands.upper_band"
    EMA_VALUES = "ema.values"


def validate_contract_version(contract_version: str) -> None:
    """Validate the supported BBMA contract major version."""
    parts = contract_version.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise ValueError("contract_version must use semantic versioning.")
    if int(parts[0]) != 1:
        raise ValueError("unsupported BBMA contract major version.")


def payload_contract_version(payload: Mapping[str, object]) -> str:
    """Return a validated explicit version or the canonical legacy default."""
    value = payload.get("contract_version", BBMA_CONTRACT_VERSION)
    if not isinstance(value, str):
        raise ValueError("contract_version must be a string.")
    validate_contract_version(value)
    return value


def validate_signal_contract(
    *,
    contract_version: str,
    state: SignalState,
    direction: Direction,
    rule_ids: tuple[str, ...],
) -> None:
    """Enforce invariants common to every detector signal."""
    validate_contract_version(contract_version)
    if state is SignalState.DETECTED and direction is Direction.NEUTRAL:
        raise ValueError("detected BBMA signals require a non-neutral direction.")
    if state is not SignalState.DETECTED and direction is not Direction.NEUTRAL:
        raise ValueError("non-detected BBMA signals require neutral direction.")
    if not rule_ids:
        raise ValueError("BBMA signals require at least one rule identifier.")


__all__ = [
    "BBMA_CONTRACT_VERSION",
    "BBMAContext",
    "BBMAContextIdentity",
    "BBMASignal",
    "BBMASignalPayload",
    "Direction",
    "EvidenceId",
    "LegacyBBMASignalPayload",
    "ReasonCode",
    "SignalState",
    "payload_contract_version",
    "validate_contract_version",
    "validate_signal_contract",
]
