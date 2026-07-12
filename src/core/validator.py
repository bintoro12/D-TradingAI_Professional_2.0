"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    validator.py

Description
-----------
Enterprise validation framework.

Python
------
Python 3.13+
"""

from __future__ import annotations

from collections.abc import Collection
from pathlib import Path
from typing import TypeVar
from typing import cast

T = TypeVar("T")
K = TypeVar("K")
V = TypeVar("V")
C = TypeVar("C", bound=Collection[object])


# ==============================================================================
# EXCEPTIONS
# ==============================================================================


class ValidationError(ValueError):
    """
    Base validation exception.
    """


# ==============================================================================
# INTERNAL HELPERS
# ==============================================================================


def _raise(message: str) -> None:
    """
    Raise ValidationError.
    """

    raise ValidationError(message)


# ==============================================================================
# NONE VALIDATION
# ==============================================================================


def validate_not_none(
    value: T | None,
    name: str = "value",
) -> T:
    """
    Validate value is not None.
    """

    if value is None:
        _raise(f"{name} cannot be None.")

    return cast(T, value)


# ==============================================================================
# TYPE VALIDATION
# ==============================================================================


def validate_type(
    value: object,
    expected_type: type[T] | tuple[type[T], ...],
    name: str = "value",
) -> T:
    """
    Validate exact value type.
    """

    validate_not_none(expected_type, "expected_type")

    if not isinstance(value, expected_type):
        _raise(
            f"{name} must be "
            f"{expected_type!r}, "
            f"got {type(value)!r}."
        )

    return cast(T, value)


def validate_instance(
    value: object,
    expected_type: type[T] | tuple[type[T], ...],
    name: str = "value",
) -> T:
    """
    Alias for validate_type().
    """

    return validate_type(
        value,
        expected_type,
        name,
    )


# ==============================================================================
# PRIMITIVE VALIDATORS
# ==============================================================================


def validate_bool(
    value: object,
    name: str = "value",
) -> bool:
    """
    Validate bool.
    """

    return validate_type(
        value,
        bool,
        name,
    )


def validate_int(
    value: object,
    name: str = "value",
) -> int:
    """
    Validate integer.
    """

    if isinstance(value, bool):
        _raise(
            f"{name} must be int."
        )

    return validate_type(
        value,
        int,
        name,
    )


def validate_float(
    value: object,
    name: str = "value",
) -> float:
    """
    Validate float.
    """

    return validate_type(
        value,
        float,
        name,
    )


def validate_number(
    value: object,
    name: str = "value",
) -> int | float:
    """
    Validate numeric value.
    """

    if isinstance(value, bool):
        _raise(
            f"{name} must be numeric."
        )

    if not isinstance(
        value,
        (int, float),
    ):
        _raise(
            f"{name} must be numeric."
        )

    return cast(int | float, value)


def validate_str(
    value: object,
    name: str = "value",
) -> str:
    """
    Validate string.
    """

    return validate_type(
        value,
        str,
        name,
    )


# ==============================================================================
# PATH VALIDATION
# ==============================================================================


def validate_path(
    value: str | Path | None,
    name: str = "path",
) -> Path:
    """
    Convert path to Path object.
    """

    validated_value = validate_not_none(value, name)
    return Path(cast(str | Path, validated_value))


# ==============================================================================
# NUMERIC VALIDATION
# ==============================================================================


def validate_positive(
    value: int | float,
    name: str = "value",
) -> int | float:
    """
    Validate positive number (> 0).
    """

    validate_number(value, name)

    if value <= 0:
        _raise(f"{name} must be > 0.")

    return value


def validate_non_negative(
    value: int | float,
    name: str = "value",
) -> int | float:
    """
    Validate non-negative number (>= 0).
    """

    validate_number(value, name)

    if value < 0:
        _raise(f"{name} must be >= 0.")

    return value


def validate_min(
    value: int | float,
    minimum: int | float,
    name: str = "value",
) -> int | float:
    """
    Validate minimum value.
    """

    validate_number(value, name)
    validate_number(minimum, "minimum")

    if value < minimum:
        _raise(
            f"{name} must be >= {minimum}."
        )

    return value


def validate_max(
    value: int | float,
    maximum: int | float,
    name: str = "value",
) -> int | float:
    """
    Validate maximum value.
    """

    validate_number(value, name)
    validate_number(maximum, "maximum")

    if value > maximum:
        _raise(
            f"{name} must be <= {maximum}."
        )

    return value


def validate_range(
    value: int | float,
    minimum: int | float,
    maximum: int | float,
    name: str = "value",
) -> int | float:
    """
    Validate numeric range.
    """

    validate_min(
        value,
        minimum,
        name,
    )

    validate_max(
        value,
        maximum,
        name,
    )

    return value


# ==============================================================================
# STRING VALIDATION
# ==============================================================================


def validate_not_empty(
    value: str,
    name: str = "value",
) -> str:
    """
    Validate non-empty string.
    """

    validate_str(value, name)

    if value == "":
        _raise(
            f"{name} cannot be empty."
        )

    return value


def validate_not_blank(
    value: str,
    name: str = "value",
) -> str:
    """
    Validate non-blank string.
    """

    validate_str(value, name)

    if value.strip() == "":
        _raise(
            f"{name} cannot be blank."
        )

    return value


def validate_length(
    value: str,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
    name: str = "value",
) -> str:
    """
    Validate string length.
    """

    validate_str(value, name)

    length = len(value)

    if minimum is not None and length < minimum:
        _raise(
            f"{name} length must be >= {minimum}."
        )

    if maximum is not None and length > maximum:
        _raise(
            f"{name} length must be <= {maximum}."
        )

    return value


# ==============================================================================
# COLLECTION VALIDATION
# ==============================================================================


def validate_list(
    value: list[T],
    name: str = "value",
) -> list[T]:
    """
    Validate list.
    """

    validate_type(value, list, name)
    return value


def validate_tuple(
    value: tuple[T, ...],
    name: str = "value",
) -> tuple[T, ...]:
    """
    Validate tuple.
    """

    validate_type(value, tuple, name)
    return value


def validate_set(
    value: set[T],
    name: str = "value",
) -> set[T]:
    """
    Validate set.
    """

    validate_type(value, set, name)
    return value


def validate_dict(
    value: dict[K, V],
    name: str = "value",
) -> dict[K, V]:
    """
    Validate dictionary.
    """

    validate_type(value, dict, name)
    return value


def validate_sequence_not_empty(
    value: C,
    name: str = "value",
) -> C:
    """
    Validate collection is not empty.
    """

    if len(value) == 0:
        _raise(
            f"{name} cannot be empty."
        )

    return value
