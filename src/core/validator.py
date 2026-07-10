"""
TradingAI Professional 2.0
Enterprise Trading Framework

File
    validator.py

Description
-----------
Enterprise validation framework used throughout the project.

Python
------
Python 3.12+
"""

from __future__ import annotations

from abc import ABC
from abc import abstractmethod

from collections.abc import Collection
from collections.abc import Mapping
from collections.abc import Sequence

from pathlib import Path

from typing import (
    Any,
    TypeVar,
)

from .exceptions import ValidationError

# ==============================================================================
# GENERICS
# ==============================================================================

T = TypeVar("T")

# ==============================================================================
# VALIDATION RESULT
# ==============================================================================


class ValidationResult:
    """
    Immutable validation result.
    """

    __slots__ = (
        "_success",
        "_errors",
    )

    def __init__(
        self,
        success: bool,
        errors: list[str] | None = None,
    ) -> None:

        self._success = success

        self._errors = tuple(errors or ())

    @property
    def success(self) -> bool:
        return self._success

    @property
    def failed(self) -> bool:
        return not self._success

    @property
    def errors(self) -> tuple[str, ...]:
        return self._errors

    def raise_if_failed(self) -> None:

        if self.failed:
            raise ValidationError(
                "\n".join(self._errors)
            )


# ==============================================================================
# VALIDATOR
# ==============================================================================


class Validator(ABC):
    """
    Base validator.
    """

    @abstractmethod
    def validate(
        self,
        value: Any,
    ) -> ValidationResult:
        """
        Validate value.
        """
        raise NotImplementedError


# ==============================================================================
# STATIC VALIDATOR
# ==============================================================================


class Validate:
    """
    Static validation helper.
    """

    @staticmethod
    def not_none(
        value: Any,
        name: str,
    ) -> None:

        if value is None:
            raise ValidationError(
                f"{name} cannot be None."
            )

    @staticmethod
    def instance_of(
        value: Any,
        expected: type | tuple[type, ...],
        name: str,
    ) -> None:

        if not isinstance(
            value,
            expected,
        ):
            raise ValidationError(
                f"{name} must be {expected}."
            )

    @staticmethod
    def subclass_of(
        value: type,
        expected: type,
        name: str,
    ) -> None:

        if not issubclass(
            value,
            expected,
        ):
            raise ValidationError(
                f"{name} must inherit "
                f"{expected.__name__}."
            )
        # ==============================================================================
# STRING VALIDATION
# ==============================================================================


class StringValidator(Validator):
    """
    Enterprise string validator.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, str):
            errors.append("Value must be a string.")

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# NUMBER VALIDATION
# ==============================================================================


class NumberValidator(Validator):
    """
    Enterprise numeric validator.
    """

    def __init__(
        self,
        *,
        minimum: float | None = None,
        maximum: float | None = None,
    ) -> None:

        self._minimum = minimum
        self._maximum = maximum

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, (int, float)):
            errors.append("Value must be numeric.")

        else:

            if (
                self._minimum is not None
                and value < self._minimum
            ):
                errors.append(
                    f"Value must be >= {self._minimum}."
                )

            if (
                self._maximum is not None
                and value > self._maximum
            ):
                errors.append(
                    f"Value must be <= {self._maximum}."
                )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# BOOLEAN VALIDATION
# ==============================================================================


class BooleanValidator(Validator):
    """
    Enterprise boolean validator.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, bool):
            errors.append(
                "Value must be boolean."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# ENUM VALIDATION
# ==============================================================================


class EnumValidator(Validator):
    """
    Enterprise enum validator.
    """

    def __init__(
        self,
        enum_type: type,
    ) -> None:

        self._enum = enum_type

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(
            value,
            self._enum,
        ):
            errors.append(
                f"Expected {self._enum.__name__}."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# PATH VALIDATION
# ==============================================================================


class PathValidator(Validator):
    """
    Enterprise path validator.
    """

    def __init__(
        self,
        *,
        must_exist: bool = False,
    ) -> None:

        self._must_exist = must_exist

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, Path):
            errors.append(
                "Expected pathlib.Path."
            )

        elif (
            self._must_exist
            and not value.exists()
        ):
            errors.append(
                "Path does not exist."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# COLLECTION VALIDATION
# ==============================================================================


class CollectionValidator(Validator):
    """
    Enterprise collection validator.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(
            value,
            Collection,
        ):
            errors.append(
                "Expected Collection."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# MAPPING VALIDATION
# ==============================================================================


class MappingValidator(Validator):
    """
    Enterprise mapping validator.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(
            value,
            Mapping,
        ):
            errors.append(
                "Expected Mapping."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# SEQUENCE VALIDATION
# ==============================================================================


class SequenceValidator(Validator):
    """
    Enterprise sequence validator.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(
            value,
            Sequence,
        ):
            errors.append(
                "Expected Sequence."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )
    # ==============================================================================
# DATETIME VALIDATION
# ==============================================================================

from datetime import datetime
import re


class DateTimeValidator(Validator):
    """
    Enterprise datetime validator.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, datetime):
            errors.append(
                "Expected datetime."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# RANGE VALIDATION
# ==============================================================================


class RangeValidator(Validator):
    """
    Enterprise range validator.
    """

    def __init__(
        self,
        minimum: float | int,
        maximum: float | int,
    ) -> None:

        self._minimum = minimum
        self._maximum = maximum

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, (int, float)):
            errors.append(
                "Expected numeric value."
            )

        else:

            if value < self._minimum:

                errors.append(
                    f"Value must be >= {self._minimum}."
                )

            if value > self._maximum:

                errors.append(
                    f"Value must be <= {self._maximum}."
                )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# REGEX VALIDATION
# ==============================================================================


class RegexValidator(Validator):
    """
    Enterprise regular expression validator.
    """

    def __init__(
        self,
        pattern: str,
    ) -> None:

        self._pattern = re.compile(pattern)

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, str):

            errors.append(
                "Expected string."
            )

        elif self._pattern.fullmatch(value) is None:

            errors.append(
                "String does not match required pattern."
            )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# MODEL VALIDATION
# ==============================================================================


class ModelValidator(Validator):
    """
    Validator for framework models.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        if hasattr(value, "validate"):

            try:

                value.validate()

                return ValidationResult(True)

            except Exception as exc:

                return ValidationResult(
                    False,
                    [str(exc)],
                )

        return ValidationResult(
            False,
            ["Object does not implement validate()."],
        )


# ==============================================================================
# CONFIGURATION VALIDATION
# ==============================================================================


class ConfigurationValidator(Validator):
    """
    Configuration validator.
    """

    REQUIRED_KEYS: tuple[str, ...] = ()

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, Mapping):

            errors.append(
                "Configuration must be Mapping."
            )

        else:

            for key in self.REQUIRED_KEYS:

                if key not in value:

                    errors.append(
                        f"Missing configuration key: {key}"
                    )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# TRADING VALIDATION
# ==============================================================================


class TradingValidator(Validator):
    """
    Trading parameter validator.
    """

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, Mapping):

            errors.append(
                "Trading configuration must be Mapping."
            )

        else:

            if "symbol" not in value:
                errors.append("Missing symbol.")

            if "timeframe" not in value:
                errors.append("Missing timeframe.")

            if "lot" not in value:
                errors.append("Missing lot.")

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# COMPOSITE VALIDATOR
# ==============================================================================


class CompositeValidator(Validator):
    """
    Execute multiple validators.
    """

    def __init__(
        self,
        *validators: Validator,
    ) -> None:

        self._validators = validators

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        for validator in self._validators:

            result = validator.validate(value)

            if result.failed:

                errors.extend(result.errors)

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# VALIDATION PIPELINE
# ==============================================================================


class ValidationPipeline:

    """
    Enterprise validation pipeline.
    """

    def __init__(self) -> None:

        self._validators: list[Validator] = []

    def add(
        self,
        validator: Validator,
    ) -> "ValidationPipeline":

        self._validators.append(validator)

        return self

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        return CompositeValidator(
            *self._validators
        ).validate(value)
    # ==============================================================================
# VALIDATION SEVERITY
# ==============================================================================

from dataclasses import dataclass, field
from enum import Enum, auto


class ValidationSeverity(Enum):
    """
    Validation message severity.
    """

    INFO = auto()
    WARNING = auto()
    ERROR = auto()
    CRITICAL = auto()


# ==============================================================================
# VALIDATION MESSAGE
# ==============================================================================


@dataclass(slots=True, frozen=True)
class ValidationMessage:
    """
    Validation message.
    """

    field: str

    message: str

    severity: ValidationSeverity = ValidationSeverity.ERROR

    code: str | None = None


# ==============================================================================
# VALIDATION CONTEXT
# ==============================================================================


@dataclass(slots=True)
class ValidationContext:
    """
    Validation execution context.
    """

    source: str = ""

    metadata: dict[str, Any] = field(
        default_factory=dict,
    )


# ==============================================================================
# VALIDATION RULE
# ==============================================================================


class ValidationRule(ABC):
    """
    Base validation rule.
    """

    @abstractmethod
    def validate(
        self,
        value: Any,
        context: ValidationContext,
    ) -> list[ValidationMessage]:
        """
        Validate value.
        """
        raise NotImplementedError


# ==============================================================================
# RULE SET
# ==============================================================================


class RuleSet:
    """
    Collection of validation rules.
    """

    def __init__(self) -> None:

        self._rules: list[ValidationRule] = []

    def add(
        self,
        rule: ValidationRule,
    ) -> "RuleSet":

        self._rules.append(rule)

        return self

    def validate(
        self,
        value: Any,
        context: ValidationContext | None = None,
    ) -> list[ValidationMessage]:

        ctx = context or ValidationContext()

        messages: list[ValidationMessage] = []

        for rule in self._rules:

            messages.extend(
                rule.validate(
                    value,
                    ctx,
                )
            )

        return messages


# ==============================================================================
# VALIDATOR REGISTRY
# ==============================================================================


class ValidatorRegistry:
    """
    Central validator registry.
    """

    def __init__(self) -> None:

        self._validators: dict[
            str,
            Validator,
        ] = {}

    def register(
        self,
        name: str,
        validator: Validator,
    ) -> None:

        self._validators[name] = validator

    def unregister(
        self,
        name: str,
    ) -> None:

        self._validators.pop(
            name,
            None,
        )

    def get(
        self,
        name: str,
    ) -> Validator:

        return self._validators[name]

    def contains(
        self,
        name: str,
    ) -> bool:

        return name in self._validators

    def clear(self) -> None:

        self._validators.clear()

    def names(self) -> tuple[str, ...]:

        return tuple(
            sorted(
                self._validators.keys()
            )
        )


# ==============================================================================
# VALIDATION EXCEPTION ADAPTER
# ==============================================================================


class ValidationExceptionAdapter:
    """
    Convert ValidationMessage objects into ValidationError.
    """

    @staticmethod
    def raise_if_needed(
        messages: list[ValidationMessage],
    ) -> None:

        if not messages:
            return

        text = "\n".join(
            f"[{m.severity.name}] "
            f"{m.field}: "
            f"{m.message}"
            for m in messages
        )

        raise ValidationError(text)
    # ==============================================================================
# DOMAIN VALIDATORS
# ==============================================================================


class MT5Validator(Validator):
    """
    MetaTrader 5 configuration validator.
    """

    REQUIRED_FIELDS = (
        "login",
        "password",
        "server",
    )

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        errors: list[str] = []

        if not isinstance(value, Mapping):

            errors.append(
                "MT5 configuration must be Mapping."
            )

        else:

            for field in self.REQUIRED_FIELDS:

                if field not in value:
                    errors.append(
                        f"Missing MT5 field: {field}"
                    )

        return ValidationResult(
            success=not errors,
            errors=errors,
        )


# ==============================================================================
# INDICATOR VALIDATOR
# ==============================================================================


class IndicatorValidator(Validator):

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        if value is None:

            return ValidationResult(
                False,
                ["Indicator cannot be None."]
            )

        return ValidationResult(True)


# ==============================================================================
# SMART MONEY VALIDATOR
# ==============================================================================


class SmartMoneyValidator(Validator):

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        if value is None:

            return ValidationResult(
                False,
                ["Smart Money model is missing."]
            )

        return ValidationResult(True)


# ==============================================================================
# AI VALIDATOR
# ==============================================================================


class AIValidator(Validator):

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        if value is None:

            return ValidationResult(
                False,
                ["AI model is missing."]
            )

        return ValidationResult(True)


# ==============================================================================
# RISK VALIDATOR
# ==============================================================================


class RiskValidator(Validator):

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        if value is None:

            return ValidationResult(
                False,
                ["Risk configuration missing."]
            )

        return ValidationResult(True)


# ==============================================================================
# PORTFOLIO VALIDATOR
# ==============================================================================


class PortfolioValidator(Validator):

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        if value is None:

            return ValidationResult(
                False,
                ["Portfolio data missing."]
            )

        return ValidationResult(True)


# ==============================================================================
# EXECUTION VALIDATOR
# ==============================================================================


class ExecutionValidator(Validator):

    def validate(
        self,
        value: Any,
    ) -> ValidationResult:

        if value is None:

            return ValidationResult(
                False,
                ["Execution configuration missing."]
            )

        return ValidationResult(True)


# ==============================================================================
# VALIDATION HELPERS
# ==============================================================================


def validate_not_none(
    value: Any,
    name: str,
) -> None:
    Validate.not_none(value, name)


def validate_type(
    value: Any,
    expected: type | tuple[type, ...],
    name: str,
) -> None:
    Validate.instance_of(
        value,
        expected,
        name,
    )


def validate_subclass(
    value: type,
    expected: type,
    name: str,
) -> None:
    Validate.subclass_of(
        value,
        expected,
        name,
    )


def validate_result(
    result: ValidationResult,
) -> None:
    result.raise_if_failed()


# ==============================================================================
# EXPORT
# ==============================================================================


__all__ = [

    # Base
    "ValidationResult",
    "Validator",
    "Validate",

    # Primitive Validators
    "StringValidator",
    "NumberValidator",
    "BooleanValidator",
    "EnumValidator",
    "PathValidator",
    "CollectionValidator",
    "MappingValidator",
    "SequenceValidator",
    "DateTimeValidator",
    "RangeValidator",
    "RegexValidator",

    # Advanced Validators
    "ModelValidator",
    "ConfigurationValidator",
    "TradingValidator",
    "CompositeValidator",
    "ValidationPipeline",

    # Enterprise Validation
    "ValidationSeverity",
    "ValidationMessage",
    "ValidationContext",
    "ValidationRule",
    "RuleSet",
    "ValidatorRegistry",
    "ValidationExceptionAdapter",

    # Domain Validators
    "MT5Validator",
    "IndicatorValidator",
    "SmartMoneyValidator",
    "AIValidator",
    "RiskValidator",
    "PortfolioValidator",
    "ExecutionValidator",

    # Helper API
    "validate_not_none",
    "validate_type",
    "validate_subclass",
    "validate_result",
]