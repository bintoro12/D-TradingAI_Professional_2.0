"""
TradingAI Professional 2.0
Enterprise Trading Framework

File        : exceptions.py
Package     : src.core

Description
-----------
Central exception hierarchy used throughout the TradingAI Professional
framework.

Design Goals
------------
- Single root exception.
- Rich exception metadata.
- Exception chaining support.
- Logging friendly.
- Serialization friendly.
- Production ready.
"""

from __future__ import annotations

import traceback
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

# ==============================================================================
# EXCEPTION METADATA
# ==============================================================================


@dataclass(slots=True, frozen=True)
class ErrorContext:
    """
    Additional information attached to an exception.
    """

    error_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    timestamp: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    component: str = ""

    operation: str = ""

    details: Mapping[str, Any] = field(default_factory=dict)


# ==============================================================================
# ROOT EXCEPTION
# ==============================================================================


class TradingAIError(Exception):
    """
    Root exception for the entire TradingAI framework.
    """

    default_message = "TradingAI framework error"

    def __init__(
        self,
        message: str | None = None,
        *,
        context: ErrorContext | None = None,
        cause: Exception | None = None,
    ) -> None:

        self.message = message or self.default_message

        self.context = context or ErrorContext()

        self.cause = cause

        super().__init__(self.message)

    @property
    def error_id(self) -> str:
        return self.context.error_id

    @property
    def timestamp(self) -> datetime:
        return self.context.timestamp

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.__class__.__name__,
            "message": self.message,
            "error_id": self.error_id,
            "timestamp": self.timestamp.isoformat(),
            "component": self.context.component,
            "operation": self.context.operation,
            "details": dict(self.context.details),
            "cause": (
                type(self.cause).__name__
                if self.cause
                else None
            ),
        }

    def traceback(self) -> str:
        return "".join(
            traceback.format_exception(
                self.__class__,
                self,
                self.__traceback__,
            )
        )

    def __str__(self) -> str:
        return self.message

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}"
            f"(message={self.message!r}, "
            f"error_id={self.error_id!r})"
        )


# ==============================================================================
# CORE EXCEPTIONS
# ==============================================================================


class FrameworkError(TradingAIError):
    """
    Generic framework error.
    """

    default_message = "Framework error"


class ConfigurationError(FrameworkError):
    """
    Invalid configuration.
    """

    default_message = "Configuration error"


class InitializationError(FrameworkError):
    """
    Initialization failed.
    """

    default_message = "Initialization error"


class ShutdownError(FrameworkError):
    """
    Shutdown failed.
    """

    default_message = "Shutdown error"


class DependencyError(FrameworkError):
    """
    Missing dependency.
    """

    default_message = "Dependency error"


class StateError(FrameworkError):
    """
    Invalid object state.
    """

    default_message = "Invalid state"


class TimeoutError(FrameworkError):
    """
    Operation timeout.
    """

    default_message = "Operation timeout"


class CancelledError(FrameworkError):
    """
    Operation cancelled.
    """

    default_message = "Operation cancelled"
    # ==============================================================================
# VALIDATION EXCEPTIONS
# ==============================================================================


class ValidationError(TradingAIError):
    """
    Base validation exception.
    """

    default_message = "Validation error"


class TypeValidationError(ValidationError):
    """
    Invalid data type.
    """

    default_message = "Type validation error"


class ValueValidationError(ValidationError):
    """
    Invalid value.
    """

    default_message = "Value validation error"


class RangeValidationError(ValidationError):
    """
    Value outside allowed range.
    """

    default_message = "Range validation error"


class RequiredFieldError(ValidationError):
    """
    Required field missing.
    """

    default_message = "Required field is missing"


class NullValueError(ValidationError):
    """
    Unexpected None value.
    """

    default_message = "Null value is not allowed"


class EnumValidationError(ValidationError):
    """
    Invalid enum value.
    """

    default_message = "Invalid enum value"


class PatternValidationError(ValidationError):
    """
    Regex validation failed.
    """

    default_message = "Pattern validation error"


class LengthValidationError(ValidationError):
    """
    String or collection length validation failed.
    """

    default_message = "Length validation error"


class CollectionValidationError(ValidationError):
    """
    Collection validation failed.
    """

    default_message = "Collection validation error"


class ModelValidationError(ValidationError):
    """
    Model validation failed.
    """

    default_message = "Model validation error"


# ==============================================================================
# SERIALIZATION EXCEPTIONS
# ==============================================================================


class SerializationError(TradingAIError):
    """
    Base serialization exception.
    """

    default_message = "Serialization error"


class JsonSerializationError(SerializationError):
    """
    JSON serialization failed.
    """

    default_message = "JSON serialization error"


class JsonDeserializationError(SerializationError):
    """
    JSON deserialization failed.
    """

    default_message = "JSON deserialization error"


class YamlSerializationError(SerializationError):
    """
    YAML serialization failed.
    """

    default_message = "YAML serialization error"


class YamlDeserializationError(SerializationError):
    """
    YAML deserialization failed.
    """

    default_message = "YAML deserialization error"


class PickleSerializationError(SerializationError):
    """
    Pickle serialization failed.
    """

    default_message = "Pickle serialization error"


class PickleDeserializationError(SerializationError):
    """
    Pickle deserialization failed.
    """

    default_message = "Pickle deserialization error"


# ==============================================================================
# MODEL EXCEPTIONS
# ==============================================================================


class ModelError(TradingAIError):
    """
    Base model exception.
    """

    default_message = "Model error"


class ModelStateError(ModelError):
    """
    Invalid model state.
    """

    default_message = "Invalid model state"


class ModelFrozenError(ModelError):
    """
    Modification attempted on frozen model.
    """

    default_message = "Model is frozen"


class ModelCopyError(ModelError):
    """
    Model copy failed.
    """

    default_message = "Model copy failed"


class ModelVersionError(ModelError):
    """
    Unsupported model version.
    """

    default_message = "Unsupported model version"


# ==============================================================================
# DATABASE EXCEPTIONS
# ==============================================================================


class DatabaseError(TradingAIError):
    """
    Base database exception.
    """

    default_message = "Database error"


class DatabaseConnectionError(DatabaseError):
    """
    Database connection failed.
    """

    default_message = "Database connection failed"


class DatabaseTransactionError(DatabaseError):
    """
    Database transaction failed.
    """

    default_message = "Database transaction failed"


class DatabaseQueryError(DatabaseError):
    """
    Database query failed.
    """

    default_message = "Database query failed"


class DatabaseIntegrityError(DatabaseError):
    """
    Database integrity error.
    """

    default_message = "Database integrity error"


# ==============================================================================
# IO EXCEPTIONS
# ==============================================================================


class IOError(TradingAIError):
    """
    Base IO exception.
    """

    default_message = "IO error"


class FileReadError(IOError):
    """
    File read failed.
    """

    default_message = "Unable to read file"


class FileWriteError(IOError):
    """
    File write failed.
    """

    default_message = "Unable to write file"


class FileNotFoundError(IOError):
    """
    Framework file not found.
    """

    default_message = "File not found"


class DirectoryNotFoundError(IOError):
    """
    Directory not found.
    """

    default_message = "Directory not found"


# ==============================================================================
# NETWORK EXCEPTIONS
# ==============================================================================


class NetworkError(TradingAIError):
    """
    Base network exception.
    """

    default_message = "Network error"


class ConnectionError(NetworkError):
    """
    Connection failed.
    """

    default_message = "Connection failed"


class ConnectionTimeoutError(NetworkError):
    """
    Connection timeout.
    """

    default_message = "Connection timeout"


class AuthenticationError(NetworkError):
    """
    Authentication failed.
    """

    default_message = "Authentication failed"


class AuthorizationError(NetworkError):
    """
    Authorization failed.
    """

    default_message = "Authorization failed"


# ==============================================================================
# SECURITY EXCEPTIONS
# ==============================================================================


class SecurityError(TradingAIError):
    """
    Base security exception.
    """

    default_message = "Security error"


class EncryptionError(SecurityError):
    """
    Encryption failed.
    """

    default_message = "Encryption error"


class DecryptionError(SecurityError):
    """
    Decryption failed.
    """

    default_message = "Decryption error"


class SignatureError(SecurityError):
    """
    Digital signature verification failed.
    """

    default_message = "Signature verification failed"
    # ==============================================================================
# MT5 EXCEPTIONS
# ==============================================================================


class MT5Error(TradingAIError):
    """
    Base MetaTrader 5 exception.
    """

    default_message = "MT5 error"


class MT5ConnectionError(MT5Error):
    """
    Failed to connect to MT5 terminal.
    """

    default_message = "MT5 connection failed"


class MT5InitializationError(MT5Error):
    """
    MT5 initialization failed.
    """

    default_message = "MT5 initialization failed"


class MT5LoginError(MT5Error):
    """
    MT5 login failed.
    """

    default_message = "MT5 login failed"


class MT5SymbolError(MT5Error):
    """
    Symbol not available.
    """

    default_message = "MT5 symbol error"


class MT5HistoryError(MT5Error):
    """
    Historical data error.
    """

    default_message = "MT5 history error"


class MT5OrderError(MT5Error):
    """
    MT5 order execution error.
    """

    default_message = "MT5 order error"


# ==============================================================================
# INDICATOR EXCEPTIONS
# ==============================================================================


class IndicatorError(TradingAIError):
    """
    Base indicator exception.
    """

    default_message = "Indicator error"


class IndicatorCalculationError(IndicatorError):
    """
    Indicator calculation failed.
    """

    default_message = "Indicator calculation failed"


class IndicatorConfigurationError(IndicatorError):
    """
    Invalid indicator configuration.
    """

    default_message = "Indicator configuration error"


class IndicatorDataError(IndicatorError):
    """
    Invalid indicator input data.
    """

    default_message = "Indicator data error"


# ==============================================================================
# BBMA EXCEPTIONS
# ==============================================================================


class BBMAError(TradingAIError):
    """
    Base BBMA exception.
    """

    default_message = "BBMA error"


class BBMASignalError(BBMAError):
    """
    Invalid BBMA signal.
    """

    default_message = "BBMA signal error"


class BBMAConfigurationError(BBMAError):
    """
    Invalid BBMA configuration.
    """

    default_message = "BBMA configuration error"


# ==============================================================================
# SMART MONEY EXCEPTIONS
# ==============================================================================


class SmartMoneyError(TradingAIError):
    """
    Base Smart Money exception.
    """

    default_message = "Smart Money error"


class LiquidityError(SmartMoneyError):
    """
    Liquidity detection failed.
    """

    default_message = "Liquidity detection error"


class OrderBlockError(SmartMoneyError):
    """
    Order Block processing failed.
    """

    default_message = "Order Block error"


class FairValueGapError(SmartMoneyError):
    """
    Fair Value Gap processing failed.
    """

    default_message = "Fair Value Gap error"


class StructureAnalysisError(SmartMoneyError):
    """
    Market structure analysis failed.
    """

    default_message = "Market structure analysis error"


# ==============================================================================
# AI EXCEPTIONS
# ==============================================================================


class AIError(TradingAIError):
    """
    Base AI exception.
    """

    default_message = "AI error"


class AIModelError(AIError):
    """
    AI model error.
    """

    default_message = "AI model error"


class AITrainingError(AIError):
    """
    AI training failed.
    """

    default_message = "AI training failed"


class AIPredictionError(AIError):
    """
    Prediction failed.
    """

    default_message = "AI prediction failed"


class AIValidationError(AIError):
    """
    AI validation failed.
    """

    default_message = "AI validation failed"


# ==============================================================================
# RISK MANAGEMENT EXCEPTIONS
# ==============================================================================


class RiskError(TradingAIError):
    """
    Base risk management exception.
    """

    default_message = "Risk management error"


class RiskLimitExceededError(RiskError):
    """
    Risk limit exceeded.
    """

    default_message = "Risk limit exceeded"


class DrawdownLimitError(RiskError):
    """
    Maximum drawdown exceeded.
    """

    default_message = "Maximum drawdown exceeded"


class MarginError(RiskError):
    """
    Margin validation failed.
    """

    default_message = "Margin error"


# ==============================================================================
# PORTFOLIO EXCEPTIONS
# ==============================================================================


class PortfolioError(TradingAIError):
    """
    Base portfolio exception.
    """

    default_message = "Portfolio error"


class PositionNotFoundError(PortfolioError):
    """
    Position not found.
    """

    default_message = "Position not found"


class PortfolioLimitError(PortfolioError):
    """
    Portfolio limit exceeded.
    """

    default_message = "Portfolio limit exceeded"


# ==============================================================================
# EXECUTION EXCEPTIONS
# ==============================================================================


class ExecutionError(TradingAIError):
    """
    Base execution exception.
    """

    default_message = "Execution error"


class OrderRejectedError(ExecutionError):
    """
    Order rejected.
    """

    default_message = "Order rejected"


class SlippageError(ExecutionError):
    """
    Slippage exceeds configured limit.
    """

    default_message = "Slippage limit exceeded"


class ExecutionTimeoutError(ExecutionError):
    """
    Execution timeout.
    """

    default_message = "Execution timeout"


# ==============================================================================
# BACKTEST EXCEPTIONS
# ==============================================================================


class BacktestError(TradingAIError):
    """
    Base backtesting exception.
    """

    default_message = "Backtest error"


class BacktestConfigurationError(BacktestError):
    """
    Invalid backtest configuration.
    """

    default_message = "Backtest configuration error"


class BacktestDataError(BacktestError):
    """
    Invalid historical data.
    """

    default_message = "Backtest data error"


class StrategyError(BacktestError):
    """
    Strategy execution failed.
    """

    default_message = "Strategy execution error"


# ==============================================================================
# LIVE TRADING EXCEPTIONS
# ==============================================================================


class LiveTradingError(TradingAIError):
    """
    Base live trading exception.
    """

    default_message = "Live trading error"


class TradingSessionError(LiveTradingError):
    """
    Trading session unavailable.
    """

    default_message = "Trading session error"


class MarketClosedError(LiveTradingError):
    """
    Market is closed.
    """

    default_message = "Market is closed"


class EmergencyStopError(LiveTradingError):
    """
    Emergency stop activated.
    """

    default_message = "Emergency stop activated"
    # ==============================================================================
# CONFIGURATION EXCEPTIONS
# ==============================================================================


class ConfigurationFileError(ConfigurationError):
    """
    Configuration file error.
    """

    default_message = "Configuration file error"


class ConfigurationValueError(ConfigurationError):
    """
    Invalid configuration value.
    """

    default_message = "Invalid configuration value"


class EnvironmentVariableError(ConfigurationError):
    """
    Missing or invalid environment variable.
    """

    default_message = "Environment variable error"


# ==============================================================================
# RESOURCE EXCEPTIONS
# ==============================================================================


class ResourceError(TradingAIError):
    """
    Base resource exception.
    """

    default_message = "Resource error"


class MemoryError(ResourceError):
    """
    Memory allocation error.
    """

    default_message = "Memory allocation error"


class ResourceBusyError(ResourceError):
    """
    Resource is busy.
    """

    default_message = "Resource busy"


class ResourceLockedError(ResourceError):
    """
    Resource is locked.
    """

    default_message = "Resource locked"


# ==============================================================================
# CONCURRENCY EXCEPTIONS
# ==============================================================================


class ConcurrencyError(TradingAIError):
    """
    Base concurrency exception.
    """

    default_message = "Concurrency error"


class LockTimeoutError(ConcurrencyError):
    """
    Lock timeout.
    """

    default_message = "Lock timeout"


class DeadlockError(ConcurrencyError):
    """
    Deadlock detected.
    """

    default_message = "Deadlock detected"


class ThreadExecutionError(ConcurrencyError):
    """
    Thread execution failed.
    """

    default_message = "Thread execution failed"


# ==============================================================================
# PLUGIN EXCEPTIONS
# ==============================================================================


class PluginError(TradingAIError):
    """
    Base plugin exception.
    """

    default_message = "Plugin error"


class PluginLoadError(PluginError):
    """
    Plugin loading failed.
    """

    default_message = "Plugin load failed"


class PluginValidationError(PluginError):
    """
    Plugin validation failed.
    """

    default_message = "Plugin validation failed"


# ==============================================================================
# FACTORY EXCEPTIONS
# ==============================================================================


class FactoryError(TradingAIError):
    """
    Base factory exception.
    """

    default_message = "Factory error"


class FactoryRegistrationError(FactoryError):
    """
    Factory registration failed.
    """

    default_message = "Factory registration failed"


class FactoryResolutionError(FactoryError):
    """
    Factory resolution failed.
    """

    default_message = "Factory resolution failed"


# ==============================================================================
# EXPORT
# ==============================================================================

__all__ = [

    # Metadata
    "ErrorContext",

    # Root
    "TradingAIError",

    # Core
    "FrameworkError",
    "ConfigurationError",
    "InitializationError",
    "ShutdownError",
    "DependencyError",
    "StateError",
    "TimeoutError",
    "CancelledError",

    # Validation
    "ValidationError",
    "TypeValidationError",
    "ValueValidationError",
    "RangeValidationError",
    "RequiredFieldError",
    "NullValueError",
    "EnumValidationError",
    "PatternValidationError",
    "LengthValidationError",
    "CollectionValidationError",
    "ModelValidationError",

    # Serialization
    "SerializationError",
    "JsonSerializationError",
    "JsonDeserializationError",
    "YamlSerializationError",
    "YamlDeserializationError",
    "PickleSerializationError",
    "PickleDeserializationError",

    # Model
    "ModelError",
    "ModelStateError",
    "ModelFrozenError",
    "ModelCopyError",
    "ModelVersionError",

    # Database
    "DatabaseError",
    "DatabaseConnectionError",
    "DatabaseTransactionError",
    "DatabaseQueryError",
    "DatabaseIntegrityError",

    # IO
    "IOError",
    "FileReadError",
    "FileWriteError",
    "FileNotFoundError",
    "DirectoryNotFoundError",

    # Network
    "NetworkError",
    "ConnectionError",
    "ConnectionTimeoutError",
    "AuthenticationError",
    "AuthorizationError",

    # Security
    "SecurityError",
    "EncryptionError",
    "DecryptionError",
    "SignatureError",

    # MT5
    "MT5Error",
    "MT5ConnectionError",
    "MT5InitializationError",
    "MT5LoginError",
    "MT5SymbolError",
    "MT5HistoryError",
    "MT5OrderError",

    # Indicator
    "IndicatorError",
    "IndicatorCalculationError",
    "IndicatorConfigurationError",
    "IndicatorDataError",

    # BBMA
    "BBMAError",
    "BBMASignalError",
    "BBMAConfigurationError",

    # Smart Money
    "SmartMoneyError",
    "LiquidityError",
    "OrderBlockError",
    "FairValueGapError",
    "StructureAnalysisError",

    # AI
    "AIError",
    "AIModelError",
    "AITrainingError",
    "AIPredictionError",
    "AIValidationError",

    # Risk
    "RiskError",
    "RiskLimitExceededError",
    "DrawdownLimitError",
    "MarginError",

    # Portfolio
    "PortfolioError",
    "PositionNotFoundError",
    "PortfolioLimitError",

    # Execution
    "ExecutionError",
    "OrderRejectedError",
    "SlippageError",
    "ExecutionTimeoutError",

    # Backtest
    "BacktestError",
    "BacktestConfigurationError",
    "BacktestDataError",
    "StrategyError",

    # Live Trading
    "LiveTradingError",
    "TradingSessionError",
    "MarketClosedError",
    "EmergencyStopError",

    # Configuration
    "ConfigurationFileError",
    "ConfigurationValueError",
    "EnvironmentVariableError",

    # Resources
    "ResourceError",
    "MemoryError",
    "ResourceBusyError",
    "ResourceLockedError",

    # Concurrency
    "ConcurrencyError",
    "LockTimeoutError",
    "DeadlockError",
    "ThreadExecutionError",

    # Plugin
    "PluginError",
    "PluginLoadError",
    "PluginValidationError",

    # Factory
    "FactoryError",
    "FactoryRegistrationError",
    "FactoryResolutionError",
]
