"""
TradingAI Professional 2.0
Core Framework

File    : src/core/version.py
Purpose : Centralized framework version information
Python  : 3.13+
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any, Final, TypeAlias


VersionTuple: TypeAlias = tuple[int, int, int]
PythonVersion: TypeAlias = tuple[int, int] | tuple[int, int, int]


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

    build_date: str = "unknown"
    git_commit: str = "unknown"

    @property
    def version(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"

    @property
    def semantic_version(self) -> str:
        """Return the MAJOR.MINOR.PATCH version string."""
        return self.version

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
    def full_version(self) -> str:
        """Return the complete release version string."""
        return self.full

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

    def get_release_stage(self) -> str:
        """Return the release stage name."""
        return self.stage.value

    def is_release(self) -> bool:
        """Return whether this is a stable release."""
        return self.stage is ReleaseStage.STABLE

    def is_prerelease(self) -> bool:
        """Return whether this is an alpha, beta, or release candidate."""
        return not self.is_release()

    def to_tuple(self) -> VersionTuple:
        """Return the semantic version as a comparable tuple."""
        return (self.major, self.minor, self.patch)

    def compare(self, other: VersionInfo | VersionTuple | str) -> int:
        """Compare this release with another version.

        Returns ``-1``, ``0``, or ``1`` when this version is respectively less
        than, equal to, or greater than *other*.
        """
        other_version, other_stage, other_build = self._comparison_parts(other)
        self_parts = (*self.to_tuple(), self._stage_rank(), self.build)
        other_parts = (*other_version, other_stage, other_build)
        return (self_parts > other_parts) - (self_parts < other_parts)

    def supports_python(self, version: PythonVersion) -> bool:
        """Return whether *version* meets the minimum supported Python version."""
        return version[:2] >= self.python_minimum

    def is_python_supported(self) -> bool:
        return self.supports_python((
            sys.version_info.major,
            sys.version_info.minor,
        ))

    def __repr__(self) -> str:
        """Return a concise representation useful in logs and debugging."""
        return (
            f"VersionInfo(framework={self.framework!r}, "
            f"version={self.full_version!r}, build_date={self.build_date!r}, "
            f"git_commit={self.git_commit!r})"
        )

    def _stage_rank(self) -> int:
        return {
            ReleaseStage.ALPHA: 0,
            ReleaseStage.BETA: 1,
            ReleaseStage.RC: 2,
            ReleaseStage.STABLE: 3,
        }[self.stage]

    @staticmethod
    def _comparison_parts(
        other: VersionInfo | VersionTuple | str,
    ) -> tuple[VersionTuple, int, int]:
        if isinstance(other, VersionInfo):
            return other.to_tuple(), other._stage_rank(), other.build

        if isinstance(other, tuple) and len(other) == 3:
            if all(isinstance(part, int) for part in other):
                return other, 3, 0

        if isinstance(other, str):
            try:
                major, minor, patch = (int(part) for part in other.split("."))
            except ValueError as error:
                message = "Version strings must use MAJOR.MINOR.PATCH format."
                raise ValueError(message) from error
            return (major, minor, patch), 3, 0

        message = "Expected VersionInfo, a three-integer tuple, or MAJOR.MINOR.PATCH."
        raise TypeError(message)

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

    build_date="2026-07-11",
    git_commit="87533cf",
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


def get_build() -> int:
    """Return the build number."""
    return VERSION_INFO.build


def get_git_commit() -> str:
    """Return the Git commit identifier embedded in this build."""
    return VERSION_INFO.git_commit


def get_release_stage() -> str:
    """Return the release stage name."""
    return VERSION_INFO.get_release_stage()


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
    "VersionTuple",
    "PythonVersion",
    "ReleaseStage",
    "get_version",
    "get_full_version",
    "get_build",
    "get_git_commit",
    "get_release_stage",
    "get_banner",
    "get_version_info",
    "check_python_version",
)
