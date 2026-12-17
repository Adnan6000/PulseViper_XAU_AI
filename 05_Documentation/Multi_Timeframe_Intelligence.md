# Multi-Timeframe Intelligence — E2-A / E2-B / E2-C

**Snapshot:** 2026-12-17. E2-C remains the latest source-code milestone (`84a12d9`); the branch later advanced through documentation-only commits. E2-D is still the next source review. E2-A/B/C are committed; E2-D is the next review.

## Scope

E2 supports M1, M5, M15, H1 and H4. It is separate from the portable 331-feature/C04/R03 contract. Its 140 base and 220 fused features are provisional deterministic research representations, not validated predictors or trade signals.

## E2-A: causal alignment

Source: `02_AI/MarketIntelligence/multi_timeframe_alignment.py`; test: `04_Testing/ai/shadow/test_multi_timeframe_alignment.py`.

The aligner filters histories by context, completion, availability and decision time. Input availability at or after decision time is excluded; bars closing at or after decision time are rejected as uncompleted. Default policy: minimum 60 contiguous bars, maximum retained history 256 bars, latest-bar age no more than two timeframe periods. These are engineering defaults, not empirically optimized thresholds. Session continuity, broker timestamp authority, bar authenticity, availability provenance and full retained/discarded history provenance remain review topics.

## E2-B: 140 base features

Source: `02_AI/MarketIntelligence/multi_timeframe_features.py`; schema `PV_QB_MTF_FEATURES_V1`; version `1.0.0`; test: `test_multi_timeframe_features.py`.

| Family | Exact feature names |
|---|---|
| Returns/momentum | `return_1`, `return_5`, `return_10`, `return_20`, `momentum_acceleration` |
| EMA | `ema20_distance`, `ema50_distance`, `ema20_slope`, `ema50_slope`, `ema20_50_gap` |
| Volatility | `atr_relative`, `return_std20`, `range_atr`, `atr_percentile` |
| Range | `range_position20`, `distance_high20`, `distance_low20`, `range_width20` |
| Candle | `signed_body_ratio`, `upper_wick_ratio`, `lower_wick_ratio`, `close_location` |
| Regime | `trend_efficiency`, `directional_move_atr`, `trend_strength`, `regime_trend_direction`, `regime_volatility_level`, `regime_ready` |

Five timeframes × 28 features = 140. Default policy: 100 minimum feature bars; ATR period 14; volatility lookback 60; minimum volatility samples 30; low/high percentile boundaries 33/67; trend lookback 20; minimum trend efficiency 0.35; minimum trend move 1.0 ATR; strength move cap 3.0 ATR. These are provisional engineering defaults, not empirically selected thresholds.

Source formulas include (R_{t,k}=(C_t-C_{t-k})/C_{t-k}), (A_t=R_{t,5}-R_{t-5,5}), EMA distance/gap normalized by current close, ATR/current-close, rolling 20-bar return standard deviation, and normalized rolling-range/candle-location values.

Missing timeframes remain unavailable. Invalid denominators and non-finite values fail explicitly. A complete feature vector requires all timeframes ready and all required values present; missing values are not silently replaced with zero.

## E2-C: 80 fusion features

Source: `02_AI/MarketIntelligence/multi_timeframe_fusion.py`; schema `PV_QB_MTF_FUSION_V1`; version `1.0.0`; test: `test_multi_timeframe_fusion.py`.

\[
140+60+12+8=220
\]

- **60 pairwise:** 10 unordered timeframe pairs × 6 fields (direction agreement, direction conflict, EMA-gap difference, efficiency difference, ATR-percentile difference, range-position difference).
- **12 global:** direction balance; bullish/bearish/range fractions; directional unanimity/conflict; pairwise agreement/conflict fractions; mean efficiency; mean trend strength; mean ATR percentile; population standard deviation of ATR percentiles.
- **8 hierarchy:** lower/higher direction balance, their gap and conflict, plus gaps in trend strength, efficiency, ATR percentile and range position.

Pairwise direction agreement is (d_i d_j) for direction encodings in {-1,0,+1}. Conflict is a binary strictly-opposite indicator. Global fields require all five timeframes; no reduced denominator is substituted. If a hierarchy group is incomplete, cross-group comparison fields remain unavailable.

## E2-D review checklist

Review EMA dependence on retained history and offline/runtime parity; inherited ATR-percentile semantics; constant/redundant features; missing/stale propagation through all fusion fields; 100-bar warmup and session/H4 continuity; 60/256/two-period alignment defaults; broker/feed provenance; fingerprint coverage; deterministic ordering; and computational cost. These are questions, not confirmed defects.

## Authorization

E2-A/B/C do not train a model, authorize signals, size positions or route orders. E2-E feature-contract freezing must wait for E2-D review and the governing research policy.

## Related mathematical references

The broader indicator and statistical-method catalogue is [Theory and Research Reference](Theory_and_Research_Reference.md); the E1/E2 equations and assumptions remain in [Research Methodology and Equations](Research_Methodology_and_Equations.md). Broker cost and risk concepts are covered separately in [Trading Foundations, Broker Mechanics and Risk](Trading_Foundations_Broker_Mechanics_and_Risk.md).
