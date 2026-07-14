"""
TradingAI Professional 2.0
Enterprise Trading Framework

File        : constants.py
Package     : src.core

Description
-----------
Global constants used throughout the TradingAI Professional framework.

Notes
-----
- Do not hardcode constant values in other modules.
- Import all shared constants from this module.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

# ==============================================================================
# FRAMEWORK
# ==============================================================================

FRAMEWORK_NAME: str = "TradingAI Professional"
FRAMEWORK_SHORT_NAME: str = "TradingAI"
FRAMEWORK_VERSION: str = "2.0.0"

DEFAULT_ENCODING: str = "utf-8"
DEFAULT_LOCALE: str = "en_US"

DEFAULT_TIMEZONE: str = "UTC"

# ==============================================================================
# PATHS
# ==============================================================================

ROOT_DIR = Path.cwd()

SRC_DIR = ROOT_DIR / "src"

CONFIG_DIR = ROOT_DIR / "config"

DATA_DIR = ROOT_DIR / "data"

LOG_DIR = ROOT_DIR / "logs"

MODEL_DIR = ROOT_DIR / "models"

CACHE_DIR = ROOT_DIR / "cache"

BACKTEST_DIR = ROOT_DIR / "backtest"

REPORT_DIR = ROOT_DIR / "reports"

TEMP_DIR = ROOT_DIR / "temp"

# ==============================================================================
# FILE EXTENSIONS
# ==============================================================================

JSON_EXTENSION = ".json"

YAML_EXTENSION = ".yaml"

YML_EXTENSION = ".yml"

CSV_EXTENSION = ".csv"

TXT_EXTENSION = ".txt"

LOG_EXTENSION = ".log"

PICKLE_EXTENSION = ".pkl"

# ==============================================================================
# NUMERIC
# ==============================================================================

ZERO = Decimal("0")

ONE = Decimal("1")

TWO = Decimal("2")

THREE = Decimal("3")

FOUR = Decimal("4")

FIVE = Decimal("5")

TEN = Decimal("10")

HUNDRED = Decimal("100")

THOUSAND = Decimal("1000")

MILLION = Decimal("1000000")

# ==============================================================================
# PRICE
# ==============================================================================

DEFAULT_DIGITS = 5

DEFAULT_POINT = Decimal("0.00001")

DEFAULT_PIP = Decimal("0.00010")

DEFAULT_LOT_SIZE = Decimal("1.00")

DEFAULT_MIN_VOLUME = Decimal("0.01")

DEFAULT_MAX_VOLUME = Decimal("100.00")

DEFAULT_VOLUME_STEP = Decimal("0.01")

# ==============================================================================
# RISK MANAGEMENT
# ==============================================================================

DEFAULT_RISK_PERCENT = Decimal("1.0")

MAX_RISK_PERCENT = Decimal("5.0")

DEFAULT_RISK_REWARD = Decimal("2.0")

DEFAULT_MAX_OPEN_TRADES = 5

DEFAULT_MAX_DAILY_LOSS = Decimal("5.0")

DEFAULT_MAX_DRAWDOWN = Decimal("20.0")

# ==============================================================================
# INDICATOR DEFAULTS
# ==============================================================================

EMA_FAST_PERIOD = 20

EMA_SLOW_PERIOD = 50

EMA_TREND_PERIOD = 200

RSI_PERIOD = 14

ADX_PERIOD = 14

ATR_PERIOD = 14

STOCH_PERIOD = 14

MACD_FAST = 12

MACD_SLOW = 26

MACD_SIGNAL = 9

BB_PERIOD = 20

BB_DEVIATION = Decimal("2.0")

# ==============================================================================
# SMART MONEY
# ==============================================================================

SWING_LOOKBACK = 20

OB_LOOKBACK = 50

FVG_LOOKBACK = 50

LIQUIDITY_LOOKBACK = 100

BOS_CONFIRMATION = 2

CHOCH_CONFIRMATION = 2

# ==============================================================================
# AI ENGINE
# ==============================================================================

DEFAULT_AI_THRESHOLD = Decimal("0.70")

DEFAULT_AI_CONFIDENCE = Decimal("0.80")

DEFAULT_AI_BATCH_SIZE = 128

DEFAULT_AI_EPOCHS = 100

# ==============================================================================
# LOGGING
# ==============================================================================

DEFAULT_LOG_LEVEL = "INFO"

DEFAULT_LOG_FORMAT = (
    "%(asctime)s | "
    "%(levelname)s | "
    "%(name)s | "
    "%(message)s"
)

DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ==============================================================================
# NETWORK
# ==============================================================================

DEFAULT_TIMEOUT = 30

DEFAULT_RETRY = 3

DEFAULT_RETRY_DELAY = 5

# ==============================================================================
# EXPORT
# ==============================================================================

__all__ = [
    name
    for name in globals()
    if name.isupper()
]
# ==============================================================================
# MT5 DEFAULTS
# ==============================================================================

DEFAULT_MT5_TIMEOUT = 60

DEFAULT_MT5_MAX_BARS = 100_000

DEFAULT_MT5_MAX_RETRIES = 5

DEFAULT_MT5_DEVIATION = 10

DEFAULT_MAGIC_NUMBER = 20260001

DEFAULT_COMMENT = "TradingAI Professional"

DEFAULT_HISTORY_DAYS = 365

# ==============================================================================
# BACKTEST
# ==============================================================================

DEFAULT_INITIAL_BALANCE = Decimal("10000.00")

DEFAULT_LEVERAGE = 100

DEFAULT_COMMISSION = Decimal("0.00")

DEFAULT_SLIPPAGE = Decimal("0.00")

DEFAULT_SPREAD = Decimal("0.00010")

DEFAULT_SWAP_LONG = Decimal("0.00")

DEFAULT_SWAP_SHORT = Decimal("0.00")

DEFAULT_BACKTEST_BATCH_SIZE = 1000

DEFAULT_MAX_BACKTEST_CANDLES = 1_000_000

# ==============================================================================
# PORTFOLIO
# ==============================================================================

DEFAULT_MAX_POSITIONS = 20

DEFAULT_MAX_SYMBOLS = 30

DEFAULT_MAX_PENDING_ORDERS = 20

DEFAULT_MAX_EXPOSURE = Decimal("100.0")

DEFAULT_MAX_SYMBOL_EXPOSURE = Decimal("20.0")

# ==============================================================================
# CACHE
# ==============================================================================

DEFAULT_CACHE_SIZE = 2048

DEFAULT_CACHE_TTL = 300

DEFAULT_CACHE_DIRECTORY = CACHE_DIR

# ==============================================================================
# DATABASE
# ==============================================================================

DEFAULT_DATABASE_NAME = "tradingai.db"

DEFAULT_DATABASE_TIMEOUT = 30

DEFAULT_DATABASE_POOL_SIZE = 10

DEFAULT_DATABASE_PAGE_SIZE = 4096

# ==============================================================================
# CONFIGURATION
# ==============================================================================

DEFAULT_CONFIG_FILE = "config.yaml"

DEFAULT_ENV_FILE = ".env"

DEFAULT_SETTINGS_FILE = "settings.json"

# ==============================================================================
# THREADING
# ==============================================================================

DEFAULT_WORKERS = 4

DEFAULT_QUEUE_SIZE = 1000

DEFAULT_TASK_TIMEOUT = 60

# ==============================================================================
# PERFORMANCE
# ==============================================================================

MAX_SYMBOL_LENGTH = 32

MAX_COMMENT_LENGTH = 64

MAX_LOG_MESSAGE_LENGTH = 4096

MAX_JSON_INDENT = 4

MAX_BATCH_SIZE = 10000

# ==============================================================================
# DATE & TIME
# ==============================================================================

DEFAULT_DATE_FORMAT_ISO = "%Y-%m-%d"

DEFAULT_TIME_FORMAT_ISO = "%H:%M:%S"

DEFAULT_DATETIME_FORMAT_ISO = "%Y-%m-%d %H:%M:%S"

DEFAULT_TIMESTAMP_FORMAT = "%Y%m%d%H%M%S"

SECONDS_PER_MINUTE = 60

SECONDS_PER_HOUR = 3600

SECONDS_PER_DAY = 86400

MINUTES_PER_HOUR = 60

HOURS_PER_DAY = 24

DAYS_PER_WEEK = 7

MONTHS_PER_YEAR = 12

# ==============================================================================
# FILE BUFFER
# ==============================================================================

DEFAULT_BUFFER_SIZE = 8192

DEFAULT_CHUNK_SIZE = 4096

DEFAULT_STREAM_BUFFER = 65536

# ==============================================================================
# FLOAT TOLERANCE
# ==============================================================================

EPSILON = Decimal("0.00000001")

FLOAT_TOLERANCE = 1e-9

# ==============================================================================
# BOOLEAN
# ==============================================================================

ENABLED = True

DISABLED = False

YES = True

NO = False

# ==============================================================================
# STRINGS
# ==============================================================================

EMPTY_STRING = ""

SPACE = " "

NEWLINE = "\n"

TAB = "\t"

COMMA = ","

DOT = "."

COLON = ":"

SEMICOLON = ";"

PIPE = "|"

UNDERSCORE = "_"

DASH = "-"

SLASH = "/"

BACKSLASH = "\\"

# ==============================================================================
# STATUS
# ==============================================================================

STATUS_SUCCESS = "SUCCESS"

STATUS_FAILED = "FAILED"

STATUS_RUNNING = "RUNNING"

STATUS_PENDING = "PENDING"

STATUS_CANCELLED = "CANCELLED"

STATUS_COMPLETED = "COMPLETED"

STATUS_INITIALIZED = "INITIALIZED"

STATUS_CONNECTED = "CONNECTED"

STATUS_DISCONNECTED = "DISCONNECTED"

# ==============================================================================
# ENVIRONMENT
# ==============================================================================

ENV_DEVELOPMENT = "development"

ENV_TESTING = "testing"

ENV_STAGING = "staging"

ENV_PRODUCTION = "production"

# ==============================================================================
# APPLICATION
# ==============================================================================

APPLICATION_AUTHOR = "TradingAI Professional"

APPLICATION_LICENSE = "MIT"

APPLICATION_COPYRIGHT = "Copyright © 2026 TradingAI Professional"

APPLICATION_WEBSITE = ""

APPLICATION_SUPPORT_EMAIL = ""

# ==============================================================================
# TRADING LIMITS
# ==============================================================================

MIN_PRICE = Decimal("0.00000001")

MAX_PRICE = Decimal("1000000")

MIN_STOP_LOSS = Decimal("0.0")

MAX_STOP_LOSS = Decimal("100000")

MIN_TAKE_PROFIT = Decimal("0.0")

MAX_TAKE_PROFIT = Decimal("100000")

MIN_RISK_REWARD = Decimal("0.1")

MAX_RISK_REWARD = Decimal("100.0")

MIN_LOT = Decimal("0.01")

MAX_LOT = Decimal("100.0")

LOT_STEP = Decimal("0.01")

# ==============================================================================
# SCORING
# ==============================================================================

MIN_SCORE = 0.0

MAX_SCORE = 100.0

DEFAULT_SCORE = 50.0

SIGNAL_THRESHOLD_BUY = 70.0

SIGNAL_THRESHOLD_SELL = 30.0

AI_CONFIDENCE_THRESHOLD = 0.80

# ==============================================================================
# BACKTEST LIMITS
# ==============================================================================

MIN_BACKTEST_BARS = 100

MAX_BACKTEST_BARS = 10_000_000

DEFAULT_WARMUP_BARS = 500

DEFAULT_LOOKBACK_BARS = 500

# ==============================================================================
# ENGINE LIMITS
# ==============================================================================

MAX_INDICATORS = 100

MAX_STRATEGIES = 100

MAX_RULES = 1000

MAX_SIGNALS = 1000

MAX_SYMBOL_CACHE = 1000

MAX_CANDLE_CACHE = 1_000_000

# ==============================================================================
# ERROR CODES
# ==============================================================================

ERROR_SUCCESS = 0

ERROR_UNKNOWN = -1

ERROR_TIMEOUT = -2

ERROR_CONNECTION = -3

ERROR_VALIDATION = -4

ERROR_CONFIGURATION = -5

ERROR_SERIALIZATION = -6

ERROR_DESERIALIZATION = -7

ERROR_DATABASE = -8

ERROR_IO = -9

ERROR_MT5 = -10

ERROR_AI = -11

ERROR_BACKTEST = -12

ERROR_ORDER = -13

ERROR_RISK = -14

ERROR_ENGINE = -15

# ==============================================================================
# EXIT CODES
# ==============================================================================

EXIT_SUCCESS = 0

EXIT_FAILURE = 1

EXIT_CONFIGURATION_ERROR = 2

EXIT_DATABASE_ERROR = 3

EXIT_NETWORK_ERROR = 4

EXIT_RUNTIME_ERROR = 5

# ==============================================================================
# METADATA
# ==============================================================================

DEFAULT_SCHEMA_VERSION = 1

DEFAULT_MODEL_VERSION = "1.0.0"

DEFAULT_API_VERSION = "v1"

# ==============================================================================
# INTERNAL
# ==============================================================================

NOT_SET = object()

UNLIMITED = -1

UNKNOWN = "UNKNOWN"

AUTO = "AUTO"

# ==============================================================================
# EXPORT
# ==============================================================================

__all__ = sorted(
    name
    for name in globals()
    if (
        name.isupper()
        and not name.startswith("_")
    )
)
