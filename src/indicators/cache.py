"""
Enterprise indicator cache.

Caches immutable IndicatorResult objects.
"""

from __future__ import annotations

from collections.abc import Iterator

from typing import Generic
from typing import TypeVar

from .result import IndicatorResult

# ==============================================================================
# TYPE VARIABLES
# ==============================================================================

T = TypeVar(
    "T",
    bound=IndicatorResult,
)

# ==============================================================================
# CACHE
# ==============================================================================


class IndicatorCache(Generic[T]):
    """
    Enterprise cache for indicator results.
    """

    def __init__(
        self,
    ) -> None:

        self._cache: dict[
            str,
            T,
        ] = {}

    # ------------------------------------------------------------------
    # Store
    # ------------------------------------------------------------------

    def put(
        self,
        key: str,
        value: T,
    ) -> None:
        """
        Store a result in the cache.
        """

        self._cache[key] = value

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def contains(
        self,
        key: str,
    ) -> bool:
        """
        Return True if a cache entry exists.
        """

        return key in self._cache
        # ------------------------------------------------------------------
    # Retrieve
    # ------------------------------------------------------------------

    def get(
        self,
        key: str,
    ) -> T | None:
        """
        Return a cached result.

        Returns:
            The cached result if present, otherwise None.
        """

        return self._cache.get(key)

    # ------------------------------------------------------------------
    # Remove
    # ------------------------------------------------------------------

    def remove(
        self,
        key: str,
    ) -> None:
        """
        Remove a cache entry.

        Does nothing if the key does not exist.
        """

        self._cache.pop(
            key,
            None,
        )

    # ------------------------------------------------------------------
    # Maintenance
    # ------------------------------------------------------------------

    def clear(
        self,
    ) -> None:
        """
        Remove every cached entry.
        """

        self._cache.clear()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def count(
        self,
    ) -> int:
        """
        Number of cached entries.
        """

        return len(self._cache)

    @property
    def keys(
        self,
    ) -> tuple[str, ...]:
        """
        Return all cache keys.
        """

        return tuple(
            self._cache.keys(),
        )

    @property
    def values(
        self,
    ) -> tuple[T, ...]:
        """
        Return all cached results.
        """

        return tuple(
            self._cache.values(),
        )

    @property
    def items(
        self,
    ) -> tuple[tuple[str, T], ...]:
        """
        Return all cache entries.
        """

        return tuple(
            self._cache.items(),
        )
        # ------------------------------------------------------------------
    # Dunder Methods
    # ------------------------------------------------------------------

    def __contains__(
        self,
        key: object,
    ) -> bool:
        """
        Return True if a cache key exists.
        """

        if not isinstance(
            key,
            str,
        ):
            return False

        return self.contains(
            key,
        )

    def __len__(
        self,
    ) -> int:
        """
        Return the number of cached entries.
        """

        return self.count

    def __iter__(
        self,
    ) -> Iterator[tuple[str, T]]:
        """
        Iterate over cache entries.
        """

        return iter(
            self._cache.items(),
        )

    def __repr__(
        self,
    ) -> str:
        """
        Return a developer-friendly representation.
        """

        return (
            f"{self.__class__.__name__}"
            f"(count={self.count})"
        )


# ==============================================================================
# EXPORTS
# ==============================================================================

__all__ = [
    "IndicatorCache",
]