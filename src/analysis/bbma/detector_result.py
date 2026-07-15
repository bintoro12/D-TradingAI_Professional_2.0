"""Unified structural result contract for independent BBMA detectors."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.analysis.bbma.contracts import BBMASignal


@runtime_checkable
class BBMADetectorResult(BBMASignal, Protocol):
    """Name the common immutable output surface implemented by every detector.

    Detector-specific extensions remain valid. Serialization is deliberately
    excluded because Reentry has an additive payload field and serialization
    compatibility is owned by the established signal and validation contracts.
    """


__all__ = ["BBMADetectorResult"]
