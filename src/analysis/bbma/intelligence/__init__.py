"""Public API for structural BBMA detector-confluence intelligence."""

from .contracts import (
    DetectorAgreement,
    DetectorConflict,
    DetectorConfluence,
    DetectorPair,
    DetectorRelationship,
    RelationshipKind,
)
from .engine import DetectorConfluenceEngine
from .exceptions import (
    ConfluenceError,
    InvalidDetectorContractError,
    InvalidExecutionResultError,
)
from .pair_generator import DetectorPairGenerator

__all__ = [
    "ConfluenceError",
    "DetectorAgreement",
    "DetectorConflict",
    "DetectorConfluence",
    "DetectorConfluenceEngine",
    "DetectorPair",
    "DetectorPairGenerator",
    "DetectorRelationship",
    "InvalidDetectorContractError",
    "InvalidExecutionResultError",
    "RelationshipKind",
]
