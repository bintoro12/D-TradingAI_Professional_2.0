"""Volume-weighted moving-average indicator implementation."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Sequence
from numbers import Real
from typing import cast

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..result import IndicatorResult
from .base import BaseMovingAverage

PriceVolume = tuple[float, float]
PriceVolumeSeries = Sequence[PriceVolume]


class VolumeWeightedMovingAverage(BaseMovingAverage[IndicatorResult]):
    """Calculate a moving average weighted by traded volume.

    Batch calculations run in linear time using rolling price-volume and volume
    sums. Streaming updates maintain the same two sums and a period-sized
    queue, yielding constant-time updates after validation.

    Args:
        period: Number of price-volume observations in each moving window.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
        metadata: Optional metadata override for specialised registrations.
    """

    def __init__(
        self,
        period: int = 14,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[IndicatorResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize a VWMA with rolling price-volume streaming state."""
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="vwma",
                    display_name="Volume Weighted Moving Average",
                    category=IndicatorCategory.VOLUME,
                    description="Moving average weighted by traded volume.",
                    tags=("moving-average", "volume", "vwma"),
                    is_overlay=True,
                )
            ),
            period=period,
            config=config,
            cache=cache,
        )
        self._volume_stream: deque[float] = deque()
        self._rolling_observations: deque[PriceVolume] = deque()
        self._rolling_price_volume_sum = 0.0
        self._rolling_volume_sum = 0.0

    @property
    def stream_vwma(self) -> float | None:
        """Return the current streaming VWMA once the window is complete."""
        if len(self._rolling_observations) < self.period:
            return None
        return self._divide_sums(
            self._rolling_price_volume_sum,
            self._rolling_volume_sum,
        )

    @property
    def stream_volumes(self) -> tuple[float, ...]:
        """Return a stable snapshot of volumes received through streaming input."""
        return tuple(self._volume_stream)

    def calculate(
        self,
        prices: Sequence[float],
        volumes: Sequence[float] | None = None,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Calculate VWMA values from parallel or paired price-volume data.

        Args:
            prices: Price sequence aligned with ``volumes``.
            volumes: Volumes aligned with ``prices``.
            use_cache: Whether a matching cached result may be returned.

        Returns:
            One VWMA value per complete moving window.

        Raises:
            InvalidPriceSeriesError: If inputs are malformed or unaligned.
            NotEnoughBarsError: If fewer than ``required_bars`` are supplied.
        """
        if volumes is None:
            raise InvalidPriceSeriesError("volumes are required for VWMA.")
        observations = self._coerce_observations(prices, volumes)
        return super().calculate(
            cast(Sequence[float], observations),
            use_cache=use_cache,
        )

    def __call__(
        self,
        prices: Sequence[float],
        volumes: Sequence[float] | None = None,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Calculate the VWMA for parallel price and volume inputs."""
        return self.calculate(prices, volumes, use_cache=use_cache)

    def update_price(
        self,
        value: float,
        volume: float | None = None,
        *,
        use_cache: bool = True,
    ) -> IndicatorResult:
        """Apply a constant-time VWMA update for one price-volume observation.

        Args:
            value: Latest numeric price.
            volume: Non-negative traded volume for ``value``.
            use_cache: Whether to store the streaming result in the cache.

        Returns:
            The latest VWMA value after warmup completes.

        Raises:
            InvalidPriceSeriesError: If the price or volume is invalid.
            NotEnoughBarsError: If the stream has not reached warmup length.
        """
        self.initialize()
        price = self._validate_price(value)
        if volume is None:
            raise InvalidPriceSeriesError("volume is required for VWMA.")
        validated_volume = self._validate_volume(volume)
        observation = (price, validated_volume)
        self._price_stream.append(price)
        self._volume_stream.append(validated_volume)

        if len(self._rolling_observations) == self.period:
            old_price, old_volume = self._rolling_observations.popleft()
            self._rolling_price_volume_sum = math.fsum(
                (self._rolling_price_volume_sum, -(old_price * old_volume))
            )
            self._rolling_volume_sum = math.fsum(
                (self._rolling_volume_sum, -old_volume)
            )

        self._rolling_observations.append(observation)
        self._rolling_price_volume_sum = math.fsum(
            (self._rolling_price_volume_sum, price * validated_volume)
        )
        self._rolling_volume_sum = math.fsum(
            (self._rolling_volume_sum, validated_volume)
        )

        stream_size = len(self._price_stream)
        if stream_size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} streaming bars; received {stream_size}."
            )

        vwma = self.stream_vwma
        if vwma is None:
            raise RuntimeError("VWMA streaming state was not initialized.")

        result = IndicatorResult(values=vwma, bars_processed=stream_size)
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(
                self._cache_key(cast(Sequence[float], self._stream_observations())),
                result,
            )

        self.on_stream_update(price, result)
        return result

    def validate_input(self, data: Sequence[float]) -> Sequence[float]:
        """Validate canonical paired data passed through the base lifecycle."""
        observations = cast(PriceVolumeSeries, data)
        if len(observations) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least "
                f"{self.required_bars} bars; received {len(observations)}."
            )

        for price, volume in observations:
            self._validate_price(price)
            self._validate_volume(volume)
        self._validate_nonzero_window_volumes(observations)
        return data

    def on_reset(self) -> None:
        """Clear base and VWMA-specific streaming state during reset."""
        super().on_reset()
        self._volume_stream.clear()
        self._rolling_observations.clear()
        self._rolling_price_volume_sum = 0.0
        self._rolling_volume_sum = 0.0

    def _calculate(self, data: Sequence[float]) -> IndicatorResult:
        """Calculate all complete VWMA windows in linear time.

        Args:
            data: Validated canonical paired price-volume observations.

        Returns:
            An immutable result containing one VWMA for each complete window.
        """
        observations = cast(PriceVolumeSeries, data)
        price_volume_sum = math.fsum(
            price * volume for price, volume in observations[: self.period]
        )
        volume_sum = math.fsum(volume for _, volume in observations[: self.period])
        values = [self._divide_sums(price_volume_sum, volume_sum)]

        for index in range(self.period, len(observations)):
            old_price, old_volume = observations[index - self.period]
            price, volume = observations[index]
            price_volume_sum = math.fsum(
                (price_volume_sum, -(old_price * old_volume), price * volume)
            )
            volume_sum = math.fsum((volume_sum, -old_volume, volume))
            values.append(self._divide_sums(price_volume_sum, volume_sum))

        return IndicatorResult(values=tuple(values), bars_processed=len(observations))

    @classmethod
    def _coerce_observations(
        cls,
        prices: Sequence[float],
        volumes: Sequence[float],
    ) -> tuple[PriceVolume, ...]:
        """Normalize parallel or paired data into immutable observations.

        Args:
            prices: Price values.
            volumes: Volume values aligned with ``prices``.

        Returns:
            Validated immutable price-volume observations.

        Raises:
            InvalidPriceSeriesError: If data is malformed or lengths differ.
        """
        if len(prices) != len(volumes):
            raise InvalidPriceSeriesError("prices and volumes must have equal lengths.")
        return tuple(zip(prices, volumes, strict=True))

    @staticmethod
    def _validate_volume(value: object) -> float:
        """Validate and normalize one non-negative finite volume.

        Args:
            value: Candidate volume value.

        Returns:
            The normalized floating-point volume.

        Raises:
            InvalidPriceSeriesError: If the volume is non-numeric, non-finite,
                or negative.
        """
        if isinstance(value, bool) or not isinstance(value, Real):
            raise InvalidPriceSeriesError("volumes must be numeric values.")
        volume = float(value)
        if not math.isfinite(volume) or volume < 0.0:
            raise InvalidPriceSeriesError(
                "volumes must be finite non-negative values."
            )
        return volume

    def _validate_nonzero_window_volumes(
        self,
        observations: PriceVolumeSeries,
    ) -> None:
        """Ensure every completed batch window has a positive volume total.

        Args:
            observations: Validated price-volume observations.

        Raises:
            InvalidPriceSeriesError: If a completed window has zero volume.
        """
        volume_sum = math.fsum(
            volume for _, volume in observations[: self.period]
        )
        self._divide_sums(0.0, volume_sum)

        for index in range(self.period, len(observations)):
            old_volume = observations[index - self.period][1]
            volume = observations[index][1]
            volume_sum = math.fsum((volume_sum, -old_volume, volume))
            self._divide_sums(0.0, volume_sum)

    @staticmethod
    def _divide_sums(price_volume_sum: float, volume_sum: float) -> float:
        """Return VWMA while rejecting a zero total volume window."""
        if volume_sum <= 0.0:
            raise InvalidPriceSeriesError("VWMA requires positive total volume.")
        return price_volume_sum / volume_sum

    def _stream_observations(self) -> tuple[PriceVolume, ...]:
        """Return all received stream observations for deterministic cache keys."""
        return tuple(zip(self._price_stream, self._volume_stream, strict=True))


VWMA = VolumeWeightedMovingAverage


__all__ = ["VWMA", "PriceVolume", "PriceVolumeSeries", "VolumeWeightedMovingAverage"]
