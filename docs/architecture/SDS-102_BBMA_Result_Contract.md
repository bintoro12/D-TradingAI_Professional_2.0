# SDS-102: BBMA Result Contract

## Contract principles

All BBMA contracts are immutable, typed value objects. Collections are tuples or immutable mappings; timestamps are timezone-aware UTC; numeric fields are finite unless explicitly nullable. Consumers depend only on these contracts, never on detector classes or indicator implementations. See architecture boundaries in [SDS-100](SDS-100_BBMA_Engine_Architecture.md).

## Enums

| Enum | Values | Meaning |
| --- | --- | --- |
| `Direction` | `BUY`, `SELL`, `NEUTRAL` | directional interpretation, not an order |
| `SignalState` | `DETECTED`, `NOT_DETECTED`, `UNAVAILABLE` | detector outcome |
| `ConfidenceTier` | `LOW`, `MEDIUM`, `HIGH`, `VERY_HIGH` | configured score band |
| `ValidationStatus` | `ACCEPTED`, `REJECTED`, `WARNING`, `ERROR` | validation outcome |

## Conceptual typed contracts

| Contract | Required fields | Invariants |
| --- | --- | --- |
| `BBMAContext` | schema version, instrument, timeframe, timestamp, indicator-result references, configuration version | all results share instrument/timeframe/timestamp policy and are warmed up |
| `ExtremeSignal` | state, direction, evidence IDs, rule IDs, reasons | `DETECTED` cannot be `NEUTRAL`; non-detected signals have no actionable direction |
| `MomentumSignal` | common signal fields | evidence refers only to context inputs |
| `MHVSignal` | common signal fields | disabled/unapproved definition is `UNAVAILABLE` |
| `ReentrySignal` | common signal fields, prior-state reference when required | no hidden detector dependency |
| `ValidationResult` | status, accepted signals, rejected signals, warnings, rejection reasons | rejected signal is absent from accepted set |
| `ScoreBreakdown` | total score, direction, confidence tier, named contributions, penalties, rationale IDs | score equals sum of contributions less penalties, within configured range |
| `BBMAResult` | contract version, context identity, detector signals, validation, score, direction, timestamp | one result represents one context and is internally consistent |

`BBMAResult.direction` is `NEUTRAL` whenever validation is rejected/error or scoring has no deterministic directional classification. `values` should never be overloaded: each named field retains one semantic meaning.

## Field definitions

Evidence IDs identify indicator result fields or context references, not raw candle values. Rule IDs identify versioned configuration predicates. Reasons and warnings are machine-stable codes with optional human-readable text. `ScoreBreakdown.contributions` includes source, signed value, weight, and explanation code. `BBMAContext` stores only stable indicator result contracts and approved market metadata.

## Serialization, versioning, and compatibility

Serialize to JSON-compatible primitives with ISO-8601 UTC timestamps, explicit enum strings, decimal-safe numeric policy chosen by the host, and no implementation-class names. Every payload carries `contract_version` using semantic versioning. Additive optional fields are minor-compatible; changing meaning, type, invariants, or enum values is major-breaking. Consumers must ignore unknown optional fields, reject unsupported major versions, and retain unknown reason codes for audit. Deprecated fields require one supported minor release and migration notes.

