"""
Configuration contracts for technical indicators.

This module provides immutable configuration objects used by every
indicator implementation in TradingAI Professional.
"""

from __future__ import annotations

import json

from dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Self
from typing import TypedDict


# ==============================================================================
# PAYLOAD
# ==============================================================================


class IndicatorConfigPayload(TypedDict):
    """JSON-compatible serialization payload."""

    parameters: dict[str, Any]
    enabled: bool
    warmup_bars: int
    strict: bool
    cache_enabled: bool


# ==============================================================================
# CONFIG
# ==============================================================================


@dataclass(slots=True, frozen=True)
class IndicatorConfig:
    """
    Immutable indicator configuration.

    This configuration is intentionally indicator-agnostic so it can be
    shared by EMA, RSI, ATR, MACD, BBMA, Smart Money, AI indicators,
    and future custom indicators.
    """

    # ------------------------------------------------------------------
    # Parameters
    # ------------------------------------------------------------------

    parameters: dict[str, Any] = field(default_factory=dict)

    # ------------------------------------------------------------------
    # Runtime
    # ------------------------------------------------------------------

    enabled: bool = True

    warmup_bars: int = 1

    strict: bool = True

    cache_enabled: bool = True

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def __post_init__(self) -> None:
        """
        Validate configuration after initialization.
        """
        self.validate()

    def validate(self) -> None:
        """
        Validate configuration values.

        Raises:
            ValueError:
                If one or more configuration values are invalid.
        """

        if self.warmup_bars < 1:
            raise ValueError(
                "warmup_bars must be greater than or equal to 1."
            )

        if not isinstance(
            self.parameters,
            dict,
        ):
            raise TypeError(
                "parameters must be a dictionary."
            )

        for key in self.parameters:

            if not isinstance(
                key,
                str,
            ):
                raise TypeError(
                    "parameter names must be strings."
                )

            if not key.strip():
                raise ValueError(
                    "parameter names must not be blank."
                )

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(
        self,
    ) -> IndicatorConfigPayload:
        """
        Serialize configuration into a JSON-compatible dictionary.
        """

        return {
            "parameters": dict(self.parameters),
            "enabled": self.enabled,
            "warmup_bars": self.warmup_bars,
            "strict": self.strict,
            "cache_enabled": self.cache_enabled,
        }

    @classmethod
    def from_dict(
        cls,
        payload: IndicatorConfigPayload,
    ) -> Self:
        """
        Create configuration from a serialized mapping.
        """

        return cls(
            parameters=dict(payload["parameters"]),
            enabled=payload["enabled"],
            warmup_bars=payload["warmup_bars"],
            strict=payload["strict"],
            cache_enabled=payload["cache_enabled"],
        )
    
    def to_json(self) -> str:
        """
        Serialize configuration to JSON.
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
        Deserialize configuration from JSON.
        """
        payload = json.loads(value)
        return cls.from_dict(payload)

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def copy(self) -> Self:
        """
        Return a deep copy of this configuration.
        """
        return self.from_dict(
            self.to_dict(),
        )

    def update(
        self,
        **parameters: Any,
    ) -> Self:
        """
        Return a new configuration with updated indicator parameters.

        Existing parameters are preserved unless overridden.
        """
        updated = dict(self.parameters)
        updated.update(parameters)

        return self.__class__(
            parameters=updated,
            enabled=self.enabled,
            warmup_bars=self.warmup_bars,
            strict=self.strict,
            cache_enabled=self.cache_enabled,
        )

    def merge(
        self,
        other: Self,
    ) -> Self:
        """
        Merge another configuration into this one.

        Values from ``other`` take precedence.
        """
        merged = dict(self.parameters)
        merged.update(other.parameters)

        return self.__class__(
            parameters=merged,
            enabled=other.enabled,
            warmup_bars=max(
                self.warmup_bars,
                other.warmup_bars,
            ),
            strict=self.strict and other.strict,
            cache_enabled=(
                self.cache_enabled
                and other.cache_enabled
            ),
        )
    # ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    "IndicatorConfig",
    "IndicatorConfigPayload",
]