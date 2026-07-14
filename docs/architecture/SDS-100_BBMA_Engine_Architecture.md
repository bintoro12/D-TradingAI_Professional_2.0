# SDS-100: BBMA Engine Architecture

## Purpose and scope

This specification defines the BBMA analysis package boundary for TradingAI Professional 2.0. BBMA turns already-calculated indicator results into deterministic, versioned analysis results. It covers context assembly, independent setup detection, validation, scoring, and orchestration. Detailed contracts are defined in [SDS-102](SDS-102_BBMA_Result_Contract.md); detector, validation, and scoring behavior are defined in SDS-101, SDS-103, and SDS-104 respectively.

## Non-goals

The BBMA package does not calculate EMA, Bollinger Bands, ATR, RSI, ADX, or any other indicator. It does not place orders, manage positions, select instruments, train models, or make discretionary trading claims. Strategy thresholds and pattern definitions not approved by a domain owner are configuration inputs, not implied facts.

## Package structure

```text
src/bbma/
  engine.py                 # orchestration only
  contracts.py              # stable immutable result contracts
  context.py                # indicator-result context assembly
  detectors/
    extreme.py
    momentum.py
    mhv.py
    reentry.py
  validation.py
  scoring.py
  configuration.py
```

One detector owns one setup family. The proposed structure is normative for future implementation, not a request to create code in this document package.

## Component responsibilities and dependency rules

| Component | May consume | Must not consume or call |
| --- | --- | --- |
| Context assembler | stable indicator results, market metadata | raw indicator implementations |
| Detector | `BBMAContext`, detector configuration | another detector, raw candles, execution services |
| Validator | detector outputs, context metadata | raw candles, detector internals |
| Scorer | `ValidationResult`, configuration | raw candles, detectors, ML models |
| Engine | context, detectors, validator, scorer | indicator algorithms, execution services |
| AI / execution adapter | `BBMAResult` only | detector or indicator internals |

The system boundary is mandatory:

```mermaid
flowchart LR
  I["Indicator Layer\nEMA / BB / ATR / RSI / ADX results"] --> A["Analysis Layer\nBBMA Context + independent Detectors"]
  A --> D["Decision Layer\nValidator + Scorer + BBMAResult"]
  D --> E["Execution Layer\nAI / risk / order adapters"]
```

Detectors never call other detectors. Validators consume detector outputs, not raw candles. Scoring consumes validation output. The engine orchestrates these calls without adding strategy logic.

## Data flow

1. The indicator layer publishes immutable, timestamp-aligned results.
2. The context assembler verifies completeness and creates `BBMAContext`.
3. The engine invokes each eligible detector independently.
4. The validator normalizes, rejects, or warns on detector signals.
5. The scorer creates an explainable `ScoreBreakdown` from validated results.
6. The engine emits one immutable `BBMAResult` for AI and execution consumers.

```mermaid
sequenceDiagram
  participant IL as Indicator Layer
  participant E as BBMA Engine
  participant X as Extreme Detector
  participant M as Momentum/MHV/Reentry Detectors
  participant V as Validator
  participant S as Scorer
  participant C as Consumer
  IL->>E: stable indicator results
  E->>E: build BBMAContext
  par independent detection
    E->>X: detect(context)
    E->>M: detect(context)
  end
  E->>V: validate(detector outputs, context metadata)
  V->>S: ValidationResult
  S->>E: ScoreBreakdown
  E->>C: BBMAResult
```

## Public engine API

The conceptual public API is `analyze(context: BBMAContext) -> BBMAResult`. It is synchronous, deterministic, side-effect free, and accepts no raw candles. A future batch API may accept an ordered iterable of complete contexts and return results in the same order. Execution is outside this API.

## Error handling

Missing, stale, incompatible, or internally inconsistent indicator results produce a structured failed result or a typed input error before detection; they never trigger fallback indicator calculation. Invalid detector output is represented as a validation rejection. Configuration errors fail initialization. Unexpected programming faults are logged with correlation metadata and propagated according to the host error policy; partial scores must not be presented as valid decisions.

## Extension points

New detectors, context fields, validation rules, score contributors, and serializers are extension points only when they preserve the contracts and dependency rules in SDS-102. New setup types require domain approval, configuration schema, deterministic tests, and a compatibility review.

