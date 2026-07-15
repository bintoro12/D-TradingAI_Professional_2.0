"""Immutable aggregate input contract for one BBMA analysis point."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite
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
        """Reject non-finite or internally inconsistent OHLC values."""
        for name, value in (
            ("open", self.open),
            ("high", self.high),
            ("low", self.low),
            ("close", self.close),
        ):
            if not isinstance(value, float):
                raise ValueError(f"candle {name} must be a float.")
            if not isfinite(value):
                raise ValueError(f"candle {name} must be finite.")
        if self.high < self.low:
            raise ValueError("candle high must be greater than or equal to low.")
        if not self.low <= self.open <= self.high:
            raise ValueError("candle open must be within the high-low range.")
        if not self.low <= self.close <= self.high:
            raise ValueError("candle close must be within the high-low range.")


@dataclass(frozen=True, slots=True)
class BBMAContext:
    """Represent one single-timeframe BBMA analysis point.

    The context owns immutable aggregate state, including its identity, candle,
    snapshot identifier, scalar reference, and normalized evidence inventory.
    Supplied ``IndicatorResult`` and ``BollingerBandsResult`` instances are
    borrowed upstream contracts. Nested mutable containers inside those results
    are not made immutable by this context. The context intentionally retains
    the exact upstream objects without calculating, copying, transforming,
    repairing, or validating their analytical contents.

    Construction validates result health, completed-calculation state, exact
    timestamp alignment, finite numeric data, and Bollinger ordering. Existing
    indicator results expose neither timeframe nor snapshot identity metadata,
    so those cross-result checks cannot be performed by this contract. No input
    is calculated, repaired, or replaced.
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
        if not isfinite(normalized_reference_value):
            raise ValueError("reference_value must be finite.")
        if self.bollinger_bands is not None and not isinstance(
            self.bollinger_bands, BollingerBandsResult
        ):
            raise ValueError(
                "bollinger_bands must be a BollingerBandsResult or None."
            )
        for name, result in (("ema", self.ema), ("momentum", self.momentum)):
            if result is not None and not isinstance(result, IndicatorResult):
                raise ValueError(f"{name} must be an IndicatorResult or None.")

        supplied_results = self._supplied_results()
        for name, result in supplied_results:
            self._validate_result(name, result)
        if len({result.bars_processed for _, result in supplied_results}) > 1:
            raise ValueError("indicator results must share bars_processed.")
        if self.bollinger_bands is not None:
            self._validate_bollinger_bands(self.bollinger_bands)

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

    def _supplied_results(self) -> tuple[tuple[str, IndicatorResult], ...]:
        """Return supplied results in deterministic validation order."""
        results: list[tuple[str, IndicatorResult]] = []
        if self.bollinger_bands is not None:
            results.append(("bollinger_bands", self.bollinger_bands))
        if self.ema is not None:
            results.append(("ema", self.ema))
        if self.momentum is not None:
            results.append(("momentum", self.momentum))
        return tuple(results)

    def _validate_result(self, name: str, result: IndicatorResult) -> None:
        """Validate one existing completed result without transforming it."""
        if result.errors:
            raise ValueError(f"{name} result must not contain errors.")
        if type(result.is_valid) is not bool:
            raise ValueError(f"{name} is_valid must be a bool.")
        if not result.is_valid:
            raise ValueError(f"{name} result must be successful.")
        if type(result.bars_processed) is not int:
            raise ValueError(f"{name} bars_processed must be an int.")
        if result.bars_processed < 1:
            raise ValueError(
                f"{name} result must represent a completed calculation."
            )
        if not isinstance(result.timestamp, datetime):
            raise ValueError(f"{name} timestamp must be a datetime.")
        if (
            result.timestamp.tzinfo is None
            or result.timestamp.utcoffset() is None
            or result.timestamp.utcoffset() != timedelta(0)
        ):
            raise ValueError(f"{name} timestamp must use UTC.")
        if result.timestamp != self.identity.timestamp:
            raise ValueError(f"{name} timestamp must match context identity.")
        execution_time: object = result.execution_time
        if isinstance(execution_time, bool) or not isinstance(execution_time, Real):
            raise ValueError(f"{name} execution_time must be a real number.")
        if not isfinite(float(execution_time)):
            raise ValueError(f"{name} execution_time must be finite.")
        self._validate_indicator_output(f"{name}.values", result.values)
        if not isinstance(result.signals, Mapping):
            raise ValueError(f"{name} signals must be a mapping.")
        for signal_name, signal_value in result.signals.items():
            if not isinstance(signal_name, str):
                raise ValueError(f"{name} signal names must be strings.")
            self._validate_signal_value(
                f"{name}.signals[{signal_name!r}]", signal_value
            )

    @classmethod
    def _validate_bollinger_bands(cls, result: BollingerBandsResult) -> None:
        """Validate finite band fields and their canonical ordering."""
        for name, value in (
            ("middle_band", result.middle_band),
            ("upper_band", result.upper_band),
            ("lower_band", result.lower_band),
            ("band_width", result.band_width),
            ("percent_b", result.percent_b),
        ):
            cls._validate_indicator_output(f"bollinger_bands.{name}", value)
        if result.values != result.middle_band:
            raise ValueError(
                "bollinger_bands values must equal middle_band."
            )
        lower_values = cls._band_values(result.lower_band)
        middle_values = cls._band_values(result.middle_band)
        upper_values = cls._band_values(result.upper_band)
        if not (
            len(lower_values) == len(middle_values) == len(upper_values)
        ):
            raise ValueError("bollinger_bands series must have equal lengths.")
        if any(
            not lower <= middle <= upper
            for lower, middle, upper in zip(
                lower_values, middle_values, upper_values, strict=True
            )
        ):
            raise ValueError(
                "bollinger_bands must satisfy lower <= middle <= upper."
            )

    @classmethod
    def _validate_indicator_output(cls, name: str, value: object) -> None:
        """Validate only scalar or flat-series IndicatorOutput forms."""
        if isinstance(value, bool):
            return
        if isinstance(value, Real):
            if not isfinite(float(value)):
                raise ValueError(f"{name} must contain only finite values.")
            return
        if isinstance(value, Mapping) or not isinstance(value, Sequence):
            raise ValueError(f"{name} must be a numeric scalar or series.")
        if isinstance(value, (str, bytes)):
            raise ValueError(f"{name} must be a numeric scalar or series.")
        if not value:
            raise ValueError(f"{name} series must not be empty.")
        for item in value:
            if isinstance(item, bool) or not isinstance(item, Real):
                raise ValueError(
                    f"{name} series must contain only numeric scalars."
                )
            if not isfinite(float(item)):
                raise ValueError(f"{name} must contain only finite values.")

    @staticmethod
    def _validate_signal_value(name: str, value: object) -> None:
        """Validate one numeric or boolean SignalValue deterministically."""
        if isinstance(value, bool):
            return
        if not isinstance(value, Real):
            raise ValueError(f"{name} must be a numeric or boolean value.")
        if not isfinite(float(value)):
            raise ValueError(f"{name} must be finite.")

    @staticmethod
    def _band_values(value: object) -> tuple[float, ...]:
        """Return already-validated band values in their supplied order."""
        if isinstance(value, tuple):
            return value
        if not isinstance(value, float):
            raise ValueError(
                "bollinger_bands fields must be scalar floats or tuples."
            )
        return (value,)


__all__ = ["BBMAContext", "CompletedCandle"]
