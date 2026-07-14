"""Public moving-average indicator implementations."""

from .base import BaseMovingAverage
from .ema import EMA, ExponentialMovingAverage
from .hma import HMA, HullMovingAverage
from .lwma import LWMA, LinearWeightedMovingAverage
from .rma import RMA, RecursiveMovingAverage
from .sma import SMA, SimpleMovingAverage
from .vwma import VWMA, VolumeWeightedMovingAverage

__all__ = [
    "BaseMovingAverage",
    "EMA",
    "ExponentialMovingAverage",
    "HMA",
    "HullMovingAverage",
    "LWMA",
    "LinearWeightedMovingAverage",
    "RMA",
    "RecursiveMovingAverage",
    "SMA",
    "SimpleMovingAverage",
    "VWMA",
    "VolumeWeightedMovingAverage",
]
