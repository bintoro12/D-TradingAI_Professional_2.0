"""Private immutable graph representation for detector confluence."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class _ConfluenceGraph:
    """Mark the valid empty graph before relationship classification exists."""


__all__: list[str] = []
