# SDS-101: BBMA Detector Design

## Common detector contract

Each detector is independent and receives one immutable `BBMAContext` from [SDS-102](SDS-102_BBMA_Result_Contract.md). It returns its own typed signal in `DETECTED`, `NOT_DETECTED`, or `UNAVAILABLE` state with evidence references and reasons. It must not call another detector, calculate indicators, read raw candles, mutate context, or assign trade scores. Thresholds, lookback selection, and named pattern semantics require domain-approved configuration.

All detectors require timestamp-aligned, version-compatible indicator results named by their configuration. Missing required input returns `UNAVAILABLE`; malformed context is an input error handled by the engine. Boundary equality is resolved explicitly by configuration (`inclusive` or `exclusive`) and tested. Target performance is O(1) per completed context, excluding precomputed indicator access; no detector retains unbounded history.

## ExtremeDetector

**Purpose.** Identify a configured extreme setup from supplied Bollinger Band and EMA results.

**Inputs and required indicators.** `BBMAContext`; configured Bollinger Band result, EMA result(s), optional ATR result for normalized distance. **Output.** `ExtremeSignal` with direction, state, evidence, and configured-rule identifiers. **Preconditions.** Required results are present, aligned, finite, and meet their own warmup contracts.

**Detection rule.** Compare the configured price-reference field already included in context with configured outer-band and EMA relationships. A detector may emit `DETECTED` only when every configured predicate is true. The exact predicates, price reference, and tolerances are strategy-specific and must be domain approved. It emits `NOT_DETECTED` when predicates fail, `UNAVAILABLE` when required results are absent, and never infers missing values.

**Test contract.** Verify each predicate, equality boundary, missing input, stale alignment, buy/sell symmetry where configured, immutability, and constant-time operation.

## MomentumDetector

**Purpose.** Identify a configured momentum-candle setup from supplied BBMA indicator outputs.

**Inputs and required indicators.** Bollinger Band and EMA results; optional RSI/ADX only when configuration declares them as confirmation inputs. **Output.** `MomentumSignal`. **Preconditions.** Same common preconditions plus a configured observation window represented by context references.

**Detection rule.** Apply only the approved momentum predicates (for example, configured band position and EMA relationship). Candle-size, close-location, and confirmation thresholds are configurable, not universal BBMA facts. Conflicting directional predicates return `UNAVAILABLE` with a conflict reason rather than selecting a direction.

**Failure and test contract.** Missing required result yields `UNAVAILABLE`; failed predicates yield `NOT_DETECTED`. Tests cover approved reference fixtures, threshold boundaries, conflicts, optional confirmations, and no detector-to-detector calls.

## MHVDetector

**Purpose.** Identify a configured MHV setup using the indicator evidence specified by the strategy owner.

**Inputs and required indicators.** Configured Bollinger Band and EMA results, with optional volatility normalization result. **Output.** `MHVSignal`. **Preconditions.** Configuration defines MHV semantics, required fields, and timeframe applicability.

**Detection rule.** The detector evaluates only declared MHV predicates and records the rule identifiers that passed. MHV has no implicit numerical definition in this SDS; unresolved semantics must remain disabled until domain approval. **Boundary conditions.** Equalities follow configured inclusion semantics. **Failure behavior.** Disabled or unapproved semantics return `UNAVAILABLE`, never a positive setup.

**Test contract.** Test disabled configuration, complete approved fixture, each failed predicate, direction conflict, and deterministic evidence ordering.

## ReentryDetector

**Purpose.** Identify a configured reentry setup after an approved prior directional context.

**Inputs and required indicators.** Configured EMA and Bollinger Band results plus context-provided prior-state references. **Output.** `ReentrySignal`. **Preconditions.** Context explicitly supplies any required prior state; the detector does not query another detector or reconstruct history from raw candles.

**Detection rule.** Emit `DETECTED` only if configured reentry, direction, and confirmation predicates all hold. The definition of reentry and the permitted lookback are configurable and require domain approval. **Failure behavior.** Missing prior-state reference is `UNAVAILABLE`; an expired or failed configured window is `NOT_DETECTED`.

**Test contract.** Cover missing prior state, expiration, all rule boundaries, positive and negative direction, immutable result data, and O(1) evaluation.

