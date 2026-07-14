"""
Shared type aliases for the indicator framework.

This module centralizes reusable type definitions so every indicator
uses the same contracts and MyPy remains strict.
"""

from __future__ import annotations

from collections.abc import Mapping
from collections.abc import MutableMapping
from collections.abc import Sequence
from datetime import datetime
from typing import TypeAlias

# ==============================================================================
# SCALAR VALUES
# ==============================================================================

ParameterValue: TypeAlias = (
    bool
    | int
    | float
    | str
)

IndicatorValue: TypeAlias = (
    bool
    | int
    | float
)

SignalValue: TypeAlias = (
    int
    | float
    | bool
)

# ==============================================================================
# COLLECTIONS
# ==============================================================================

ParameterMap: TypeAlias = Mapping[
    str,
    ParameterValue,
]

MutableParameterMap: TypeAlias = MutableMapping[
    str,
    ParameterValue,
]

IndicatorSeries: TypeAlias = Sequence[
    float,
]

PriceSeries: TypeAlias = Sequence[
    float,
]

VolumeSeries: TypeAlias = Sequence[
    float,
]

TimestampSeries: TypeAlias = Sequence[
    datetime,
]

# ==============================================================================
# EXPORTS
# ==============================================================================
# ==============================================================================
# OHLCV TYPES
# ==============================================================================

OpenSeries: TypeAlias = PriceSeries

HighSeries: TypeAlias = PriceSeries

LowSeries: TypeAlias = PriceSeries

CloseSeries: TypeAlias = PriceSeries


# ==============================================================================
# MARKET DATA
# ==============================================================================

OHLCVData: TypeAlias = Mapping[
    str,
    PriceSeries | VolumeSeries,
]

MutableOHLCVData: TypeAlias = MutableMapping[
    str,
    PriceSeries | VolumeSeries,
]


# ==============================================================================
# INDICATOR INPUTS
# ==============================================================================

IndicatorInput: TypeAlias = (
    PriceSeries
    | OHLCVData
)

IndicatorInputs: TypeAlias = Mapping[
    str,
    IndicatorInput,
]


# ==============================================================================
# OUTPUT TYPES
# ==============================================================================

IndicatorOutput: TypeAlias = (
    IndicatorValue
    | IndicatorSeries
)

IndicatorOutputs: TypeAlias = Mapping[
    str,
    IndicatorOutput,
]


# ==============================================================================
# SIGNAL TYPES
# ==============================================================================

SignalMap: TypeAlias = Mapping[
    str,
    SignalValue,
]

MutableSignalMap: TypeAlias = MutableMapping[
    str,
    SignalValue,
]
# ==============================================================================
# COMMON ALIASES
# ==============================================================================

Period: TypeAlias = int

Length: TypeAlias = int

Lookback: TypeAlias = int

WindowSize: TypeAlias = int

BarIndex: TypeAlias = int

IndicatorName: TypeAlias = str

ParameterName: TypeAlias = str

SignalName: TypeAlias = str


# ==============================================================================
# OPTIONAL VALUES
# ==============================================================================

OptionalIndicatorValue: TypeAlias = IndicatorValue | None

OptionalIndicatorSeries: TypeAlias = IndicatorSeries | None

OptionalSignalValue: TypeAlias = SignalValue | None


# ==============================================================================
# RESULT TYPES
# ==============================================================================

CalculationTime: TypeAlias = float

BarsProcessed: TypeAlias = int

IsValid: TypeAlias = bool


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    # Scalars
    "ParameterValue",
    "IndicatorValue",
    "SignalValue",
    # Parameter Maps
    "ParameterMap",
    "MutableParameterMap",
    # Series
    "IndicatorSeries",
    "PriceSeries",
    "VolumeSeries",
    "TimestampSeries",
    "OpenSeries",
    "HighSeries",
    "LowSeries",
    "CloseSeries",
    # Market Data
    "OHLCVData",
    "MutableOHLCVData",
    # Inputs / Outputs
    "IndicatorInput",
    "IndicatorInputs",
    "IndicatorOutput",
    "IndicatorOutputs",
    # Signals
    "SignalMap",
    "MutableSignalMap",
    # Common Aliases
    "Period",
    "Length",
    "Lookback",
    "WindowSize",
    "BarIndex",
    "IndicatorName",
    "ParameterName",
    "SignalName",
    # Optional
    "OptionalIndicatorValue",
    "OptionalIndicatorSeries",
    "OptionalSignalValue",
    # Result
    "CalculationTime",
    "BarsProcessed",
    "IsValid",
]