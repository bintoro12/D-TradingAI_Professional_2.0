"""
Metadata contracts for technical indicators.

This module contains immutable metadata used by indicator registries,
documentation, UI, and serialization.
"""

from __future__ import annotations

import json

from dataclasses import dataclass
from enum import StrEnum
from typing import Self
from typing import TypedDict


# ==============================================================================
# INDICATOR CATEGORY
# ==============================================================================


class IndicatorCategory(StrEnum):
    """Classification of technical indicators."""

    TREND = "trend"
    MOMENTUM = "momentum"
    VOLATILITY = "volatility"
    VOLUME = "volume"
    OSCILLATOR = "oscillator"

    MARKET_STRUCTURE = "market_structure"
    SMART_MONEY = "smart_money"
    BBMA = "bbma"
    AI = "ai"

    CUSTOM = "custom"


# ==============================================================================
# SERIALIZATION PAYLOAD
# ==============================================================================


class IndicatorMetadataPayload(TypedDict):
    """JSON-compatible serialization payload."""

    name: str
    display_name: str
    category: str
    description: str
    tags: list[str]
    is_overlay: bool

    version: str
    author: str
    homepage: str
    license: str
    minimum_bars: int


# ==============================================================================
# METADATA
# ==============================================================================


@dataclass(slots=True, frozen=True)
class IndicatorMetadata:
    """
    Immutable metadata describing an indicator.
    """

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    name: str
    display_name: str
    category: IndicatorCategory

    # ------------------------------------------------------------------
    # Description
    # ------------------------------------------------------------------

    description: str = ""
    tags: tuple[str, ...] = ()

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    is_overlay: bool = False

    # ------------------------------------------------------------------
    # Versioning
    # ------------------------------------------------------------------

    version: str = "1.0.0"

    author: str = "TradingAI Professional"

    homepage: str = ""

    license: str = "MIT"

    minimum_bars: int = 1

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def __post_init__(self) -> None:
        """Validate and normalize metadata."""
        self._validate_non_blank("name", self.name)
        self._validate_non_blank("display_name", self.display_name)

        object.__setattr__(
            self,
            "tags",
            self._normalize_tags(self.tags),
        )

        if self.minimum_bars < 1:
            raise ValueError(
                "minimum_bars must be greater than or equal to 1."
            )

    @staticmethod
    def _validate_non_blank(
        field_name: str,
        value: str,
    ) -> None:
        """Validate that a required text field is not blank."""
        if not value.strip():
            raise ValueError(
                f"{field_name} must not be blank."
            )

    @classmethod
    def _normalize_tags(
        cls,
        tags: tuple[str, ...],
    ) -> tuple[str, ...]:
        """
        Normalize tags by:

        - trimming whitespace
        - removing duplicates
        - preserving insertion order
        """

        normalized: list[str] = []

        for tag in tags:

            clean = tag.strip()

            cls._validate_non_blank(
                "tag",
                clean,
            )

            if clean not in normalized:
                normalized.append(clean)

        return tuple(normalized)

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(
        self,
    ) -> IndicatorMetadataPayload:
        """Serialize metadata into a JSON-compatible dictionary."""

        return {
            "name": self.name,
            "display_name": self.display_name,
            "category": self.category.value,
            "description": self.description,
            "tags": list(self.tags),
            "is_overlay": self.is_overlay,
            "version": self.version,
            "author": self.author,
            "homepage": self.homepage,
            "license": self.license,
            "minimum_bars": self.minimum_bars,
        }
    
    def is_overlay_indicator(self) -> bool:
        """
        Return True if the indicator is rendered on the main price chart.
        """
        return self.is_overlay

    def is_window_indicator(self) -> bool:
        """
        Return True if the indicator is rendered in a separate indicator pane.
        """
        return not self.is_overlay

    @classmethod
    def from_dict(
        cls,
        payload: IndicatorMetadataPayload,
    ) -> Self:
        """
        Create metadata from a serialized mapping.
        """
        return cls(
            name=payload["name"],
            display_name=payload["display_name"],
            category=IndicatorCategory(payload["category"]),
            description=payload["description"],
            tags=tuple(payload["tags"]),
            is_overlay=payload["is_overlay"],
            version=payload["version"],
            author=payload["author"],
            homepage=payload["homepage"],
            license=payload["license"],
            minimum_bars=payload["minimum_bars"],
        )

    def to_json(self) -> str:
        """
        Serialize metadata to JSON.
        """
        return json.dumps(
            self.to_dict(),
            ensure_ascii=False,
            indent=2,
        )

    @classmethod
    def from_json(
        cls,
        value: str,
    ) -> Self:
        """
        Deserialize metadata from JSON.
        """
        payload = json.loads(value)
        return cls.from_dict(payload)