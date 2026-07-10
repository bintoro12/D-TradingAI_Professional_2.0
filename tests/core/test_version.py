from src.core.version import (
    VERSION,
    get_full_version,
    get_version,
)


def test_short_version():
    assert get_version() == "2.0.0"


def test_full_version():
    assert "2.0.0" in get_full_version()


def test_version_object():
    assert VERSION.major == 2
    assert VERSION.minor == 0
    assert VERSION.patch == 0