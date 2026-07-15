"""Domain exceptions for BBMA detector-confluence intelligence."""

from src.core.exceptions import BBMAError


class ConfluenceError(BBMAError):
    """Base error for detector-confluence processing."""

    default_message = "BBMA confluence error"


class InvalidExecutionResultError(ConfluenceError):
    """Report an invalid execution-layer result contract."""

    default_message = "Invalid BBMA execution result"


class InvalidDetectorContractError(ConfluenceError):
    """Report an invalid detector-result contract."""

    default_message = "Invalid BBMA detector contract"


__all__ = [
    "ConfluenceError",
    "InvalidDetectorContractError",
    "InvalidExecutionResultError",
]
