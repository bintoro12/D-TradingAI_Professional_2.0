"""
TradingAI Professional 2.0
Enterprise Trading Framework

File        : enums.py
Package     : src.core

Description
-----------
Central enumeration definitions used across the framework.
"""

from __future__ import annotations

from enum import Enum
from enum import IntEnum
from enum import StrEnum
from enum import auto


# ==============================================================================
# FRAMEWORK
# ==============================================================================


class FrameworkState(StrEnum):
    """
    Framework lifecycle state.
    """

    INITIALIZING = auto()

    READY = auto()

    RUNNING = auto()

    STOPPING = auto()

    STOPPED = auto()

    ERROR = auto()


class Environment(StrEnum):
    """
    Runtime environment.
    """

    DEVELOPMENT = auto()

    TESTING = auto()

    STAGING = auto()

    PRODUCTION = auto()


class LogLevel(StrEnum):
    """
    Logging level.
    """

    DEBUG = auto()

    INFO = auto()

    WARNING = auto()

    ERROR = auto()

    CRITICAL = auto()


# ==============================================================================
# MARKET
# ==============================================================================


class MarketType(StrEnum):

    FOREX = auto()

    STOCK = auto()

    FUTURES = auto()

    CFD = auto()

    CRYPTO = auto()

    INDEX = auto()

    COMMODITY = auto()


class Timeframe(StrEnum):

    M1 = auto()

    M2 = auto()

    M3 = auto()

    M4 = auto()

    M5 = auto()

    M10 = auto()

    M15 = auto()

    M20 = auto()

    M30 = auto()

    H1 = auto()

    H2 = auto()

    H4 = auto()

    H6 = auto()

    H8 = auto()

    H12 = auto()

    D1 = auto()

    W1 = auto()

    MN1 = auto()


class PriceType(StrEnum):

    OPEN = auto()

    HIGH = auto()

    LOW = auto()

    CLOSE = auto()

    MEDIAN = auto()

    TYPICAL = auto()

    WEIGHTED = auto()


class BrokerType(StrEnum):

    MT4 = auto()

    MT5 = auto()

    FIX = auto()

    REST = auto()

    WEBSOCKET = auto()


class DataSource(StrEnum):

    LIVE = auto()

    HISTORY = auto()

    BACKTEST = auto()

    SIMULATION = auto()
    # ==============================================================================
# TRADING
# ==============================================================================


class PositionType(StrEnum):
    """
    Trading position type.
    """

    LONG = auto()

    SHORT = auto()

    BOTH = auto()

    NONE = auto()


class OrderSide(StrEnum):
    """
    Order side.
    """

    BUY = auto()

    SELL = auto()


class OrderType(StrEnum):
    """
    Order type.
    """

    MARKET = auto()

    LIMIT = auto()

    STOP = auto()

    STOP_LIMIT = auto()


class PendingOrderType(StrEnum):
    """
    Pending order type.
    """

    BUY_LIMIT = auto()

    SELL_LIMIT = auto()

    BUY_STOP = auto()

    SELL_STOP = auto()

    BUY_STOP_LIMIT = auto()

    SELL_STOP_LIMIT = auto()


class OrderStatus(StrEnum):
    """
    Order status.
    """

    CREATED = auto()

    PENDING = auto()

    SUBMITTED = auto()

    ACCEPTED = auto()

    PARTIALLY_FILLED = auto()

    FILLED = auto()

    CANCELLED = auto()

    REJECTED = auto()

    EXPIRED = auto()

    FAILED = auto()


class PositionStatus(StrEnum):
    """
    Position status.
    """

    OPEN = auto()

    CLOSED = auto()

    PARTIAL = auto()

    PENDING = auto()


class TradeDirection(StrEnum):
    """
    Trade direction.
    """

    BUY = auto()

    SELL = auto()

    FLAT = auto()


class TradeStatus(StrEnum):
    """
    Trade lifecycle.
    """

    CREATED = auto()

    WAITING = auto()

    OPEN = auto()

    MANAGING = auto()

    CLOSED = auto()

    CANCELLED = auto()

    FAILED = auto()


# ==============================================================================
# SIGNAL
# ==============================================================================


class SignalType(StrEnum):
    """
    Trading signal.
    """

    STRONG_BUY = auto()

    BUY = auto()

    WEAK_BUY = auto()

    NEUTRAL = auto()

    WEAK_SELL = auto()

    SELL = auto()

    STRONG_SELL = auto()


class SignalStrength(IntEnum):
    """
    Signal strength.
    """

    VERY_WEAK = 10

    WEAK = 25

    MODERATE = 50

    STRONG = 75

    VERY_STRONG = 100


class SignalSource(StrEnum):
    """
    Signal origin.
    """

    MANUAL = auto()

    INDICATOR = auto()

    BBMA = auto()

    SMART_MONEY = auto()

    AI = auto()

    HYBRID = auto()


# ==============================================================================
# TREND
# ==============================================================================


class TrendDirection(StrEnum):
    """
    Trend direction.
    """

    BULLISH = auto()

    BEARISH = auto()

    SIDEWAYS = auto()

    UNKNOWN = auto()


class TrendStrength(IntEnum):
    """
    Trend strength.
    """

    VERY_WEAK = 20

    WEAK = 40

    NORMAL = 60

    STRONG = 80

    VERY_STRONG = 100


class TrendPhase(StrEnum):
    """
    Market trend phase.
    """

    ACCUMULATION = auto()

    MARKUP = auto()

    DISTRIBUTION = auto()

    MARKDOWN = auto()


# ==============================================================================
# MARKET
# ==============================================================================


class MarketState(StrEnum):
    """
    Market state.
    """

    TRENDING = auto()

    RANGING = auto()

    BREAKOUT = auto()

    REVERSAL = auto()

    CONSOLIDATION = auto()

    VOLATILE = auto()


class SessionType(StrEnum):
    """
    Trading session.
    """

    SYDNEY = auto()

    TOKYO = auto()

    LONDON = auto()

    NEW_YORK = auto()

    OVERLAP = auto()


class VolatilityLevel(StrEnum):
    """
    Volatility classification.
    """

    VERY_LOW = auto()

    LOW = auto()

    NORMAL = auto()

    HIGH = auto()

    VERY_HIGH = auto()
    # ==============================================================================
# RISK MANAGEMENT
# ==============================================================================


class RiskLevel(StrEnum):
    """
    Trading risk level.
    """

    VERY_LOW = auto()

    LOW = auto()

    MEDIUM = auto()

    HIGH = auto()

    VERY_HIGH = auto()


class RiskAction(StrEnum):
    """
    Risk engine decision.
    """

    ALLOW = auto()

    REDUCE = auto()

    BLOCK = auto()

    CLOSE = auto()


class DrawdownLevel(StrEnum):
    """
    Drawdown severity.
    """

    SAFE = auto()

    WARNING = auto()

    DANGER = auto()

    CRITICAL = auto()


# ==============================================================================
# EXECUTION
# ==============================================================================


class ExecutionMode(StrEnum):
    """
    Order execution mode.
    """

    LIVE = auto()

    PAPER = auto()

    BACKTEST = auto()

    SIMULATION = auto()


class ExecutionStatus(StrEnum):
    """
    Execution status.
    """

    IDLE = auto()

    RUNNING = auto()

    PAUSED = auto()

    STOPPED = auto()

    FAILED = auto()


class FillPolicy(StrEnum):
    """
    Order fill policy.
    """

    FOK = auto()

    IOC = auto()

    RETURN = auto()


class TimeInForce(StrEnum):
    """
    Order lifetime.
    """

    GTC = auto()

    DAY = auto()

    SPECIFIED = auto()

    SPECIFIED_DAY = auto()


# ==============================================================================
# AI
# ==============================================================================


class AIModelType(StrEnum):
    """
    AI model type.
    """

    MACHINE_LEARNING = auto()

    DEEP_LEARNING = auto()

    REINFORCEMENT = auto()

    ENSEMBLE = auto()

    RULE_BASED = auto()


class AIState(StrEnum):
    """
    AI lifecycle.
    """

    UNTRAINED = auto()

    TRAINING = auto()

    TRAINED = auto()

    VALIDATING = auto()

    READY = auto()

    ERROR = auto()


class DecisionType(StrEnum):
    """
    AI decision.
    """

    BUY = auto()

    SELL = auto()

    HOLD = auto()

    CLOSE = auto()

    IGNORE = auto()


class ConfidenceLevel(StrEnum):
    """
    AI confidence level.
    """

    VERY_LOW = auto()

    LOW = auto()

    MEDIUM = auto()

    HIGH = auto()

    VERY_HIGH = auto()


# ==============================================================================
# VALIDATION
# ==============================================================================


class ValidationState(StrEnum):
    """
    Validation state.
    """

    UNKNOWN = auto()

    VALID = auto()

    INVALID = auto()

    WARNING = auto()


class ValidationSeverity(StrEnum):
    """
    Validation severity.
    """

    INFO = auto()

    WARNING = auto()

    ERROR = auto()

    CRITICAL = auto()


# ==============================================================================
# ENGINE
# ==============================================================================


class EngineState(StrEnum):
    """
    Engine lifecycle.
    """

    CREATED = auto()

    INITIALIZED = auto()

    STARTING = auto()

    RUNNING = auto()

    PAUSED = auto()

    STOPPING = auto()

    STOPPED = auto()

    FAILED = auto()


class EngineType(StrEnum):
    """
    Engine category.
    """

    INDICATOR = auto()

    BBMA = auto()

    SMART_MONEY = auto()

    AI = auto()

    RISK = auto()

    EXECUTION = auto()

    PORTFOLIO = auto()

    BACKTEST = auto()

    LIVE = auto()


# ==============================================================================
# TASK
# ==============================================================================


class TaskState(StrEnum):
    """
    Task execution state.
    """

    CREATED = auto()

    QUEUED = auto()

    RUNNING = auto()

    SUCCESS = auto()

    FAILED = auto()

    CANCELLED = auto()

    TIMEOUT = auto()


class Priority(IntEnum):
    """
    Task priority.
    """

    LOW = 10

    NORMAL = 50

    HIGH = 80

    CRITICAL = 100


# ==============================================================================
# APPLICATION
# ==============================================================================


class ApplicationState(StrEnum):
    """
    Application lifecycle.
    """

    CREATED = auto()

    STARTING = auto()

    RUNNING = auto()

    SHUTTING_DOWN = auto()

    STOPPED = auto()

    ERROR = auto()


class ComponentState(StrEnum):
    """
    Component lifecycle.
    """

    CREATED = auto()

    INITIALIZED = auto()

    READY = auto()

    RUNNING = auto()

    DISABLED = auto()

    STOPPED = auto()

    FAILED = auto()
    # ==============================================================================
# CACHE
# ==============================================================================


class CacheState(StrEnum):
    """
    Cache lifecycle state.
    """

    EMPTY = auto()

    LOADING = auto()

    READY = auto()

    FULL = auto()

    EXPIRED = auto()

    INVALID = auto()


class CachePolicy(StrEnum):
    """
    Cache replacement strategy.
    """

    LRU = auto()

    LFU = auto()

    FIFO = auto()

    NONE = auto()


# ==============================================================================
# DATABASE
# ==============================================================================


class DatabaseState(StrEnum):
    """
    Database connection state.
    """

    DISCONNECTED = auto()

    CONNECTING = auto()

    CONNECTED = auto()

    RECONNECTING = auto()

    FAILED = auto()

    CLOSED = auto()


class TransactionState(StrEnum):
    """
    Database transaction state.
    """

    IDLE = auto()

    ACTIVE = auto()

    COMMITTED = auto()

    ROLLED_BACK = auto()

    FAILED = auto()


# ==============================================================================
# SERIALIZATION
# ==============================================================================


class SerializationFormat(StrEnum):
    """
    Serialization format.
    """

    JSON = auto()

    YAML = auto()

    PICKLE = auto()

    CSV = auto()

    XML = auto()


class SerializationState(StrEnum):
    """
    Serialization state.
    """

    READY = auto()

    SERIALIZING = auto()

    DESERIALIZING = auto()

    COMPLETED = auto()

    FAILED = auto()


# ==============================================================================
# NOTIFICATION
# ==============================================================================


class NotificationLevel(StrEnum):
    """
    Notification severity.
    """

    INFO = auto()

    SUCCESS = auto()

    WARNING = auto()

    ERROR = auto()

    CRITICAL = auto()


class NotificationChannel(StrEnum):
    """
    Notification destination.
    """

    CONSOLE = auto()

    FILE = auto()

    EMAIL = auto()

    TELEGRAM = auto()

    DISCORD = auto()

    WEBHOOK = auto()


# ==============================================================================
# FILE
# ==============================================================================


class FileState(StrEnum):
    """
    File state.
    """

    CREATED = auto()

    OPENED = auto()

    CLOSED = auto()

    SAVED = auto()

    DELETED = auto()

    ERROR = auto()


# ==============================================================================
# COLOR
# ==============================================================================


class Color(StrEnum):
    """
    Generic color.
    """

    RED = auto()

    GREEN = auto()

    BLUE = auto()

    YELLOW = auto()

    CYAN = auto()

    MAGENTA = auto()

    WHITE = auto()

    BLACK = auto()

    GRAY = auto()


# ==============================================================================
# EXIT CODE
# ==============================================================================


class ExitCode(IntEnum):
    """
    Application exit code.
    """

    SUCCESS = 0

    FAILURE = 1

    CONFIGURATION_ERROR = 2

    VALIDATION_ERROR = 3

    DATABASE_ERROR = 4

    NETWORK_ERROR = 5

    RUNTIME_ERROR = 6

    UNKNOWN_ERROR = 255


# ==============================================================================
# ERROR CODE
# ==============================================================================


class ErrorCode(IntEnum):
    """
    Framework error code.
    """

    SUCCESS = 0

    UNKNOWN = 1000

    VALIDATION = 1001

    SERIALIZATION = 1002

    DESERIALIZATION = 1003

    CONFIGURATION = 1004

    DATABASE = 1005

    NETWORK = 1006

    TIMEOUT = 1007

    MT5 = 1008

    INDICATOR = 1009

    BBMA = 1010

    SMART_MONEY = 1011

    AI = 1012

    EXECUTION = 1013

    PORTFOLIO = 1014

    BACKTEST = 1015

    LIVE_TRADING = 1016


# ==============================================================================
# PERMISSION
# ==============================================================================


class Permission(StrEnum):
    """
    System permission.
    """

    READ = auto()

    WRITE = auto()

    EXECUTE = auto()

    DELETE = auto()

    ADMIN = auto()


# ==============================================================================
# EXPORT
# ==============================================================================


__all__ = tuple(
    name
    for name, value in globals().items()
    if (
        isinstance(value, type)
        and issubclass(value, Enum)
    )
)