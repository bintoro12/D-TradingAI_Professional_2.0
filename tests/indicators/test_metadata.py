"""
Unit tests for indicator metadata.
"""

from __future__ import annotations

import json

import pytest

from src.indicators.metadata import (
    IndicatorCategory,
    IndicatorMetadata,
)

# ==============================================================================
# CATEGORY
# ==============================================================================


def test_category_values_are_stable_serialization_values() -> None:
    """Enum values must remain stable for persistence."""

    assert IndicatorCategory.TREND.value == "trend"
    assert IndicatorCategory.OSCILLATOR.value == "oscillator"
    assert IndicatorCategory.BBMA.value == "bbma"
    assert IndicatorCategory.SMART_MONEY.value == "smart_money"


# ==============================================================================
# METADATA
# ==============================================================================


def test_metadata_stores_immutable_indicator_details() -> None:
    """Metadata should preserve supplied values."""

    metadata = IndicatorMetadata(
        name="sma",
        display_name="Simple Moving Average",
        category=IndicatorCategory.TREND,
        description="Smooths price data.",
        tags=("moving average", "trend"),
        is_overlay=True,
    )

    assert metadata.name == "sma"
    assert metadata.display_name == "Simple Moving Average"
    assert metadata.category is IndicatorCategory.TREND
    assert metadata.description == "Smooths price data."
    assert metadata.tags == (
        "moving average",
        "trend",
    )
    assert metadata.is_overlay is True

    assert metadata.version == "1.0.0"
    assert metadata.author == "TradingAI Professional"
    assert metadata.homepage == ""
    assert metadata.license == "MIT"
    assert metadata.minimum_bars == 1


def test_metadata_normalizes_tags() -> None:
    """Duplicate tags should be removed."""

    metadata = IndicatorMetadata(
        name="rsi",
        display_name="Relative Strength Index",
        category=IndicatorCategory.MOMENTUM,
        tags=(
            " momentum ",
            "oscillator",
            "momentum",
        ),
    )

    assert metadata.tags == (
        "momentum",
        "oscillator",
    )


@pytest.mark.parametrize(
    "field_name",
    (
        "name",
        "display_name",
    ),
)
def test_metadata_rejects_blank_required_fields(
    field_name: str,
) -> None:

    values = {
        "name": "ema",
        "display_name": "EMA",
    }

    values[field_name] = " "

    with pytest.raises(ValueError):
        IndicatorMetadata(
            category=IndicatorCategory.TREND,
            **values,
        )


def test_metadata_rejects_blank_tags() -> None:

    with pytest.raises(ValueError):
        IndicatorMetadata(
            name="atr",
            display_name="ATR",
            category=IndicatorCategory.VOLATILITY,
            tags=(
                "volatility",
                " ",
            ),
        )
# ==============================================================================
# SERIALIZATION
# ==============================================================================


def test_to_dict_returns_json_compatible_values() -> None:
    """Metadata should serialize into JSON-compatible values."""

    metadata = IndicatorMetadata(
        name="obv",
        display_name="On-Balance Volume",
        category=IndicatorCategory.VOLUME,
        tags=("volume",),
    )

    payload = metadata.to_dict()

    payload["tags"].append("mutated")

    assert payload == {
        "name": "obv",
        "display_name": "On-Balance Volume",
        "category": "volume",
        "description": "",
        "tags": [
            "volume",
            "mutated",
        ],
        "is_overlay": False,
        "version": "1.0.0",
        "author": "TradingAI Professional",
        "homepage": "",
        "license": "MIT",
        "minimum_bars": 1,
    }

    assert metadata.tags == ("volume",)


def test_from_dict_roundtrip() -> None:
    """Metadata should round-trip through dictionaries."""

    original = IndicatorMetadata(
        name="ema",
        display_name="EMA",
        category=IndicatorCategory.TREND,
        description="Trend indicator",
        tags=("trend",),
        is_overlay=True,
    )

    restored = IndicatorMetadata.from_dict(
        original.to_dict(),
    )

    assert restored == original


def test_json_roundtrip() -> None:
    """Metadata should round-trip through JSON."""

    original = IndicatorMetadata(
        name="macd",
        display_name="MACD",
        category=IndicatorCategory.MOMENTUM,
        description="Momentum indicator",
        tags=("momentum",),
    )

    restored = IndicatorMetadata.from_json(
        original.to_json(),
    )

    assert restored == original


def test_overlay_helper() -> None:
    """Overlay helper should reflect rendering mode."""

    metadata = IndicatorMetadata(
        name="ema",
        display_name="EMA",
        category=IndicatorCategory.TREND,
        is_overlay=True,
    )

    assert metadata.is_overlay_indicator() is True
    assert metadata.is_window_indicator() is False


def test_window_helper() -> None:
    """Window helper should reflect rendering mode."""

    metadata = IndicatorMetadata(
        name="rsi",
        display_name="RSI",
        category=IndicatorCategory.MOMENTUM,
        is_overlay=False,
    )

    assert metadata.is_overlay_indicator() is False
    assert metadata.is_window_indicator() is True


def test_metadata_is_frozen() -> None:
    """Metadata must remain immutable."""

    metadata = IndicatorMetadata(
        name="vwap",
        display_name="VWAP",
        category=IndicatorCategory.VOLUME,
    )

    with pytest.raises(AttributeError):
        metadata.name = "changed"  # type: ignore[misc]


def test_to_json_returns_valid_json() -> None:
    """JSON serialization should produce valid JSON."""

    metadata = IndicatorMetadata(
        name="adx",
        display_name="ADX",
        category=IndicatorCategory.TREND,
    )

    payload = json.loads(
        metadata.to_json(),
    )

    assert payload["name"] == "adx"
    assert payload["category"] == "trend"
