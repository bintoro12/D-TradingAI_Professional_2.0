"""Average Directional Index momentum indicator."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..moving_average.rma import RecursiveMovingAverage
from ..result import IndicatorResult
from ..volatility.base import BaseVolatilityIndicator, OHLCBar, OHLCSeries
from .base import BaseMomentumIndicator


@dataclass(frozen=True, slots=True)
class ADXResult(IndicatorResult):
    """Contain aligned ADX, directional-index, and directional-movement data."""

    adx: float | tuple[float, ...] = 0.0
    positive_di: float | tuple[float, ...] = 0.0
    negative_di: float | tuple[float, ...] = 0.0
    dx: float | tuple[float, ...] = 0.0


class AverageDirectionalIndex(BaseMomentumIndicator[ADXResult]):
    """Calculate ADX from Wilder-smoothed directional movement and true range.

    Positive and negative directional movements and true range are independently
    smoothed by composed :class:`RecursiveMovingAverage` instances.  Their
    directional indices yield DX, which a fourth RMA smooths into ADX.

    Args:
        period: Wilder smoothing period for directional movement and ADX.
        config: Optional immutable runtime configuration.
        cache: Optional cache for ADX results.
        metadata: Optional metadata override for specialized registrations.
    """

    def __init__(
        self,
        period: int = 14,
        *,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[ADXResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize ADX with cache-free RMA composition components."""
        super().__init__(
            metadata=metadata
            if metadata is not None
            else IndicatorMetadata(
                name="adx",
                display_name="Average Directional Index",
                category=IndicatorCategory.MOMENTUM,
                description="Wilder-smoothed directional trend-strength indicator.",
                tags=("adx", "directional-movement", "momentum", "wilder"),
            ),
            period=period,
            config=config,
            cache=cache,
        )
        component_config = IndicatorConfig(cache_enabled=False)
        self._positive_dm_rma = RecursiveMovingAverage(
            period,
            config=component_config,
        )
        self._negative_dm_rma = RecursiveMovingAverage(
            period,
            config=component_config,
        )
        self._true_range_rma = RecursiveMovingAverage(
            period,
            config=component_config,
        )
        self._adx_rma = RecursiveMovingAverage(period, config=component_config)
        self._bar_stream: deque[OHLCBar] = deque()
        self._previous_bar: OHLCBar | None = None

    @property
    def required_bars(self) -> int:
        """Return bars needed for the second Wilder smoothing stage."""
        return max(
            2 * self.period - 1,
            self.metadata.minimum_bars,
            self.config.warmup_bars,
        )

    @property
    def stream_bars(self) -> tuple[OHLCBar, ...]:
        """Return an immutable snapshot of accepted streaming OHLC bars."""
        return tuple(self._bar_stream)

    @property
    def stream_adx(self) -> ADXResult | None:
        """Return the latest complete streaming ADX result, if available."""
        return self.last_result

    def calculate(
        self,
        highs: Sequence[float] | OHLCSeries,
        lows: Sequence[float] | None = None,
        closes: Sequence[float] | None = None,
        *,
        use_cache: bool = True,
    ) -> ADXResult:
        """Calculate ADX from aligned high, low, and close sequences.

        Args:
            highs: High-price sequence.
            lows: Aligned low-price sequence.
            closes: Aligned close-price sequence.
            use_cache: Whether a matching ADX result may be returned from cache.

        Returns:
            An immutable result with aligned ADX and directional-index series.

        Raises:
            InvalidPriceSeriesError: If sequences are missing, misaligned, or invalid.
        """
        if lows is None or closes is None:
            raise InvalidPriceSeriesError("highs, lows, and closes are required.")
        bars = self._coerce_bars(cast(Sequence[float], highs), lows, closes)
        return super().calculate(cast(Sequence[float], bars), use_cache=use_cache)

    def __call__(
        self,
        highs: Sequence[float] | OHLCSeries,
        lows: Sequence[float] | None = None,
        closes: Sequence[float] | None = None,
        *,
        use_cache: bool = True,
    ) -> ADXResult:
        """Calculate ADX from aligned high, low, and close sequences."""
        return self.calculate(highs, lows, closes, use_cache=use_cache)

    def update_bar(
        self,
        high: float,
        low: float,
        close: float,
        *,
        use_cache: bool = True,
    ) -> ADXResult:
        """Apply an O(1) ADX update for one validated OHLC bar.

        Args:
            high: Current bar high.
            low: Current bar low.
            close: Current bar close.
            use_cache: Whether to store the completed result in the cache.

        Returns:
            A scalar ADX result after the second Wilder warmup completes.

        Raises:
            NotEnoughBarsError: If the stream has not completed ADX warmup.
        """
        self.initialize()
        bar = BaseVolatilityIndicator._validate_bar((high, low, close))
        positive_dm, negative_dm, true_range = self._components(bar, self._previous_bar)
        self._bar_stream.append(bar)
        self._previous_bar = bar
        positive_rma = self._update_component(self._positive_dm_rma, positive_dm)
        negative_rma = self._update_component(self._negative_dm_rma, negative_dm)
        range_rma = self._update_component(self._true_range_rma, true_range)
        if (
            positive_rma is not None
            and negative_rma is not None
            and range_rma is not None
        ):
            positive_di, negative_di = self._directional_indices(
                self._scalar_value(positive_rma),
                self._scalar_value(negative_rma),
                self._scalar_value(range_rma),
            )
            self._update_component(self._adx_rma, self._dx(positive_di, negative_di))

        if len(self._bar_stream) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self.required_bars} "
                f"streaming bars; received {len(self._bar_stream)}."
            )
        positive_dm_rma = self._positive_dm_rma.stream_rma
        negative_dm_rma = self._negative_dm_rma.stream_rma
        true_range_rma = self._true_range_rma.stream_rma
        adx = self._adx_rma.stream_rma
        if (
            positive_dm_rma is None
            or negative_dm_rma is None
            or true_range_rma is None
            or adx is None
        ):
            raise RuntimeError("ADX streaming state was not initialized.")
        positive_di, negative_di = self._directional_indices(
            positive_dm_rma,
            negative_dm_rma,
            true_range_rma,
        )
        dx = self._dx(positive_di, negative_di)
        result = ADXResult(
            values=adx,
            adx=adx,
            positive_di=positive_di,
            negative_di=negative_di,
            dx=dx,
            bars_processed=len(self._bar_stream),
        )
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(
                self._cache_key(cast(Sequence[float], tuple(self._bar_stream))),
                result,
            )
        return result

    def on_reset(self) -> None:
        """Clear retained bars, prior bar, and composed RMA state."""
        super().on_reset()
        self._bar_stream.clear()
        self._previous_bar = None
        self._positive_dm_rma.reset()
        self._negative_dm_rma.reset()
        self._true_range_rma.reset()
        self._adx_rma.reset()

    def on_close(self) -> None:
        """Close composed RMA components with the ADX lifecycle."""
        self._positive_dm_rma.close()
        self._negative_dm_rma.close()
        self._true_range_rma.close()
        self._adx_rma.close()

    def validate_input(self, data: Sequence[float]) -> Sequence[float]:
        """Validate a cast internal sequence of ordered OHLC bars."""
        bars = cast(OHLCSeries, data)
        if len(bars) < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self.required_bars} "
                f"bars; received {len(bars)}."
            )
        for bar in bars:
            BaseVolatilityIndicator._validate_bar(bar)
        return data

    def _calculate(self, data: Sequence[float]) -> ADXResult:
        """Calculate aligned ADX and directional-index series in linear time."""
        bars = cast(OHLCSeries, data)
        positive_moves: list[float] = []
        negative_moves: list[float] = []
        true_ranges: list[float] = []
        previous_bar: OHLCBar | None = None
        for bar in bars:
            positive_dm, negative_dm, true_range = self._components(bar, previous_bar)
            positive_moves.append(positive_dm)
            negative_moves.append(negative_dm)
            true_ranges.append(true_range)
            previous_bar = bar

        positive_rma = self._series_values(
            self._positive_dm_rma.calculate(tuple(positive_moves), use_cache=False)
        )
        negative_rma = self._series_values(
            self._negative_dm_rma.calculate(tuple(negative_moves), use_cache=False)
        )
        range_rma = self._series_values(
            self._true_range_rma.calculate(tuple(true_ranges), use_cache=False)
        )
        directional_indices = tuple(
            self._directional_indices(positive, negative, true_range)
            for positive, negative, true_range in zip(
                positive_rma,
                negative_rma,
                range_rma,
                strict=True,
            )
        )
        positive_di = tuple(pair[0] for pair in directional_indices)
        negative_di = tuple(pair[1] for pair in directional_indices)
        dx = tuple(
            self._dx(positive, negative)
            for positive, negative in zip(positive_di, negative_di, strict=True)
        )
        adx = self._series_values(self._adx_rma.calculate(dx, use_cache=False))
        alignment = self.period - 1
        return ADXResult(
            values=adx,
            adx=adx,
            positive_di=positive_di[alignment:],
            negative_di=negative_di[alignment:],
            dx=dx[alignment:],
            bars_processed=len(bars),
        )

    @staticmethod
    def _coerce_bars(
        highs: Sequence[float],
        lows: Sequence[float],
        closes: Sequence[float],
    ) -> tuple[OHLCBar, ...]:
        """Normalize aligned high, low, and close sequences into OHLC bars."""
        if len(highs) != len(lows) or len(highs) != len(closes):
            raise InvalidPriceSeriesError(
                "highs, lows, and closes must have equal lengths."
            )
        return tuple(zip(highs, lows, closes, strict=True))

    @staticmethod
    def _components(
        bar: OHLCBar,
        previous_bar: OHLCBar | None,
    ) -> tuple[float, float, float]:
        """Return positive DM, negative DM, and true range for one bar."""
        high, low, close = bar
        if previous_bar is None:
            return 0.0, 0.0, high - low
        previous_high, previous_low, previous_close = previous_bar
        upward_move = high - previous_high
        downward_move = previous_low - low
        positive_dm = (
            upward_move
            if upward_move > downward_move and upward_move > 0.0
            else 0.0
        )
        negative_dm = (
            downward_move
            if downward_move > upward_move and downward_move > 0.0
            else 0.0
        )
        true_range = max(
            high - low,
            abs(high - previous_close),
            abs(low - previous_close),
        )
        return positive_dm, negative_dm, true_range

    @staticmethod
    def _directional_indices(
        positive_dm: float,
        negative_dm: float,
        true_range: float,
    ) -> tuple[float, float]:
        """Return positive and negative DI with deterministic zero-range behavior."""
        if true_range == 0.0:
            return 0.0, 0.0
        return 100.0 * positive_dm / true_range, 100.0 * negative_dm / true_range

    @staticmethod
    def _dx(positive_di: float, negative_di: float) -> float:
        """Return DX when both directional indices may vanish."""
        total = positive_di + negative_di
        return (
            0.0
            if total == 0.0
            else 100.0 * abs(positive_di - negative_di) / total
        )

    @staticmethod
    def _update_component(
        indicator: RecursiveMovingAverage,
        value: float,
    ) -> IndicatorResult | None:
        """Update one RMA and suppress its expected warmup exception."""
        try:
            return indicator.update_price(value, use_cache=False)
        except NotEnoughBarsError:
            return None

    @staticmethod
    def _scalar_value(result: IndicatorResult) -> float:
        """Extract the scalar output from a streaming RMA result."""
        if not isinstance(result.values, float):
            raise RuntimeError("RMA streaming update did not return a scalar.")
        return result.values

    @staticmethod
    def _series_values(result: IndicatorResult) -> tuple[float, ...]:
        """Extract the tuple output from a batch RMA result."""
        if not isinstance(result.values, tuple):
            raise RuntimeError("RMA batch calculation did not return a series.")
        return result.values


ADX = AverageDirectionalIndex


__all__ = ["ADX", "ADXResult", "AverageDirectionalIndex"]
