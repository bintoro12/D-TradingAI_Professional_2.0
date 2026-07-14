# SDS-103: BBMA Validation Rules

## Purpose

Validation converts independent detector outputs into a deterministic `ValidationResult` defined by [SDS-102](SDS-102_BBMA_Result_Contract.md). It consumes signals and context metadata only; it never consumes raw candles, calculates indicators, or calls detectors.

## Ordered validation

1. Verify contract version, context identity, timestamp alignment, and finite evidence references.
2. Verify each signal's internal invariants and configured rule identifiers.
3. Mark unavailable signals without treating them as detections.
4. Apply configured freshness, timeframe, and mandatory-confirmation rules.
5. Resolve direction conflicts using configured priority.
6. Emit accepted signals, rejection reasons, and warnings in stable rule-ID order.

The same inputs and configuration must yield byte-for-byte equivalent logical validation output.

## Decision table

| Condition | Status | Result |
| --- | --- | --- |
| malformed or incompatible contract | `ERROR` | no accepted signals; error code |
| missing required evidence | `REJECTED` | affected signal rejected |
| optional evidence unavailable | `WARNING` | signal may continue only if configuration permits |
| no detected signals | `ACCEPTED` | empty accepted set; neutral candidate |
| one valid direction | `ACCEPTED` | retain that direction |
| buy and sell conflict | `REJECTED` unless configured priority uniquely resolves it | record every conflict code |

## Priority and conflicts

There is no universal BBMA detector priority. Configuration must supply an ordered priority list and conflict policy; absent configuration defaults to rejection. A higher-priority signal may not silently erase lower-priority evidence: the validator preserves it as rejected with `DIRECTION_CONFLICT`. Equal-priority opposing signals are always rejected.

## Invalid states and semantics

Invalid states include `DETECTED` with neutral direction, missing rule IDs, evidence outside the context, incompatible contract versions, non-finite scores, and a reentry signal missing required prior-state reference. Errors make the result unusable. Rejections are expected deterministic rule failures. Warnings describe non-fatal degradation, such as omitted optional confirmation; they never alter a score unless SDS-104 configuration explicitly defines a penalty.

## Test contract

Tests must enumerate each table row, configuration priority order, equality boundary, stable reason order, repeated-run determinism, and the guarantee that raw candles and detector instances are not inputs.

