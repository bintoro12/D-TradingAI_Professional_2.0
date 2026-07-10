"""
TradingAI Professional 2.0
Core Framework

File    : src/core/version.py
Purpose : Centralized framework version information
Python  : 3.12+
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any, Final


class ReleaseStage(StrEnum):
    """Supported release stages."""

    ALPHA = "alpha"
    BETA = "beta"
    RC = "rc"
    STABLE = "stable"


@dataclass(frozen=True, slots=True)
class VersionInfo:
    """
    Immutable TradingAI framework version information.
    """

    framework: str
    description: str

    major: int
    minor: int
    patch: int

    stage: ReleaseStage
    build: int

    codename: str

    author: str
    company: str
    license: str
    copyright: str

    python_minimum: tuple[int, int]

    homepage: str
    repository: str

    @property
    def version(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"

    @property
    def short(self) -> str:
        return self.version

    @property
    def full(self) -> str:
        if self.stage is ReleaseStage.STABLE:
            return self.version

        return (
            f"{self.version}-"
            f"{self.stage.value}."
            f"{self.build}"
        )

    @property
    def python(self) -> str:
        return ".".join(map(str, self.python_minimum))

    @property
    def banner(self) -> str:
        return (
            f"{self.framework} "
            f"{self.full} "
            f'("{self.codename}")'
        )

    @property
    def current_python(self) -> str:
        return (
            f"{sys.version_info.major}."
            f"{sys.version_info.minor}."
            f"{sys.version_info.micro}"
        )

    def is_python_supported(self) -> bool:
        current = (
            sys.version_info.major,
            sys.version_info.minor,
        )

        return current >= self.python_minimum

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)

        data["stage"] = self.stage.value
        data["version"] = self.version
        data["full"] = self.full
        data["python"] = self.python
        data["banner"] = self.banner
        data["current_python"] = self.current_python

        return data

    def to_json(
        self,
        *,
        indent: int = 4,
    ) -> str:
        return json.dumps(
            self.to_dict(),
            indent=indent,
            ensure_ascii=False,
            sort_keys=False,
        )


VERSION_INFO: Final = VersionInfo(
    framework="TradingAI Professional",
    description=(
        "Enterprise AI Trading Framework"
    ),

    major=2,
    minor=0,
    patch=0,

    stage=ReleaseStage.ALPHA,
    build=1,

    codename="Genesis",

    author="TradingAI Professional Team",
    company="TradingAI Professional",

    license="Private",

    copyright=(
        "Copyright © 2026 "
        "TradingAI Professional"
    ),

    python_minimum=(3, 12),

    homepage="",
    repository="",
)

__version__: Final[str] = VERSION_INFO.version

__release__: Final[str] = VERSION_INFO.full


def get_version() -> str:
    """
    Return semantic version.
    """
    return VERSION_INFO.version


def get_full_version() -> str:
    """
    Return full framework version.
    """
    return VERSION_INFO.full


def get_banner() -> str:
    """
    Return framework banner.
    """
    return VERSION_INFO.banner


def get_version_info() -> VersionInfo:
    """
    Return immutable version object.
    """
    return VERSION_INFO


def check_python_version() -> None:
    """
    Validate minimum supported Python version.

    Raises
    ------
    RuntimeError
        If Python version is unsupported.
    """
    if VERSION_INFO.is_python_supported():
        return

    raise RuntimeError(
        (
            "TradingAI Professional requires "
            f"Python >= {VERSION_INFO.python}. "
            f"Current version: "
            f"{VERSION_INFO.current_python}"
        )
    )


__all__ = (
    "__version__",
    "__release__",
    "VERSION_INFO",
    "VersionInfo",
    "ReleaseStage",
    "get_version",
    "get_full_version",
    "get_banner",
    "get_version_info",
    "check_python_version",
)