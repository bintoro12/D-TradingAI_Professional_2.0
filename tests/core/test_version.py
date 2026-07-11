"""Tests for centralized framework version information."""

from dataclasses import replace

import pytest

import src.core.version as version_module
from src.core.version import (
    VERSION_INFO,
    ReleaseStage,
    VersionInfo,
    check_python_version,
    get_banner,
    get_build,
    get_full_version,
    get_git_commit,
    get_release_stage,
    get_version,
    get_version_info,
)


def test_legacy_module_helpers_and_constants_are_preserved() -> None:
    assert get_version() == "2.0.0"
    assert get_full_version() == "2.0.0-alpha.1"
    assert get_banner() == 'TradingAI Professional 2.0.0-alpha.1 ("Genesis")'
    assert get_version_info() is VERSION_INFO
    assert version_module.__version__ == get_version()
    assert version_module.__release__ == get_full_version()


def test_new_module_helpers_return_build_metadata() -> None:
    assert get_build() == 1
    assert get_git_commit() == "87533cf"
    assert get_release_stage() == "alpha"


def test_version_properties_and_release_status() -> None:
    assert VERSION_INFO.version == "2.0.0"
    assert VERSION_INFO.semantic_version == VERSION_INFO.version
    assert VERSION_INFO.short == VERSION_INFO.version
    assert VERSION_INFO.full == "2.0.0-alpha.1"
    assert VERSION_INFO.full_version == VERSION_INFO.full
    assert VERSION_INFO.python == "3.12"
    assert VERSION_INFO.get_release_stage() == "alpha"
    assert not VERSION_INFO.is_release()
    assert VERSION_INFO.is_prerelease()
    assert VERSION_INFO.to_tuple() == (2, 0, 0)
    assert VERSION_INFO.build_date == "2026-07-11"
    assert "VersionInfo(" in repr(VERSION_INFO)
    assert "2.0.0-alpha.1" in repr(VERSION_INFO)


def test_stable_release_properties() -> None:
    stable = replace(VERSION_INFO, stage=ReleaseStage.STABLE)

    assert stable.full == "2.0.0"
    assert stable.is_release()
    assert not stable.is_prerelease()


@pytest.mark.parametrize(
    ("stage", "expected"),
    [
        (ReleaseStage.ALPHA, 0),
        (ReleaseStage.BETA, 1),
        (ReleaseStage.RC, 2),
        (ReleaseStage.STABLE, 3),
    ],
)
def test_compare_orders_release_stages(stage: ReleaseStage, expected: int) -> None:
    release = replace(VERSION_INFO, stage=stage)
    assert release._stage_rank() == expected


def test_compare_accepts_version_info_tuple_and_string() -> None:
    beta = replace(VERSION_INFO, stage=ReleaseStage.BETA, build=2)

    assert VERSION_INFO.compare(beta) == -1
    assert beta.compare(VERSION_INFO) == 1
    assert VERSION_INFO.compare(VERSION_INFO) == 0
    assert VERSION_INFO.compare((2, 0, 0)) == -1
    assert VERSION_INFO.compare("2.0.0") == -1
    assert VERSION_INFO.compare("1.9.9") == 1


@pytest.mark.parametrize("other", [(2, 0), (2, "0", 0), 2, "2.0", "2.0.0.1"])
def test_compare_rejects_invalid_values(other: object) -> None:
    expected_exception = ValueError if isinstance(other, str) else TypeError
    with pytest.raises(expected_exception):
        VERSION_INFO.compare(other)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("python_version", "expected"),
    [((3, 11), False), ((3, 12), True), ((3, 13, 0), True)],
)
def test_supports_python(python_version: tuple[int, ...], expected: bool) -> None:
    assert VERSION_INFO.supports_python(python_version) is expected  # type: ignore[arg-type]


def test_is_python_supported_uses_running_interpreter() -> None:
    assert VERSION_INFO.is_python_supported()
    assert VERSION_INFO.current_python.count(".") == 2


def test_check_python_version_accepts_supported_runtime() -> None:
    check_python_version()


def test_serialization_includes_legacy_and_new_metadata() -> None:
    data = VERSION_INFO.to_dict()
    encoded = VERSION_INFO.to_json(indent=2)

    assert data["stage"] == "alpha"
    assert data["build_date"] == "2026-07-11"
    assert data["git_commit"] == "87533cf"
    assert '"full": "2.0.0-alpha.1"' in encoded


def test_check_python_version_raises_for_unsupported_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unsupported = replace(VERSION_INFO, python_minimum=(99, 0))
    monkeypatch.setattr(version_module, "VERSION_INFO", unsupported)

    with pytest.raises(RuntimeError, match="Python >= 99.0"):
        check_python_version()


def test_version_info_defaults_preserve_direct_construction_compatibility() -> None:
    info = VersionInfo(
        framework="Example",
        description="Example release",
        major=1,
        minor=0,
        patch=0,
        stage=ReleaseStage.STABLE,
        build=1,
        codename="Example",
        author="Example",
        company="Example",
        license="Private",
        copyright="Copyright",
        python_minimum=(3, 13),
        homepage="",
        repository="",
    )

    assert info.build_date == "unknown"
    assert info.git_commit == "unknown"
