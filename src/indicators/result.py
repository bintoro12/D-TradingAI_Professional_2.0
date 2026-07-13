"""
Immutable indicator calculation result.

Every indicator in TradingAI Professional returns an IndicatorResult.
"""

from __future__ import annotations

import json

from dataclasses import dataclass
from dataclasses import field
from datetime import UTC
from datetime import datetime
from typing import Self
from typing import TypedDict

from .types import IndicatorOutput
from .types import SignalMap


# ==============================================================================
# PAYLOAD
# ==============================================================================


class IndicatorResultPayload(TypedDict):
    """
    JSON-compatible serialization payload.
    """

    values: IndicatorOutput

    signals: SignalMap

    execution_time: float

    bars_processed: int

    timestamp: str

    is_valid: bool

    warnings: list[str]

    errors: list[str]


# ==============================================================================
# RESULT
# ==============================================================================


@dataclass(
    frozen=True,
    slots=True,
)
class IndicatorResult:
    """
    Immutable result returned by every indicator calculation.
    """

    # ------------------------------------------------------------------
    # Primary Result
    # ------------------------------------------------------------------

    values: IndicatorOutput

    signals: SignalMap = field(
        default_factory=dict,
    )

    # ------------------------------------------------------------------
    # Runtime
    # ------------------------------------------------------------------

    execution_time: float = 0.0

    bars_processed: int = 0

    timestamp: datetime = field(
        default_factory=lambda: datetime.now(
            UTC,
        ),
    )

    is_valid: bool = True

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------

    warnings: tuple[str, ...] = ()

    errors: tuple[str, ...] = ()

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def __post_init__(self) -> None:

        if self.execution_time < 0:
            raise ValueError(
                "execution_time must be >= 0."
            )

        if self.bars_processed < 0:
            raise ValueError(
                "bars_processed must be >= 0."
            )
            # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(
        self,
    ) -> IndicatorResultPayload:
        """
        Serialize this result into a JSON-compatible mapping.
        """

        return {
            "values": self.values,
            "signals": dict(self.signals),
            "execution_time": self.execution_time,
            "bars_processed": self.bars_processed,
            "timestamp": self.timestamp.isoformat(),
            "is_valid": self.is_valid,
            "warnings": list(self.warnings),
            "errors": list(self.errors),
        }

    @classmethod
    def from_dict(
        cls,
        payload: IndicatorResultPayload,
    ) -> Self:
        """
        Create an IndicatorResult from a serialized mapping.
        """

        return cls(
            values=payload["values"],
            signals=payload["signals"],
            execution_time=payload["execution_time"],
            bars_processed=payload["bars_processed"],
            timestamp=datetime.fromisoformat(
                payload["timestamp"],
            ),
            is_valid=payload["is_valid"],
            warnings=tuple(
                payload["warnings"],
            ),
            errors=tuple(
                payload["errors"],
            ),
        )

    # ------------------------------------------------------------------
    # Copy Helpers
    # ------------------------------------------------------------------

    def copy(
        self,
    ) -> Self:
        """
        Return an identical immutable copy.
        """

        return self.from_dict(
            self.to_dict(),
        )

    def with_values(
        self,
        values: IndicatorOutput,
    ) -> Self:
        """
        Return a copy with different indicator values.
        """

        return self.__class__(
            values=values,
            signals=self.signals,
            execution_time=self.execution_time,
            bars_processed=self.bars_processed,
            timestamp=self.timestamp,
            is_valid=self.is_valid,
            warnings=self.warnings,
            errors=self.errors,
        )

    def with_signals(
        self,
        signals: SignalMap,
    ) -> Self:
        """
        Return a copy with different signals.
        """

        return self.__class__(
            values=self.values,
            signals=signals,
            execution_time=self.execution_time,
            bars_processed=self.bars_processed,
            timestamp=self.timestamp,
            is_valid=self.is_valid,
            warnings=self.warnings,
            errors=self.errors,
        )

    def with_validation(
        self,
        *,
        is_valid: bool,
    ) -> Self:
        """
        Return a copy with a different validation state.
        """

        return self.__class__(
            values=self.values,
            signals=self.signals,
            execution_time=self.execution_time,
            bars_processed=self.bars_processed,
            timestamp=self.timestamp,
            is_valid=is_valid,
            warnings=self.warnings,
            errors=self.errors,
        )
        # ------------------------------------------------------------------
    # JSON
    # ------------------------------------------------------------------

    def to_json(
        self,
    ) -> str:
        """
        Serialize this result to JSON.
        """
        return json.dumps(
            self.to_dict(),
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )

    @classmethod
    def from_json(
        cls,
        value: str,
    ) -> Self:
        """
        Deserialize a result from JSON.
        """
        return cls.from_dict(
            json.loads(value),
        )

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    @property
    def has_warnings(
        self,
    ) -> bool:
        """
        Return True when warnings are present.
        """
        return bool(self.warnings)

    @property
    def has_errors(
        self,
    ) -> bool:
        """
        Return True when errors are present.
        """
        return bool(self.errors)

    @property
    def succeeded(
        self,
    ) -> bool:
        """
        Return True when calculation completed successfully.
        """
        return (
            self.is_valid
            and not self.has_errors
        )

    @property
    def failed(
        self,
    ) -> bool:
        """
        Return True when calculation failed.
        """
        return not self.succeeded

    # ------------------------------------------------------------------
    # Representation
    # ------------------------------------------------------------------

    def __bool__(
        self,
    ) -> bool:
        """
        Allow truth-value testing.

        Example:
            if result:
                ...
        """
        return self.succeeded

    def __len__(
        self,
    ) -> int:
        """
        Return the number of values contained in this result.
        """
        if isinstance(
            self.values,
            (list, tuple),
        ):
            return len(self.values)

        return 1

    def __repr__(
        self,
    ) -> str:
        """
        Developer-friendly representation.
        """
        return (
            f"{self.__class__.__name__}("
            f"is_valid={self.is_valid}, "
            f"bars_processed={self.bars_processed}, "
            f"execution_time={self.execution_time:.6f})"
        )


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    "IndicatorResult",
    "IndicatorResultPayload",
]