"""Abstract base implementation for technical indicators."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Iterable, Iterator
from hashlib import sha256
from typing import TypeVar

from .cache import IndicatorCache
from .config import IndicatorConfig
from .exceptions import (
    IndicatorCalculationError,
    IndicatorValidationError,
)
from .metadata import IndicatorMetadata
from .result import IndicatorResult

InputT = TypeVar("InputT")
ResultT = TypeVar("ResultT", bound=IndicatorResult)


class Indicator[InputT, ResultT: IndicatorResult](ABC):
    """Provide the lifecycle and template method for technical indicators.

    Subclasses implement :meth:`_calculate` and may override validation and
    lifecycle hooks. The base class coordinates initialization, validation,
    caching, calculation, and streaming state without prescribing a market-data
    representation.

    Args:
        metadata: Immutable descriptive metadata for the indicator.
        config: Immutable runtime configuration. A default configuration is used
            when one is not supplied.
        cache: Optional cache used for calculation results.
    """

    def __init__(
        self,
        *,
        metadata: IndicatorMetadata,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[ResultT] | None = None,
    ) -> None:
        """Initialize an indicator with its immutable dependencies."""
        self._metadata = metadata
        self._config = config if config is not None else IndicatorConfig()
        self._cache = cache if cache is not None else IndicatorCache()
        self._initialized = False
        self._stream_inputs: deque[InputT] = deque()
        self._last_result: ResultT | None = None

    @property
    def metadata(self) -> IndicatorMetadata:
        """Return immutable indicator metadata."""
        return self._metadata

    @property
    def config(self) -> IndicatorConfig:
        """Return immutable indicator configuration."""
        return self._config

    @property
    def cache(self) -> IndicatorCache[ResultT]:
        """Return the result cache used by this indicator."""
        return self._cache

    @property
    def is_initialized(self) -> bool:
        """Return whether indicator initialization has completed."""
        return self._initialized

    @property
    def last_result(self) -> ResultT | None:
        """Return the most recently calculated result, if available."""
        return self._last_result

    @property
    def stream_size(self) -> int:
        """Return the number of inputs retained for streaming calculations."""
        return len(self._stream_inputs)

    @property
    def stream_inputs(self) -> tuple[InputT, ...]:
        """Return an immutable snapshot of retained streaming inputs."""
        return tuple(self._stream_inputs)

    def initialize(self) -> None:
        """Initialize the indicator once and validate its configuration."""
        if self._initialized:
            return

        self._config.validate()
        self.on_initialize()
        self._initialized = True

    def reset(self) -> None:
        """Clear cached runtime state while retaining metadata and configuration."""
        self._cache.clear()
        self._stream_inputs.clear()
        self._last_result = None
        self.on_reset()

    def close(self) -> None:
        """Release transient state and mark the indicator uninitialized."""
        self.reset()
        self._initialized = False
        self.on_close()

    def calculate(self, data: InputT, *, use_cache: bool = True) -> ResultT:
        """Calculate an indicator result using the validation pipeline.

        Args:
            data: Input accepted by the concrete indicator.
            use_cache: Whether a matching cached result may be returned.

        Returns:
            The validated indicator result.

        Raises:
            IndicatorValidationError: If input validation fails.
            IndicatorCalculationError: If calculation produces an invalid result.
        """
        self.initialize()
        validated_data = self._validate(data)
        cache_key = self._cache_key(validated_data)

        if use_cache and self._config.cache_enabled:
            cached_result = self._cache.get(cache_key)
            if cached_result is not None:
                self._last_result = cached_result
                self.on_cache_hit(validated_data, cached_result)
                return cached_result

        self.on_before_calculate(validated_data)

        try:
            result = self._calculate(validated_data)
        except Exception as exc:
            self.on_error(exc)
            raise

        self._validate_result(result)
        self._last_result = result

        if use_cache and self._config.cache_enabled:
            self._cache.put(cache_key, result)

        self.on_after_calculate(validated_data, result)
        return result

    def calculate_batch(
        self,
        data_items: Iterable[InputT],
        *,
        use_cache: bool = True,
    ) -> tuple[ResultT, ...]:
        """Calculate results for an iterable of independent input values.

        Args:
            data_items: Inputs to calculate in iteration order.
            use_cache: Whether individual calculations may use the cache.

        Returns:
            Results in the same order as ``data_items``.
        """
        return tuple(
            self.calculate(data, use_cache=use_cache) for data in data_items
        )

    def update(self, data: InputT, *, use_cache: bool = True) -> ResultT:
        """Calculate a streaming update and retain its input for inspection.

        Args:
            data: The newest stream input.
            use_cache: Whether the calculation may use the cache.

        Returns:
            The result for the supplied input.
        """
        result = self.calculate(data, use_cache=use_cache)
        self._stream_inputs.append(data)
        self.on_update(data, result)
        return result

    def update_batch(
        self,
        data_items: Iterable[InputT],
        *,
        use_cache: bool = True,
    ) -> tuple[ResultT, ...]:
        """Apply streaming updates for every value in an iterable.

        Args:
            data_items: Inputs to process in stream order.
            use_cache: Whether individual updates may use the cache.

        Returns:
            Results in the same order as ``data_items``.
        """
        return tuple(self.update(data, use_cache=use_cache) for data in data_items)

    def clear_cache(self) -> None:
        """Remove every cached calculation result."""
        self._cache.clear()

    def iter_stream_inputs(self) -> Iterator[InputT]:
        """Iterate over a stable snapshot of retained streaming inputs."""
        return iter(self.stream_inputs)

    def validate_input(self, data: InputT) -> InputT:
        """Validate and normalize one input value.

        Subclasses override this hook when their input contract requires domain
        validation or normalization.

        Args:
            data: Input supplied to :meth:`calculate`.

        Returns:
            The validated input.
        """
        return data

    @abstractmethod
    def _calculate(self, data: InputT) -> ResultT:
        """Calculate a result from validated input data.

        Args:
            data: Input returned by :meth:`validate_input`.

        Returns:
            The immutable result produced by the concrete indicator.
        """
        raise NotImplementedError

    def on_initialize(self) -> None:
        """Run after configuration validation during initialization."""
        return None

    def on_reset(self) -> None:
        """Run after transient indicator state has been cleared."""
        return None

    def on_close(self) -> None:
        """Run after the indicator has been closed."""
        return None

    def on_before_calculate(self, data: InputT) -> None:
        """Run immediately before a non-cached calculation.

        Args:
            data: Validated input passed to the concrete calculation.
        """
        return None

    def on_after_calculate(self, data: InputT, result: ResultT) -> None:
        """Run after a successful non-cached calculation.

        Args:
            data: Validated input passed to the concrete calculation.
            result: Result returned by the concrete calculation.
        """
        return None

    def on_cache_hit(self, data: InputT, result: ResultT) -> None:
        """Run when a result is returned from the indicator cache.

        Args:
            data: Validated input used to form the cache key.
            result: Result retrieved from the cache.
        """
        return None

    def on_update(self, data: InputT, result: ResultT) -> None:
        """Run after a streaming update has been retained.

        Args:
            data: Newly retained stream input.
            result: Calculation result for the input.
        """
        return None

    def on_error(self, error: Exception) -> None:
        """Run when the concrete calculation raises an exception.

        Args:
            error: Exception raised by :meth:`_calculate`.
        """
        return None

    def _validate(self, data: InputT) -> InputT:
        """Execute the input-validation stage of the calculation pipeline."""
        try:
            return self.validate_input(data)
        except IndicatorValidationError:
            raise
        except (TypeError, ValueError) as exc:
            raise IndicatorValidationError(str(exc)) from exc

    @staticmethod
    def _validate_result(result: ResultT) -> None:
        """Ensure a concrete calculation returns an indicator result."""
        if not isinstance(result, IndicatorResult):
            raise IndicatorCalculationError(
                "Indicator calculations must return an IndicatorResult."
            )

    def _cache_key(self, data: InputT) -> str:
        """Create a deterministic cache key for one input and configuration."""
        material = "|".join(
            (
                self._metadata.name,
                self._metadata.version,
                repr(self._config.to_dict()),
                repr(data),
            )
        )
        return sha256(material.encode("utf-8")).hexdigest()

    def __call__(self, data: InputT, *, use_cache: bool = True) -> ResultT:
        """Calculate the indicator result for ``data``."""
        return self.calculate(data, use_cache=use_cache)

    def __repr__(self) -> str:
        """Return a concise developer representation."""
        return (
            f"{self.__class__.__name__}(name={self._metadata.name!r}, "
            f"initialized={self._initialized}, cache_entries={self._cache.count})"
        )

    def __str__(self) -> str:
        """Return the human-readable indicator display name."""
        return self._metadata.display_name


__all__ = [
    "Indicator",
    "InputT",
    "ResultT",
]
