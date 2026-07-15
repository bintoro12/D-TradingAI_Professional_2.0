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
    DetectorPairEvidenceError,
    InvalidDetectorContractError,
    InvalidExecutionResultError,
    RelationshipClassificationError,
)
from .pair_evidence import DetectorPairEvidence, DetectorPairEvidenceFactory
from .pair_generator import DetectorPairGenerator
from .relationship_classifier import RelationshipClassifier, RelationshipRule
from .relationship_rules import RelationshipRuleRegistry, RelationshipRuleSet

__all__ = [
    "ConfluenceError",
    "DetectorAgreement",
    "DetectorConflict",
    "DetectorConfluence",
    "DetectorConfluenceEngine",
    "DetectorPair",
    "DetectorPairEvidence",
    "DetectorPairEvidenceError",
    "DetectorPairEvidenceFactory",
    "DetectorPairGenerator",
    "DetectorRelationship",
    "InvalidDetectorContractError",
    "InvalidExecutionResultError",
    "RelationshipClassificationError",
    "RelationshipClassifier",
    "RelationshipRule",
    "RelationshipRuleRegistry",
    "RelationshipRuleSet",
    "RelationshipKind",
]
