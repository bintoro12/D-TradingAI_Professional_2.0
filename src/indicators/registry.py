"""
Enterprise Indicator Registry.

Production-ready registry for indicator plugins.
"""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Iterator

from dataclasses import dataclass

from typing import Generic
from typing import TypeVar

from .exceptions import (
    IndicatorAlreadyRegisteredError,
    IndicatorNotRegisteredError,
)
from .metadata import IndicatorCategory
from .metadata import IndicatorMetadata

# ==============================================================================
# TYPE VARIABLES
# ==============================================================================

T = TypeVar("T")

IndicatorFactory = Callable[..., T]

# ==============================================================================
# REGISTRY ENTRY
# ==============================================================================


@dataclass(
    frozen=True,
    slots=True,
)
class RegistryEntry(Generic[T]):
    """
    Immutable registry entry.
    """

    metadata: IndicatorMetadata

    factory: IndicatorFactory[T]

    @property
    def name(self) -> str:
        """
        Indicator unique name.
        """
        return self.metadata.name

    @property
    def category(self) -> IndicatorCategory:
        """
        Indicator category.
        """
        return self.metadata.category

    @property
    def is_overlay(self) -> bool:
        """
        True if indicator is drawn on the chart.
        """
        return self.metadata.is_overlay


# ==============================================================================
# INDICATOR REGISTRY
# ==============================================================================


class IndicatorRegistry(Generic[T]):
    """
    Enterprise registry for indicator factories.
    """

    def __init__(
        self,
    ) -> None:
        self._entries: dict[
            str,
            RegistryEntry[T],
        ] = {}

    # ------------------------------------------------------------------
    # Register
    # ------------------------------------------------------------------

    def register(
        self,
        metadata: IndicatorMetadata,
        factory: IndicatorFactory[T],
    ) -> None:
        """
        Register an indicator factory.
        """

        key = metadata.name.casefold()

        if key in self._entries:
            raise IndicatorAlreadyRegisteredError(
                f"Indicator '{metadata.name}' is already registered."
            )

        self._entries[key] = RegistryEntry(
            metadata=metadata,
            factory=factory,
        )

    # ------------------------------------------------------------------
    # Exists
    # ------------------------------------------------------------------

    def exists(
        self,
        name: str,
    ) -> bool:
        """
        Return True if an indicator exists.
        """

        return name.casefold() in self._entries
        # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------

    def get(
        self,
        name: str,
    ) -> RegistryEntry[T]:
        """
        Return a registry entry.

        Raises:
            IndicatorNotRegisteredError:
                If the indicator is not registered.
        """

        key = name.casefold()

        if key not in self._entries:
            raise IndicatorNotRegisteredError(
                f"Indicator '{name}' is not registered."
            )

        return self._entries[key]

    # ------------------------------------------------------------------
    # Factory
    # ------------------------------------------------------------------

    def create(
        self,
        name: str,
        *args: object,
        **kwargs: object,
    ) -> T:
        """
        Create an indicator instance using its registered factory.
        """

        entry = self.get(name)

        return entry.factory(
            *args,
            **kwargs,
        )

    # ------------------------------------------------------------------
    # Remove
    # ------------------------------------------------------------------

    def unregister(
        self,
        name: str,
    ) -> None:
        """
        Remove a registered indicator.
        """

        key = name.casefold()

        if key not in self._entries:
            raise IndicatorNotRegisteredError(
                f"Indicator '{name}' is not registered."
            )

        del self._entries[key]

    # ------------------------------------------------------------------
    # Maintenance
    # ------------------------------------------------------------------

    def clear(
        self,
    ) -> None:
        """
        Remove every registered indicator.
        """

        self._entries.clear()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def count(
        self,
    ) -> int:
        """
        Number of registered indicators.
        """

        return len(self._entries)

    @property
    def names(
        self,
    ) -> tuple[str, ...]:
        """
        Registered indicator names.
        """

        return tuple(
            sorted(
                self._entries.keys(),
            )
        )

    @property
    def entries(
        self,
    ) -> tuple[RegistryEntry[T], ...]:
        """
        All registry entries.
        """

        return tuple(
            self._entries.values(),
        )

    @property
    def categories(
        self,
    ) -> tuple[IndicatorCategory, ...]:
        """
        Registered indicator categories.
        """

        return tuple(
            sorted(
                {
                    entry.category
                    for entry in self._entries.values()
                },
                key=lambda category: category.value,
            )
        )

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(
        self,
        *,
        category: IndicatorCategory | None = None,
        is_overlay: bool | None = None,
    ) -> tuple[RegistryEntry[T], ...]:
        """
        Search registry entries by metadata.
        """

        results: list[RegistryEntry[T]] = []

        for entry in self._entries.values():

            if (
                category is not None
                and entry.category != category
            ):
                continue

            if (
                is_overlay is not None
                and entry.is_overlay != is_overlay
            ):
                continue

            results.append(entry)

        return tuple(results)
    