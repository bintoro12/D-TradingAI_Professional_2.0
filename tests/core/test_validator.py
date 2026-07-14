"""
TradingAI Professional 2.0

Unit Test
validator.py

Sprint 1.8
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.core.validator import (
    ValidationError,
    validate_bool,
    validate_dict,
    validate_float,
    validate_instance,
    validate_int,
    validate_length,
    validate_list,
    validate_max,
    validate_min,
    validate_non_negative,
    validate_not_blank,
    validate_not_empty,
    validate_not_none,
    validate_number,
    validate_path,
    validate_positive,
    validate_range,
    validate_sequence_not_empty,
    validate_set,
    validate_str,
    validate_tuple,
    validate_type,
)

# ==============================================================================
# validate_not_none
# ==============================================================================


def test_validate_not_none_ok():
    assert validate_not_none(10) == 10
    assert validate_not_none("abc") == "abc"


def test_validate_not_none_fail():
    with pytest.raises(ValidationError):
        validate_not_none(None)


# ==============================================================================
# validate_type
# ==============================================================================


def test_validate_type_ok():
    assert validate_type(10, int) == 10
    assert validate_type("abc", str) == "abc"


def test_validate_type_fail():
    with pytest.raises(ValidationError):
        validate_type("10", int)


# ==============================================================================
# validate_instance
# ==============================================================================


def test_validate_instance_ok():
    value = [1, 2, 3]

    assert validate_instance(value, list) is value


def test_validate_instance_fail():
    with pytest.raises(ValidationError):
        validate_instance({}, list)


# ==============================================================================
# validate_bool
# ==============================================================================


def test_validate_bool_ok():
    assert validate_bool(True) is True
    assert validate_bool(False) is False


def test_validate_bool_fail():
    with pytest.raises(ValidationError):
        validate_bool(1)


# ==============================================================================
# validate_int
# ==============================================================================


def test_validate_int_ok():
    assert validate_int(100) == 100


def test_validate_int_fail_bool():
    with pytest.raises(ValidationError):
        validate_int(True)


def test_validate_int_fail_str():
    with pytest.raises(ValidationError):
        validate_int("100")


# ==============================================================================
# validate_float
# ==============================================================================


def test_validate_float_ok():
    assert validate_float(1.25) == 1.25


def test_validate_float_fail():
    with pytest.raises(ValidationError):
        validate_float(10)


# ==============================================================================
# validate_number
# ==============================================================================


@pytest.mark.parametrize(
    "value",
    [
        1,
        10,
        1.5,
        -5,
        -2.5,
    ],
)
def test_validate_number_ok(value):
    assert validate_number(value) == value


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        "10",
        None,
        [],
    ],
)
def test_validate_number_fail(value):
    with pytest.raises(ValidationError):
        validate_number(value)


# ==============================================================================
# validate_str
# ==============================================================================


def test_validate_str_ok():
    assert validate_str("TradingAI") == "TradingAI"


def test_validate_str_fail():
    with pytest.raises(ValidationError):
        validate_str(100)


# ==============================================================================
# validate_path
# ==============================================================================


def test_validate_path_from_string():
    path = validate_path("data")

    assert isinstance(path, Path)


def test_validate_path_from_path_config_filename():
    original = Path("logs")

    result = validate_path(original)

    assert result == original


def test_validate_path_fail():
    with pytest.raises(ValidationError):
        validate_path(None)


# ==============================================================================
# ValidationError
# ==============================================================================


def test_validation_error_is_value_error():
    assert issubclass(
        ValidationError,
        ValueError,
    )# ==============================================================================
# NUMERIC VALIDATION
# ==============================================================================


def test_validate_positive_success():
    assert validate_positive(10) == 10
    assert validate_positive(0.5) == 0.5


@pytest.mark.parametrize("value", [0, -1, -5.2])
def test_validate_positive_fail(value):
    with pytest.raises(ValidationError):
        validate_positive(value)


def test_validate_non_negative_success():
    assert validate_non_negative(0) == 0
    assert validate_non_negative(12) == 12


@pytest.mark.parametrize("value", [-1, -100])
def test_validate_non_negative_fail(value):
    with pytest.raises(ValidationError):
        validate_non_negative(value)


def test_validate_min_success():
    assert validate_min(10, 5) == 10
    assert validate_min(5, 5) == 5


def test_validate_min_fail():
    with pytest.raises(ValidationError):
        validate_min(4, 5)


def test_validate_max_success():
    assert validate_max(5, 10) == 5
    assert validate_max(10, 10) == 10


def test_validate_max_fail():
    with pytest.raises(ValidationError):
        validate_max(11, 10)


def test_validate_range_success():
    assert validate_range(5, 1, 10) == 5


@pytest.mark.parametrize("value", [0, 11])
def test_validate_range_fail(value):
    with pytest.raises(ValidationError):
        validate_range(value, 1, 10)
# ==============================================================================
# EDGE CASE & BRANCH COVERAGE
# ==============================================================================


def test_validate_not_blank_custom_name():
    with pytest.raises(
        ValidationError,
        match="username cannot be blank",
    ):
        validate_not_blank(
            "   ",
            name="username",
        )


def test_validate_length_no_limits():
    assert (
        validate_length("TradingAI")
        == "TradingAI"
    )


def test_validate_length_minimum_boundary():
    assert (
        validate_length(
            "abcd",
            minimum=4,
        )
        == "abcd"
    )


def test_validate_length_maximum_boundary():
    assert (
        validate_length(
            "abcd",
            maximum=4,
        )
        == "abcd"
    )


def test_validate_length_exact_limits():
    assert (
        validate_length(
            "abcd",
            minimum=4,
            maximum=4,
        )
        == "abcd"
    )


def test_validate_length_custom_name():
    with pytest.raises(
        ValidationError,
        match="password length must be >= 8",
    ):
        validate_length(
            "123",
            minimum=8,
            name="password",
        )


def test_validate_sequence_not_empty_tuple():
    value = (1, 2)

    assert (
        validate_sequence_not_empty(value)
        == value
    )


def test_validate_sequence_not_empty_set():
    value = {"EURUSD"}

    assert (
        validate_sequence_not_empty(value)
        == value
    )


def test_validate_path_from_path():
    path = Path("config.json")

    assert validate_path(path) == path


def test_validate_type_multiple_types():
    assert (
        validate_type(
            10,
            (int, float),
        )
        == 10
    )


def test_validate_instance_multiple_types():
    assert (
        validate_instance(
            10.5,
            (int, float),
        )
        == 10.5
    )


@pytest.mark.parametrize(
    "value",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_validate_not_blank_all_whitespace(value):
    with pytest.raises(ValidationError):
        validate_not_blank(value)


@pytest.mark.parametrize(
    "value",
    [
        [],
        (),
        set(),
    ],
)
def test_validate_sequence_empty_custom_name(value):
    with pytest.raises(
        ValidationError,
        match="items cannot be empty",
    ):
        validate_sequence_not_empty(
            value,
            name="items",
        )
        # ==============================================================================
# FINAL BRANCH COVERAGE
# ==============================================================================


def test_validate_not_empty_success_again():
    assert validate_not_empty("TradingAI") == "TradingAI"


def test_validate_not_empty_custom_name():
    with pytest.raises(
        ValidationError,
        match="symbol cannot be empty",
    ):
        validate_not_empty(
            "",
            name="symbol",
        )


def test_validate_not_blank_success_again():
    assert validate_not_blank("EURUSD") == "EURUSD"


def test_validate_length_without_limits_again():
    assert validate_length("ABCDE") == "ABCDE"


def test_validate_list_success_again():
    value = [1, 2, 3]
    assert validate_list(value) is value


def test_validate_tuple_success_again():
    value = (1, 2, 3)
    assert validate_tuple(value) is value


def test_validate_set_success_again():
    value = {1, 2, 3}
    assert validate_set(value) is value


def test_validate_dict_success_again():
    value = {"EURUSD": 1}
    assert validate_dict(value) is value

def test_validate_length_custom_maximum_error():
    with pytest.raises(
        ValidationError,
        match="password length must be <= 5",
    ):
        validate_length(
            "123456",
            maximum=5,
            name="password",
        )
