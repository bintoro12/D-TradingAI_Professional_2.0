"""
Exception hierarchy for the TradingAI Professional indicator framework.

This module centralizes every exception raised by indicator components.
All indicators should raise these exceptions instead of generic Python
exceptions whenever possible.
"""

from __future__ import annotations


# ==============================================================================
# BASE EXCEPTION
# ==============================================================================


class IndicatorError(Exception):
    """
    Base exception for all indicator-related errors.
    """


# ==============================================================================
# CONFIGURATION
# ==============================================================================


class IndicatorConfigurationError(IndicatorError):
    """
    Raised when indicator configuration is invalid.
    """


class IndicatorValidationError(IndicatorError):
    """
    Raised when indicator input validation fails.
    """


# ==============================================================================
# CALCULATION
# ==============================================================================


class IndicatorCalculationError(IndicatorError):
    """
    Raised when an indicator calculation cannot be completed.
    """


class NotEnoughBarsError(IndicatorCalculationError):
    """
    Raised when the supplied market data does not contain enough bars.
    """


class InvalidPriceSeriesError(IndicatorCalculationError):
    """
    Raised when an invalid price series is supplied.
    """
    # ==============================================================================
# REGISTRY
# ==============================================================================


class IndicatorRegistryError(IndicatorError):
    """
    Raised when an error occurs in the indicator registry.
    """


class IndicatorAlreadyRegisteredError(
    IndicatorRegistryError,
):
    """
    Raised when attempting to register an indicator that already exists.
    """


class IndicatorNotRegisteredError(
    IndicatorRegistryError,
):
    """
    Raised when an indicator cannot be found in the registry.
    """


# ==============================================================================
# CACHE
# ==============================================================================


class IndicatorCacheError(IndicatorError):
    """
    Raised when an indicator cache operation fails.
    """


class IndicatorCacheMissError(
    IndicatorCacheError,
):
    """
    Raised when a requested cache entry does not exist.
    """


class IndicatorCacheCorruptedError(
    IndicatorCacheError,
):
    """
    Raised when cached indicator data is invalid or corrupted.
    """


# ==============================================================================
# SERIALIZATION
# ==============================================================================


class IndicatorSerializationError(
    IndicatorError,
):
    """
    Raised when indicator serialization fails.
    """


class IndicatorDeserializationError(
    IndicatorSerializationError,
):
    """
    Raised when indicator deserialization fails.
    """


# ==============================================================================
# RUNTIME
# ==============================================================================


class IndicatorStateError(
    IndicatorError,
):
    """
    Raised when an indicator is in an invalid runtime state.
    """


class IndicatorNotInitializedError(
    IndicatorStateError,
):
    """
    Raised when an indicator is used before initialization.
    """


class IndicatorExecutionError(
    IndicatorStateError,
):
    """
    Raised when indicator execution fails.
    """
    # ==============================================================================
# DATA
# ==============================================================================


class IndicatorDataError(IndicatorError):
    """
    Raised when indicator input data is invalid.
    """


class EmptyDataError(
    IndicatorDataError,
):
    """
    Raised when no market data is supplied.
    """


class InvalidTimeframeError(
    IndicatorDataError,
):
    """
    Raised when an unsupported timeframe is supplied.
    """


class MissingColumnError(
    IndicatorDataError,
):
    """
    Raised when required OHLCV columns are missing.
    """


# ==============================================================================
# PARAMETERS
# ==============================================================================


class InvalidParameterError(
    IndicatorConfigurationError,
):
    """
    Raised when one or more indicator parameters are invalid.
    """


class MissingParameterError(
    IndicatorConfigurationError,
):
    """
    Raised when a required parameter is missing.
    """


# ==============================================================================
# EXPORTS
# ==============================================================================


__all__ = [
    # Base
    "IndicatorError",

    # Configuration
    "IndicatorConfigurationError",
    "IndicatorValidationError",

    # Calculation
    "IndicatorCalculationError",
    "NotEnoughBarsError",
    "InvalidPriceSeriesError",

    # Registry
    "IndicatorRegistryError",
    "IndicatorAlreadyRegisteredError",
    "IndicatorNotRegisteredError",

    # Cache
    "IndicatorCacheError",
    "IndicatorCacheMissError",
    "IndicatorCacheCorruptedError",

    # Serialization
    "IndicatorSerializationError",
    "IndicatorDeserializationError",

    # Runtime
    "IndicatorStateError",
    "IndicatorNotInitializedError",
    "IndicatorExecutionError",

    # Data
    "IndicatorDataError",
    "EmptyDataError",
    "InvalidTimeframeError",
    "MissingColumnError",

    # Parameters
    "InvalidParameterError",
    "MissingParameterError",
]