# SDS-105: BBMA Development Guide

## Coding and package standards

Use Python 3.13+, fully typed public and internal interfaces, immutable result objects, Google-style docstrings, strict MyPy, and Ruff-clean formatting. Use lowercase `snake_case` files and one detector per file. Keep contracts in a dedicated module; do not expose mutable implementation state through public APIs.

## Dependency and duplication rules

Follow the layer boundary in [SDS-100](SDS-100_BBMA_Engine_Architecture.md). BBMA consumes indicator results; it never computes or imports indicator algorithms for calculation. Detectors do not call detectors. Validators consume detector outputs, scorers consume validation results, and AI/execution consume only `BBMAResult`. Share generic normalization or evidence helpers only when their semantics are identical; do not copy rule logic across detectors, validators, or scorers.

## Testing and performance

Every detector needs positive, negative, unavailable, boundary, conflict, and fixture-based tests. Test validation decision-table rows, scorer explanations, serialization compatibility, lifecycle behavior where state exists, and deterministic repeated output. Use approved reference datasets for strategy rules. Target O(1) work per complete context and bounded retained state; batch orchestration is O(n) in contexts. Benchmark any configuration that adds scanning or multi-timeframe joins.

## Documentation and review checklist

Document purpose, inputs, outputs, preconditions, configurable rules, failure behavior, complexity, and evidence codes. Before review confirm: no raw candles outside context construction; no indicator calculation; no detector-to-detector call; no ambiguous threshold treated as fact; immutable contract invariants; stable error/reason codes; tests prove determinism; and public API changes have compatibility notes.

## Definition of Done, Git, and release discipline

A change is done only when strict type checks, linting, tests, contract-version review, documentation updates, and domain approval for strategy semantics pass. Keep commits focused, reviewable, and free of generated artifacts. Release notes must state configuration and contract versions, migrations, known limitations, and rollback procedure. Breaking contract changes require a major version and consumer migration plan.

