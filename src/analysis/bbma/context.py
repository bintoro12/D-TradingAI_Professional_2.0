"""Immutable aggregate input contract for one BBMA analysis point."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import timedelta
from numbers import Real

from src.analysis.bbma.contracts import BBMAContextIdentity
from src.indicators.result import IndicatorResult
from src.indicators.volatility.bollinger import BollingerBandsResult


@dataclass(frozen=True, slots=True)
class CompletedCandle:
    """Store immutable OHLC values for one caller-confirmed completed bar.

    The contract owns only the four supplied scalar values. It does not infer
    completion, validate market-session semantics, calculate candle features,
    or align the values with indicator results. Those policies belong to the
    future context assembly boundary.
    """

    open: float
    high: float
    low: float
    close: float

    def __post_init__(self) -> None:
        """Reject values outside the precise scalar contract."""
        for name, value in (
            ("open", self.open),
            ("high", self.high),
            ("low", self.low),
            ("close", self.close),
        ):
            if not isinstance(value, float):
                raise ValueError(f"candle {name} must be a float.")


@dataclass(frozen=True, slots=True)
class BBMAContext:
    """Represent one single-timeframe BBMA analysis point.

    The context owns immutable aggregate state, including its identity, candle,
    snapshot identifier, scalar reference, and normalized evidence inventory.
    Supplied ``IndicatorResult`` and ``BollingerBandsResult`` instances are
    borrowed upstream contracts. Nested mutable containers inside those results
    are not made immutable by this context. Phase 2.8.1.1 intentionally retains
    the exact upstream objects without calculating, copying, transforming,
    repairing, or validating their analytical contents.

    Full result-health, timestamp-alignment, staleness, timeframe, Bollinger
    structure, and nested finite-value policies are intentionally outside this
    contract and belong to the future context assembler.
    """

    identity: BBMAContextIdentity
    bar_completed: bool
    indicator_snapshot_id: str
    candle: CompletedCandle
    reference_value: float
    bollinger_bands: BollingerBandsResult | None
    ema: IndicatorResult | None
    momentum: IndicatorResult | None
    evidence_ids: Iterable[str]

    # Python's canonical runtime declaration is required for Hashable semantics.
    __hash__ = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        """Validate intrinsic identity, completion, type, and inventory rules."""
        if not isinstance(self.identity, BBMAContextIdentity):
            raise ValueError("identity must be a BBMAContextIdentity.")
        if self.identity.timestamp.utcoffset() != timedelta(0):
            raise ValueError("identity timestamp must use UTC.")
        if not isinstance(self.bar_completed, bool):
            raise ValueError("bar_completed must be a bool.")
        if not self.bar_completed:
            raise ValueError("BBMAContext requires a completed bar.")
        if not isinstance(self.indicator_snapshot_id, str):
            raise ValueError("indicator_snapshot_id must be a string.")
        normalized_snapshot_id = self.indicator_snapshot_id.strip()
        if not normalized_snapshot_id:
            raise ValueError("indicator_snapshot_id must not be empty.")
        if not isinstance(self.candle, CompletedCandle):
            raise ValueError("candle must be a CompletedCandle.")
        normalized_reference_value = self._normalize_reference_value(
            self.reference_value
        )
        if self.bollinger_bands is not None and not isinstance(
            self.bollinger_bands, BollingerBandsResult
        ):
            raise ValueError(
                "bollinger_bands must be a BollingerBandsResult or None."
            )
        for name, result in (("ema", self.ema), ("momentum", self.momentum)):
            if result is not None and not isinstance(result, IndicatorResult):
                raise ValueError(f"{name} must be an IndicatorResult or None.")

        if isinstance(self.evidence_ids, str) or not isinstance(
            self.evidence_ids, Iterable
        ):
            raise ValueError("evidence_ids must be a non-string iterable.")
        normalized_evidence: list[str] = []
        for evidence_id in self.evidence_ids:
            if not isinstance(evidence_id, str):
                raise ValueError("evidence identifiers must be strings.")
            normalized = evidence_id.strip()
            if not normalized:
                raise ValueError("evidence identifiers must not be empty.")
            normalized_evidence.append(normalized)
        if len(normalized_evidence) != len(set(normalized_evidence)):
            raise ValueError("evidence identifiers must not contain duplicates.")

        object.__setattr__(self, "indicator_snapshot_id", normalized_snapshot_id)
        object.__setattr__(self, "reference_value", normalized_reference_value)
        object.__setattr__(self, "evidence_ids", tuple(sorted(normalized_evidence)))

    @staticmethod
    def _normalize_reference_value(value: object) -> float:
        """Return one supported real scalar as a float without accepting bool."""
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError("reference_value must be a real number.")
        return float(value)


__all__ = ["BBMAContext", "CompletedCandle"]
