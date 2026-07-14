"""
Shared type aliases for the indicator framework.

This module centralizes reusable type definitions so every indicator
uses the same contracts and MyPy remains strict.
"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping, Sequence
from datetime import datetime

# ==============================================================================
# SCALAR VALUES
# ==============================================================================

type ParameterValue = (
    bool
    | int
    | float
    | str
)

type IndicatorValue = (
    bool
    | int
    | float
)

type SignalValue = (
    int
    | float
    | bool
)

# ==============================================================================
# COLLECTIONS
# ==============================================================================

type ParameterMap = Mapping[
    str,
    ParameterValue,
]

type MutableParameterMap = MutableMapping[
    str,
    ParameterValue,
]

type IndicatorSeries = Sequence[
    float,
]

type PriceSeries = Sequence[
    float,
]

type VolumeSeries = Sequence[
    float,
]

type TimestampSeries = Sequence[
    datetime,
]

# ==============================================================================
# EXPORTS
# ==============================================================================
# ==============================================================================
# OHLCV TYPES
# ==============================================================================

type OpenSeries = PriceSeries

type HighSeries = PriceSeries

type LowSeries = PriceSeries

type CloseSeries = PriceSeries


# ==============================================================================
# MARKET DATA
# ==============================================================================

type OHLCVData = Mapping[
    str,
    PriceSeries | VolumeSeries,
]

type MutableOHLCVData = MutableMapping[
    str,
    PriceSeries | VolumeSeries,
]


# ==============================================================================
# INDICATOR INPUTS
# ==============================================================================

type IndicatorInput = (
    PriceSeries
    | OHLCVData
)

type IndicatorInputs = Mapping[
    str,
    IndicatorInput,
]


# ==============================================================================
# OUTPUT TYPES
# ==============================================================================

type IndicatorOutput = (
    IndicatorValue
    | IndicatorSeries
)

type IndicatorOutputs = Mapping[
    str,
    IndicatorOutput,
]


# ==============================================================================
# SIGNAL TYPES
# ==============================================================================

type SignalMap = Mapping[
    str,
    SignalValue,
]

type MutableSignalMap = MutableMapping[
    str,
    SignalValue,
]
# ==============================================================================
# COMMON ALIASES
# ==============================================================================

type Period = int

type Length = int

type Lookback = int

type WindowSize = int

type BarIndex = int

type IndicatorName = str

type ParameterName = str

type SignalName = str


# ==============================================================================
# OPTIONAL VALUES
# ==============================================================================

type OptionalIndicatorValue = IndicatorValue | None

type OptionalIndicatorSeries = IndicatorSeries | None

type OptionalSignalValue = SignalValue | None


# ==============================================================================
# RESULT TYPES
# ==============================================================================

type CalculationTime = float

type BarsProcessed = int

type IsValid = bool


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
