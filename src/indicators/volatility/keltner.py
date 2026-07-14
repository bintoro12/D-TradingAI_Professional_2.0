"""Keltner Channel volatility indicator implementation."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from ..cache import IndicatorCache
from ..config import IndicatorConfig
from ..exceptions import InvalidPriceSeriesError, NotEnoughBarsError
from ..metadata import IndicatorCategory, IndicatorMetadata
from ..moving_average.ema import ExponentialMovingAverage
from ..result import IndicatorResult
from .atr import AverageTrueRange
from .base import BaseVolatilityIndicator, OHLCSeries


@dataclass(frozen=True, slots=True)
class KeltnerChannelResult(IndicatorResult):
    """Contain Keltner middle, upper, lower, and absolute-width values."""

    middle_band: float | tuple[float, ...] = 0.0
    upper_band: float | tuple[float, ...] = 0.0
    lower_band: float | tuple[float, ...] = 0.0
    channel_width: float | tuple[float, ...] = 0.0


class KeltnerChannel(BaseVolatilityIndicator[KeltnerChannelResult]):
    """Calculate an EMA channel offset by a composed ATR multiple.

    Args:
        ema_period: Close-price EMA period for the middle band.
        atr_period: ATR period for the channel offset.
        multiplier: Positive ATR multiplier for each channel side.
        config: Optional immutable runtime configuration.
        cache: Optional result cache.
        metadata: Optional metadata override for specialised registrations.
    """

    def __init__(
        self,
        ema_period: int = 20,
        atr_period: int = 10,
        *,
        multiplier: float = 2.0,
        config: IndicatorConfig | None = None,
        cache: IndicatorCache[KeltnerChannelResult] | None = None,
        metadata: IndicatorMetadata | None = None,
    ) -> None:
        """Initialize cache-free EMA and ATR components for composition."""
        self._validate_period(ema_period)
        self._validate_period(atr_period)
        if not math.isfinite(multiplier) or multiplier <= 0.0:
            raise ValueError("multiplier must be finite and positive.")
        super().__init__(
            metadata=(
                metadata
                if metadata is not None
                else IndicatorMetadata(
                    name="kc",
                    display_name="Keltner Channel",
                    category=IndicatorCategory.VOLATILITY,
                    description="EMA channel offset by an Average True Range multiple.",
                    tags=("atr", "channel", "ema", "keltner", "volatility"),
                    is_overlay=True,
                )
            ),
            period=max(ema_period, atr_period),
            config=config,
            cache=cache,
        )
        self._ema_period = ema_period
        self._atr_period = atr_period
        self._multiplier = multiplier
        component_config = IndicatorConfig(cache_enabled=False)
        self._ema = ExponentialMovingAverage(ema_period, config=component_config)
        self._atr = AverageTrueRange(atr_period, config=component_config)

    @property
    def ema_period(self) -> int:
        """Return the middle-band EMA period."""
        return self._ema_period

    @property
    def atr_period(self) -> int:
        """Return the channel-offset ATR period."""
        return self._atr_period

    @property
    def multiplier(self) -> float:
        """Return the positive ATR multiplier."""
        return self._multiplier

    @property
    def stream_channel(self) -> KeltnerChannelResult | None:
        """Return the latest streaming channel result, if available."""
        result = self.last_result
        return result if isinstance(result, KeltnerChannelResult) else None

    def calculate(
        self,
        highs: Sequence[float] | OHLCSeries,
        lows: Sequence[float] | None = None,
        closes: Sequence[float] | None = None,
        *,
        use_cache: bool = True,
    ) -> KeltnerChannelResult:
        """Calculate channel series from aligned high, low, and close sequences."""
        if lows is None or closes is None:
            raise InvalidPriceSeriesError("highs, lows, and closes are required.")
        bars = self._coerce_bars(cast(Sequence[float], highs), lows, closes)
        return super().calculate(bars, use_cache=use_cache)

    def __call__(
        self,
        highs: Sequence[float] | OHLCSeries,
        lows: Sequence[float] | None = None,
        closes: Sequence[float] | None = None,
        *,
        use_cache: bool = True,
    ) -> KeltnerChannelResult:
        """Calculate the channel from aligned high, low, and close sequences."""
        return self.calculate(highs, lows, closes, use_cache=use_cache)

    def update_bar(
        self, high: float, low: float, close: float, *, use_cache: bool = True
    ) -> KeltnerChannelResult:
        """Update composed EMA and ATR stages from one OHLC observation."""
        self.initialize()
        bar = self._validate_bar((high, low, close))
        self._bar_stream.append(bar)
        try:
            self._ema.update_price(close, use_cache=False)
        except NotEnoughBarsError:
            pass
        try:
            self._atr.update_bar(*bar, use_cache=False)
        except NotEnoughBarsError:
            pass
        size = len(self._bar_stream)
        if size < self.required_bars:
            raise NotEnoughBarsError(
                f"{self.metadata.name} requires at least {self.required_bars} "
                f"streaming bars; received {size}."
            )
        middle, atr = self._ema.stream_ema, self._atr.stream_atr
        if middle is None or atr is None:
            raise RuntimeError("Keltner Channel streaming state was not initialized.")
        result = self._channel_result(middle, atr, size)
        self._last_result = result
        if use_cache and self.config.cache_enabled:
            self.cache.put(self._cache_key(tuple(self._bar_stream)), result)
        self.on_stream_update(bar, result)
        return result

    def on_reset(self) -> None:
        """Reset retained bars and both composed indicator components."""
        super().on_reset()
        self._ema.reset()
        self._atr.reset()

    def _calculate(self, data: OHLCSeries) -> KeltnerChannelResult:
        """Calculate complete Keltner Channel series in linear time."""
        closes = tuple(bar[2] for bar in data)
        ema = self._series(self._ema.calculate(closes, use_cache=False))
        atr = self._series(self._atr.calculate(data, use_cache=False))
        alignment = max(self.ema_period, self.atr_period)
        middle = ema[alignment - self.ema_period :]
        ranges = atr[alignment - self.atr_period :]
        upper = tuple(
            value + self.multiplier * tr
            for value, tr in zip(middle, ranges, strict=True)
        )
        lower = tuple(
            value - self.multiplier * tr
            for value, tr in zip(middle, ranges, strict=True)
        )
        width = tuple(2.0 * self.multiplier * tr for tr in ranges)
        return KeltnerChannelResult(
            values=middle,
            middle_band=middle,
            upper_band=upper,
            lower_band=lower,
            channel_width=width,
            bars_processed=len(data),
        )

    def _channel_result(
        self, middle: float, atr: float, size: int
    ) -> KeltnerChannelResult:
        """Build a scalar channel result from composed EMA and ATR values."""
        offset = self.multiplier * atr
        return KeltnerChannelResult(
            values=middle,
            middle_band=middle,
            upper_band=middle + offset,
            lower_band=middle - offset,
            channel_width=2.0 * offset,
            bars_processed=size,
        )

    @staticmethod
    def _coerce_bars(
        highs: Sequence[float], lows: Sequence[float], closes: Sequence[float]
    ) -> tuple[tuple[float, float, float], ...]:
        """Normalize aligned input sequences into immutable OHLC bars."""
        if len(highs) != len(lows) or len(highs) != len(closes):
            raise InvalidPriceSeriesError(
                "highs, lows, and closes must have equal lengths."
            )
        return tuple(zip(highs, lows, closes, strict=True))

    @staticmethod
    def _series(result: IndicatorResult) -> tuple[float, ...]:
        """Extract the tuple output from a batch EMA or ATR result."""
        if not isinstance(result.values, tuple):
            raise RuntimeError("Component batch calculation did not return a series.")
        return result.values


KC = KeltnerChannel

__all__ = ["KC", "KeltnerChannel", "KeltnerChannelResult"]
