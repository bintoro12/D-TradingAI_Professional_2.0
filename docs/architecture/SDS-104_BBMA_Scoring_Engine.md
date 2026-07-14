# SDS-104: BBMA Scoring Engine

## Scope

The scoring engine consumes only an accepted `ValidationResult` and configuration, then produces the explainable `ScoreBreakdown` in [SDS-102](SDS-102_BBMA_Result_Contract.md). It contains no machine-learning logic, no indicator calculation, no raw-candle access, and no detector calls.

## Score model

The default score range is -100 through +100. Positive values classify `BUY`, negative values classify `SELL`, and values inside the configured neutral band classify `NEUTRAL`. Defaults are not trading rules: all weights, thresholds, caps, and confidence bands require strategy-owner approval and versioned configuration.

| Contribution family | Configurable purpose | Constraint |
| --- | --- | --- |
| Setup signal | accepted Extreme, Momentum, MHV, Reentry evidence | one configured weight per accepted signal |
| Trend | supplied validated trend interpretation | no raw indicator recalculation |
| Volatility | supplied validated volatility suitability | bounded contribution |
| Momentum | supplied validated confirmation | bounded contribution |
| Confluence | agreement among accepted directional signals | never overrides a conflict rejection |
| Penalty | warnings, staleness, weak or missing optional confirmation | non-positive and reason-coded |

`total = clamp(sum(contributions) + sum(penalties), -100, 100)`. Each term records source ID, configured weight, signed amount, and explanation code. The direction threshold and `LOW`/`MEDIUM`/`HIGH`/`VERY_HIGH` confidence bands are configuration values. Confidence is derived solely from absolute final score and validation status; an error or rejection yields neutral/lowest confidence by policy.

## Interpretation and optimization

Configuration declares buy and sell thresholds symmetrically unless an approved asymmetric policy states otherwise. A score is an analysis classification, not execution authorization. Future optimization may tune configuration offline against versioned datasets, with approval, reproducibility, holdout evaluation, audit trail, and explicit rollout version. It must not introduce runtime ML behavior into this layer.

## Test contract

Test score bounds, every contribution, penalty, neutral band, directional symmetry where configured, rejected validation behavior, stable explanation ordering, and repeatability with identical inputs.

