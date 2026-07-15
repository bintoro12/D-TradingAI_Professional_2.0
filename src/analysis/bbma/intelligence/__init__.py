"""Public API for structural BBMA detector-confluence intelligence."""

from .contracts import DetectorAgreement, DetectorConflict, DetectorConfluence
from .engine import DetectorConfluenceEngine
from .exceptions import (
    ConfluenceError,
    InvalidDetectorContractError,
    InvalidExecutionResultError,
)

__all__ = [
    "ConfluenceError",
    "DetectorAgreement",
    "DetectorConflict",
    "DetectorConfluence",
    "DetectorConfluenceEngine",
    "InvalidDetectorContractError",
    "InvalidExecutionResultError",
]
