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


class DetectorPairEvidenceError(ConfluenceError):
    """Report unavailable or ambiguous detector-pair evidence."""

    default_message = "Invalid BBMA detector-pair evidence"


__all__ = [
    "ConfluenceError",
    "DetectorPairEvidenceError",
    "InvalidDetectorContractError",
    "InvalidExecutionResultError",
]
