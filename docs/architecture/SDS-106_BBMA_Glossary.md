# SDS-106: BBMA Glossary

Terms below are normative for SDS-100 through SDS-105. Strategy-specific definitions require domain approval and must be represented as configuration, not inferred by implementation.

| Term | Definition |
| --- | --- |
| **BBMA** | Bollinger Bands and Moving Averages analysis domain; this package consumes their indicator results. |
| **Extreme** | A configured BBMA setup detected by `ExtremeDetector`; not a universal trading rule. |
| **Momentum Candle** | A configured momentum setup represented by `MomentumSignal`; candle criteria require domain approval. |
| **MHV** | A named BBMA setup family represented by `MHVSignal`; its predicates are configurable until approved. |
| **Reentry** | A configured setup that relies on explicit context-provided prior-state references. |
| **CSAK** | A strategy term whose operational meaning must be domain approved before enabling a rule. |
| **CSM** | A strategy term whose operational meaning must be domain approved before enabling a rule. |
| **Trend** | A validated directional market interpretation supplied to BBMA; BBMA does not calculate it. |
| **Direction** | `BUY`, `SELL`, or `NEUTRAL` analysis classification, not an execution instruction. |
| **Setup** | A detector-specific, rule-identified candidate condition. |
| **Confirmation** | Configured evidence required or optionally used to support a setup. |
| **Confluence** | Agreement among independent accepted signals or validated evidence. |
| **Validation** | Deterministic acceptance, rejection, warning, or error processing of detector outputs. |
| **Confidence** | Configured tier derived from an explainable score and validation status. |
| **Score** | Bounded deterministic value from the scoring engine; not a probability or order request. |
| **Multi-timeframe alignment** | A configured policy requiring compatible timestamps/timeframes across supplied indicator results. |

