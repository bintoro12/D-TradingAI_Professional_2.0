"""Focused tests for the empty detector-confluence intelligence foundation."""

from __future__ import annotations

import ast
from dataclasses import FrozenInstanceError
from importlib.util import find_spec, resolve_name
from itertools import combinations
from pathlib import Path

import pytest

import src.analysis.bbma.intelligence as intelligence
import src.analysis.bbma.intelligence.engine as intelligence_engine
from src.analysis.bbma.contracts import Direction, SignalState
from src.analysis.bbma.detector_registry import BBMADetectorId
from src.analysis.bbma.detectors.extreme import ExtremeSignal
from src.analysis.bbma.detectors.momentum import MomentumSignal
from src.analysis.bbma.execution_policy import (
    BBMAExecutionFailure,
    BBMAExecutionOutcome,
    BBMAPolicyExecutionResult,
)
from src.analysis.bbma.intelligence import (
    ConfluenceError,
    DetectorAgreement,
    DetectorConflict,
    DetectorConfluence,
    DetectorConfluenceEngine,
    DetectorPair,
    InvalidDetectorContractError,
    InvalidExecutionResultError,
)
from src.analysis.bbma.intelligence.graph import _ConfluenceGraph
from src.analysis.bbma.orchestrator import BBMADetectorExecution

_PROHIBITED_MODULES = (
    "src.analysis.bbma.detector_registry",
    "src.analysis.bbma.orchestrator",
    "src.analysis.bbma.detectors",
    "src.analysis.bbma.context",
    "src.analysis.bbma.context_views",
    "src.indicators",
    "src.analysis.bbma.validation",
    "src.integrations.mt5",
    "src.analysis.smart_money",
)
_PROHIBITED_EXECUTION_POLICY_TYPES = (
    "BBMAExecutionPolicy",
    "BBMAFailureMode",
)


def _resolve_imports(
    module_name: str, source: str
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Resolve imported modules and names from structural syntax nodes."""
    package = module_name.rpartition(".")[0]
    imports: list[tuple[str, tuple[str, ...]]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imports.extend((alias.name, ()) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            relative_name = "." * node.level + (node.module or "")
            imported_module = (
                resolve_name(relative_name, package)
                if node.level
                else relative_name
            )
            imports.append((imported_module, tuple(alias.name for alias in node.names)))
    return tuple(imports)


def _dependency_violations(
    imports: tuple[tuple[str, tuple[str, ...]], ...],
) -> tuple[str, ...]:
    """Return exact or submodule boundary violations deterministically."""
    violations: list[str] = []
    for module_name, imported_names in imports:
        if any(
            module_name == prohibited or module_name.startswith(f"{prohibited}.")
            for prohibited in _PROHIBITED_MODULES
        ):
            violations.append(module_name)
        if module_name == "src.analysis.bbma.execution_policy":
            violations.extend(
                f"{module_name}:{name}"
                for name in imported_names
                if name in _PROHIBITED_EXECUTION_POLICY_TYPES
            )
    return tuple(sorted(violations))


def _execution(
    identifier: BBMADetectorId = BBMADetectorId.EXTREME,
) -> BBMADetectorExecution:
    if identifier is BBMADetectorId.MOMENTUM:
        signal = MomentumSignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("momentum-v1",),
            ("momentum.values",),
            ("NO_MOMENTUM",),
        )
    else:
        signal = ExtremeSignal(
            SignalState.NOT_DETECTED,
            Direction.NEUTRAL,
            ("extreme-v1",),
            ("context.reference_value",),
            ("NO_EXTREME",),
        )
    return BBMADetectorExecution(identifier, signal)


def _result(*identifiers: BBMADetectorId) -> BBMAPolicyExecutionResult:
    return BBMAPolicyExecutionResult(
        tuple(
            BBMAExecutionOutcome.succeeded(_execution(identifier))
            for identifier in identifiers
        )
    )


def test_empty_public_contracts_are_frozen_slotted_hashable_and_deterministic() -> None:
    agreement = DetectorAgreement()
    conflict = DetectorConflict()
    confluence = DetectorConfluence()
    assert agreement == DetectorAgreement()
    assert conflict == DetectorConflict()
    assert confluence == DetectorConfluence()
    assert hash(agreement) == hash(DetectorAgreement())
    assert hash(conflict) == hash(DetectorConflict())
    assert hash(confluence) == hash(DetectorConfluence())
    assert repr(confluence) == repr(DetectorConfluence())
    for contract in (agreement, conflict, confluence):
        assert not hasattr(contract, "__dict__")
    with pytest.raises(FrozenInstanceError):
        agreement.detector_ids = ()


def test_detector_pair_is_frozen_slotted_hashable_and_canonical() -> None:
    pair = DetectorPair(BBMADetectorId.REENTRY, BBMADetectorId.EXTREME)
    reversed_pair = DetectorPair(BBMADetectorId.EXTREME, BBMADetectorId.REENTRY)
    assert pair == reversed_pair
    assert (pair.first, pair.second) == (
        BBMADetectorId.EXTREME,
        BBMADetectorId.REENTRY,
    )
    assert hash(pair) == hash(reversed_pair)
    assert len({pair, reversed_pair}) == 1
    assert {pair: "relationship"}[reversed_pair] == "relationship"
    assert not hasattr(pair, "__dict__")
    with pytest.raises(FrozenInstanceError):
        pair.first = BBMADetectorId.MHV


def test_detector_pair_accepts_every_distinct_supported_identity_pair() -> None:
    supported_pairs = tuple(combinations(BBMADetectorId, 2))
    pairs = tuple(DetectorPair(first, second) for first, second in supported_pairs)
    assert len(pairs) == len(supported_pairs)
    assert all(pair.first.value < pair.second.value for pair in pairs)
    assert len(set(pairs)) == len(pairs)


@pytest.mark.parametrize("identifier", list(BBMADetectorId))
def test_detector_pair_rejects_every_self_pair(identifier: BBMADetectorId) -> None:
    with pytest.raises(ValueError, match="must identify different detectors"):
        DetectorPair(identifier, identifier)


@pytest.mark.parametrize(
    ("first", "second", "message"),
    [
        ("EXTREME", BBMADetectorId.MHV, "first must be"),
        (BBMADetectorId.MHV, "REENTRY", "second must be"),
    ],
)
def test_detector_pair_rejects_foreign_identity_values(
    first: object, second: object, message: str
) -> None:
    with pytest.raises(TypeError, match=message):
        DetectorPair(first, second)


def test_detector_pair_does_not_change_existing_confluence_contracts() -> None:
    agreement = DetectorAgreement((BBMADetectorId.EXTREME,))
    conflict = DetectorConflict((BBMADetectorId.MHV,))
    confluence = DetectorConfluence((agreement,), (conflict,))
    assert confluence.agreements == (agreement,)
    assert confluence.conflicts == (conflict,)


def test_contracts_detach_and_canonically_order_mutable_inputs() -> None:
    identifiers = [BBMADetectorId.REENTRY, BBMADetectorId.EXTREME]
    agreement = DetectorAgreement(identifiers)
    conflict = DetectorConflict(reversed(identifiers))
    agreements = [agreement]
    conflicts = [conflict]
    confluence = DetectorConfluence(agreements, conflicts)
    identifiers.append(BBMADetectorId.MHV)
    agreements.clear()
    conflicts.clear()
    expected = (BBMADetectorId.EXTREME, BBMADetectorId.REENTRY)
    assert agreement.detector_ids == expected
    assert conflict.detector_ids == expected
    assert confluence.agreements == (agreement,)
    assert confluence.conflicts == (conflict,)


@pytest.mark.parametrize("contract", [DetectorAgreement, DetectorConflict])
def test_relationship_contracts_reject_malformed_identity_collections(
    contract: type[DetectorAgreement] | type[DetectorConflict],
) -> None:
    with pytest.raises(TypeError, match="detector_ids must be an iterable"):
        contract("EXTREME")
    with pytest.raises(TypeError, match="must contain BBMADetectorId"):
        contract((object(),))
    with pytest.raises(ValueError, match="must not contain duplicates"):
        contract((BBMADetectorId.MHV, BBMADetectorId.MHV))


def test_confluence_rejects_malformed_or_duplicate_relationships() -> None:
    agreement = DetectorAgreement()
    conflict = DetectorConflict()
    with pytest.raises(TypeError, match="agreements must be an iterable"):
        DetectorConfluence(agreements="agreement")
    with pytest.raises(TypeError, match="must contain DetectorAgreement"):
        DetectorConfluence(agreements=(object(),))
    with pytest.raises(ValueError, match="agreements must not contain duplicates"):
        DetectorConfluence(agreements=(agreement, agreement))
    with pytest.raises(TypeError, match="conflicts must be an iterable"):
        DetectorConfluence(conflicts="conflict")
    with pytest.raises(TypeError, match="must contain DetectorConflict"):
        DetectorConfluence(conflicts=(object(),))
    with pytest.raises(ValueError, match="conflicts must not contain duplicates"):
        DetectorConfluence(conflicts=(conflict, conflict))


def test_empty_graph_is_frozen_slotted_hashable_and_not_publicly_exported() -> None:
    graph = _ConfluenceGraph()
    assert graph == _ConfluenceGraph()
    assert hash(graph) == hash(_ConfluenceGraph())
    assert not hasattr(graph, "__dict__")
    assert "_ConfluenceGraph" not in intelligence.__all__
    assert not hasattr(intelligence, "_ConfluenceGraph")
    assert not hasattr(intelligence_engine, "_ConfluenceGraph")


def test_relationship_cardinality_is_explicitly_unconstrained() -> None:
    for contract in (DetectorAgreement, DetectorConflict):
        documentation = contract.__doc__ or ""
        assert "zero, one, or multiple identities" in documentation
        assert "does not define or approve" in documentation
        assert "cardinality rules belong to future relationship" in documentation


def test_engine_is_frozen_slotted_stateless_and_returns_empty_confluence() -> None:
    engine = DetectorConfluenceEngine()
    execution_result = _result(BBMADetectorId.EXTREME)
    before = repr(execution_result)
    first = engine.analyze(execution_result)
    second = engine.analyze(execution_result)
    assert first == second == DetectorConfluence()
    assert first.agreements == ()
    assert first.conflicts == ()
    assert repr(execution_result) == before
    assert not hasattr(engine, "__dict__")


def test_detector_order_does_not_change_empty_confluence() -> None:
    engine = DetectorConfluenceEngine()
    first = _result(BBMADetectorId.MOMENTUM, BBMADetectorId.EXTREME)
    second = _result(BBMADetectorId.EXTREME, BBMADetectorId.MOMENTUM)
    assert engine.analyze(first) == engine.analyze(second) == DetectorConfluence()


def test_failure_outcome_is_valid_but_intentionally_excluded() -> None:
    failure = BBMAExecutionFailure(
        BBMADetectorId.REENTRY,
        "DETECTOR_EXECUTION_FAILURE",
        "detector failed",
    )
    result = BBMAPolicyExecutionResult((BBMAExecutionOutcome.failed(failure),))
    assert DetectorConfluenceEngine().analyze(result) == DetectorConfluence()


def test_invalid_execution_result_and_duplicate_identity_are_rejected() -> None:
    engine = DetectorConfluenceEngine()
    with pytest.raises(InvalidExecutionResultError, match="Invalid BBMA execution"):
        engine.analyze(object())

    outcome = BBMAExecutionOutcome.succeeded(_execution())
    duplicate = BBMAPolicyExecutionResult((outcome, outcome))
    with pytest.raises(InvalidExecutionResultError, match="duplicate detector"):
        engine.analyze(duplicate)


def test_invalid_successful_detector_contract_is_a_domain_error() -> None:
    engine = DetectorConfluenceEngine()
    execution = _execution()
    object.__setattr__(execution, "result", object())
    outcome = BBMAExecutionOutcome.succeeded(_execution())
    object.__setattr__(outcome, "execution", execution)
    with pytest.raises(InvalidDetectorContractError):
        engine.analyze(BBMAPolicyExecutionResult((outcome,)))


def test_public_api_contains_required_symbols_without_exporting_graph() -> None:
    required = {
        "ConfluenceError",
        "DetectorAgreement",
        "DetectorConflict",
        "DetectorConfluence",
        "DetectorConfluenceEngine",
        "DetectorPair",
        "DetectorPairGenerator",
        "InvalidDetectorContractError",
        "InvalidExecutionResultError",
    }
    assert required <= set(intelligence.__all__)
    assert "_ConfluenceGraph" not in intelligence.__all__
    assert issubclass(InvalidExecutionResultError, ConfluenceError)
    assert issubclass(InvalidDetectorContractError, ConfluenceError)


def test_intelligence_engine_imports_contracts_not_execution_implementations() -> None:
    spec = find_spec("src.analysis.bbma.intelligence.engine")
    assert spec is not None
    assert spec.origin is not None
    source = Path(spec.origin).read_text(encoding="utf-8")
    imports = _resolve_imports(spec.name, source)
    assert _dependency_violations(imports) == ()


@pytest.mark.parametrize(
    "module_name",
    [
        module_name
        for prohibited in _PROHIBITED_MODULES
        for module_name in (prohibited, f"{prohibited}.implementation")
    ],
)
def test_dependency_boundary_rejects_exact_and_submodule_imports(
    module_name: str,
) -> None:
    imports = _resolve_imports("example.module", f"import {module_name}\n")
    assert _dependency_violations(imports) == (module_name,)


def test_dependency_boundary_allows_approved_stable_execution_contracts() -> None:
    source = """\
from src.analysis.bbma.execution_policy import (
    BBMAExecutionOutcome,
    BBMAPolicyExecutionResult,
)
"""
    imports = _resolve_imports("example.module", source)
    assert _dependency_violations(imports) == ()


@pytest.mark.parametrize(
    "type_name", ["BBMAExecutionPolicy", "BBMAFailureMode"]
)
def test_dependency_boundary_rejects_execution_policy_implementation_types(
    type_name: str,
) -> None:
    source = f"from src.analysis.bbma.execution_policy import {type_name}\n"
    imports = _resolve_imports("example.module", source)
    assert _dependency_violations(imports) == (
        f"src.analysis.bbma.execution_policy:{type_name}",
    )
