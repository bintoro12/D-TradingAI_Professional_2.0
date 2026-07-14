"""Contract-conformance tests for the consolidated BBMA detector family."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from src.analysis.bbma.contracts import (
    BBMA_CONTRACT_VERSION,
    BBMAContext,
    BBMAContextIdentity,
    BBMASignal,
    BBMASignalPayload,
    Direction,
    LegacyBBMASignalPayload,
    SignalState,
    validate_contract_version,
)
from src.analysis.bbma.detectors.extreme import (
    Direction as ExtremeDirection,
)
from src.analysis.bbma.detectors.extreme import (
    ExtremeContext,
    ExtremeSignal,
)
from src.analysis.bbma.detectors.mhv import MHVContext, MHVSignal
from src.analysis.bbma.detectors.momentum import (
    Direction as MomentumDirection,
)
from src.analysis.bbma.detectors.momentum import MomentumContext, MomentumSignal
from src.analysis.bbma.detectors.reentry import (
    LegacyReentrySignalPayload,
    ReentryContext,
    ReentrySignal,
    ReentrySignalPayload,
)


def _identity() -> BBMAContextIdentity:
    """Build one stable, aligned context identity."""
    return BBMAContextIdentity(
        instrument="EURUSD",
        timeframe="M15",
        timestamp=datetime(2026, 7, 14, 12, 0, tzinfo=UTC),
        configuration_version="bbma-rules-1.0.0",
    )


def test_all_detectors_reuse_canonical_enums() -> None:
    """Legacy detector import locations resolve to one enum identity."""
    assert ExtremeDirection is Direction
    assert MomentumDirection is Direction


def test_context_identity_is_immutable_versioned_and_validated() -> None:
    """Context identity carries every SDS-102 identity field safely."""
    identity = _identity()
    assert identity.contract_version == BBMA_CONTRACT_VERSION
    with pytest.raises(FrozenInstanceError):
        identity.instrument = "GBPUSD"  # type: ignore[misc]
    with pytest.raises(ValueError, match="timezone-aware"):
        BBMAContextIdentity(
            "EURUSD",
            "M15",
            datetime(2026, 7, 14),
            "bbma-rules-1.0.0",
        )
    with pytest.raises(ValueError, match="blank"):
        BBMAContextIdentity(
            " ",
            "M15",
            datetime(2026, 7, 14, tzinfo=UTC),
            "bbma-rules-1.0.0",
        )


def test_detector_contexts_accept_shared_identity_without_api_breakage() -> None:
    """Every detector context conforms to the shared identity protocol."""
    identity = _identity()
    contexts: tuple[BBMAContext, ...] = (
        ExtremeContext(100.0, None, identity=identity),
        MomentumContext(None, None, identity=identity),
        MHVContext(99.0, 101.0, 98.0, 100.0, None, identity=identity),
        ReentryContext(
            99.0,
            101.0,
            98.0,
            100.0,
            None,
            None,
            Direction.BUY,
            "prior-1",
            1,
            identity,
        ),
    )
    assert all(context.identity is identity for context in contexts)
    assert all(isinstance(context, BBMAContext) for context in contexts)


@pytest.mark.parametrize(
    "signal",
    [
        ExtremeSignal(
            SignalState.DETECTED,
            Direction.BUY,
            ("extreme-v1",),
            ("context.reference_value",),
        ),
        MomentumSignal(
            SignalState.DETECTED,
            Direction.BUY,
            ("momentum-v1",),
            ("momentum.values",),
        ),
        MHVSignal(
            SignalState.DETECTED,
            Direction.BUY,
            ("mhv-v1",),
            ("candle.close",),
        ),
        ReentrySignal(
            SignalState.DETECTED,
            Direction.BUY,
            ("reentry-v1",),
            ("prior_state.id",),
            "prior-1",
        ),
    ],
)
def test_all_signals_conform_to_versioned_protocol(signal: BBMASignal) -> None:
    """Every detector result exposes the canonical versioned fields."""
    assert isinstance(signal, BBMASignal)
    assert signal.contract_version == BBMA_CONTRACT_VERSION
    validate_contract_version(signal.contract_version)


def test_serialized_signals_carry_contract_version() -> None:
    """Serializable detector outputs publish the canonical contract version."""
    signals = (
        ExtremeSignal(SignalState.NOT_DETECTED, Direction.NEUTRAL, ("x",), ()),
        MomentumSignal(SignalState.NOT_DETECTED, Direction.NEUTRAL, ("m",), ()),
        MHVSignal(SignalState.NOT_DETECTED, Direction.NEUTRAL, ("h",), ()),
        ReentrySignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("r",),
            (),
            "prior-1",
        ),
    )
    assert all(
        signal.to_dict()["contract_version"] == BBMA_CONTRACT_VERSION
        for signal in signals
    )


def test_all_signals_deserialize_legacy_payloads_with_canonical_version() -> None:
    """An absent version is treated as the canonical legacy contract version."""
    legacy: LegacyBBMASignalPayload = {
        "state": "detected",
        "direction": "buy",
        "rule_ids": ["legacy-v1"],
        "evidence_ids": ["legacy.evidence"],
        "reasons": ["LEGACY_DETECTED"],
    }
    legacy_reentry: LegacyReentrySignalPayload = {
        **legacy,
        "prior_state_id": "prior-legacy",
    }
    restored = (
        ExtremeSignal.from_dict(legacy),
        MomentumSignal.from_dict(legacy),
        MHVSignal.from_dict(legacy),
        ReentrySignal.from_dict(legacy_reentry),
    )
    assert all(signal.contract_version == BBMA_CONTRACT_VERSION for signal in restored)


@pytest.mark.parametrize("version", ["invalid", "2.0.0"])
def test_all_deserializers_reject_invalid_explicit_versions(version: str) -> None:
    """Every deserializer validates malformed and unsupported explicit versions."""
    payload: BBMASignalPayload = {
        "contract_version": version,
        "state": "not_detected",
        "direction": "neutral",
        "rule_ids": ["rules-v1"],
        "evidence_ids": [],
        "reasons": ["NO_SIGNAL"],
    }
    reentry_payload: ReentrySignalPayload = {
        **payload,
        "prior_state_id": "prior-1",
    }
    with pytest.raises(ValueError, match="version"):
        ExtremeSignal.from_dict(payload)
    with pytest.raises(ValueError, match="version"):
        MomentumSignal.from_dict(payload)
    with pytest.raises(ValueError, match="version"):
        MHVSignal.from_dict(payload)
    with pytest.raises(ValueError, match="version"):
        ReentrySignal.from_dict(reentry_payload)


def test_current_versioned_round_trips_remain_unchanged() -> None:
    """Current serialized payloads retain their version and signal fields."""
    signals = (
        ExtremeSignal(SignalState.DETECTED, Direction.BUY, ("x",), ("x.ev",)),
        MomentumSignal(SignalState.DETECTED, Direction.BUY, ("m",), ("m.ev",)),
        MHVSignal(SignalState.DETECTED, Direction.BUY, ("h",), ("h.ev",)),
    )
    restored = (
        ExtremeSignal.from_dict(signals[0].to_dict()),
        MomentumSignal.from_dict(signals[1].to_dict()),
        MHVSignal.from_dict(signals[2].to_dict()),
    )
    assert restored == signals
    reentry = ReentrySignal(
        SignalState.DETECTED,
        Direction.BUY,
        ("r",),
        ("r.ev",),
        "prior-1",
    )
    assert ReentrySignal.from_dict(reentry.to_dict()) == reentry


@pytest.mark.parametrize("version", ["1", "1.0", "v1.0.0", "2.0.0"])
def test_invalid_or_unsupported_contract_versions_are_rejected(version: str) -> None:
    """Malformed and unsupported major versions cannot enter the contract."""
    with pytest.raises(ValueError, match="version"):
        validate_contract_version(version)
