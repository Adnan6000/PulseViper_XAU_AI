# Theory, Indicators & Research Methods — Source Traceability

**Reviewed against:** `feature/quantum-brain-v2` source snapshot, 2026-12-17.  
**Formula rendering:** GitHub-compatible display math (`$...$`) and inline math (`$...# Theory, Indicators & Research Methods — Source Traceability

).  
**Purpose:** Explain the concepts used by the repository, their mathematics, origin/attribution where supportable, why they are useful, and the boundary between implementation and interpretation.

> **Evidence rule:** A familiar name in trading literature does not make a project implementation academically validated. This catalogue distinguishes (1) established mathematical/statistical methods, (2) published research methods, (3) conventional technical indicators, and (4) project-defined heuristics. “Implemented” means the cited source contains the calculation; it does not mean the feature has predictive value or is approved for live trading.


## Table of contents

- [Notation and variable conventions](#notation-and-variable-conventions)
- [1. Exponential moving average (EMA)](#1-exponential-moving-average-ema)
- [2. EMA distance, slope and trend-stack heuristic](#2-ema-distance-slope-and-trend-stack-heuristic)
- [3. Average True Range (ATR) and True Range](#3-average-true-range-atr-and-true-range)
- [4. Kaufman-style Efficiency Ratio (ER)](#4-kaufman-style-efficiency-ratio-er)
- [5. RSI (Relative Strength Index)](#5-rsi-relative-strength-index)
- [6. MACD](#6-macd)
- [7. Rate of Change (ROC) and momentum](#7-rate-of-change-roc-and-momentum)
- [8. Candle geometry and named candle patterns](#8-candle-geometry-and-named-candle-patterns)
- [9. Adaptive causal swing structure](#9-adaptive-causal-swing-structure)
- [10. Equal-high / equal-low liquidity heuristic](#10-equal-high-equal-low-liquidity-heuristic)
- [11. Pearson correlation and Spearman rank correlation (Information Coefficient)](#11-pearson-correlation-and-spearman-rank-correlation-information-coefficient)
- [12. Sharpe ratio and return moments](#12-sharpe-ratio-and-return-moments)
- [13. Probabilistic Sharpe Ratio (PSR) and Deflated Sharpe Ratio (DSR)](#13-probabilistic-sharpe-ratio-psr-and-deflated-sharpe-ratio-dsr)
- [14. Combinatorially Symmetric Cross-Validation (CSCV) and Probability of Backtest Overfitting (PBO)](#14-combinatorially-symmetric-cross-validation-cscv-and-probability-of-backtest-overfitting-pbo)
- [15. Purging, embargo and causal validation intervals](#15-purging-embargo-and-causal-validation-intervals)
- [16. Causal multi-timeframe alignment and availability](#16-causal-multi-timeframe-alignment-and-availability)
- [17. BOS (Break of Structure)](#17-bos-break-of-structure)
- [18. Displacement and impulse score](#18-displacement-and-impulse-score)
- [19. Fair Value Gap (FVG)](#19-fair-value-gap-fvg)
- [20. Liquidity pools and equal highs/lows](#20-liquidity-pools-and-equal-highslows)
- [21. Sweep confirmation validator](#21-sweep-confirmation-validator)
- [22. Institutional-style supply/demand zones](#22-institutional-style-supplydemand-zones)
- [23. Market-regime metadata](#23-market-regime-metadata)
- [24. FVG quality score](#24-fvg-quality-score)
- [25. RiskEngine: monetary risk and position sizing](#25-riskengine-monetary-risk-and-position-sizing)
- [26. Broker-aware execution-cost research](#26-broker-aware-execution-cost-research)
- [27. Attribution and terminology rules](#27-attribution-and-terminology-rules)
- [28. Implementation status is not trading authorization](#28-implementation-status-is-not-trading-authorization)
- [29. Selected references and attribution](#29-selected-references-and-attribution)
  - [Attribution boundaries](#attribution-boundaries)

## Notation and variable conventions

| Symbol | Meaning | Unit / convention |
|---|---|---|
| $t$ | Current observation/bar index | Discrete bar index |
| $N$ | Lookback or smoothing period | Number of bars/observations |
| $C_t$ | Close price at bar $t$ | Instrument price units |
| $O_t, H_t, L_t$ | Open, high and low at bar $t$ | Instrument price units |
| $\Delta C_t$ | Close-to-close price change | Instrument price units |
| $TR_t$ | True Range at bar $t$ | Instrument price units |
| $ATR_t$ | Average True Range | Instrument price units |
| $EMA_{N,t}$ | N-period exponential moving average | Instrument price units |
| $r_t$ | Return observation | Decimal return unless explicitly stated |
| $T$ | Number of return observations | Count |
| $\bar r$ | Sample mean return | Same unit as $r_t$ |
| $s_r$ | Sample standard deviation of returns | Same unit as $r_t$ |
| $\Phi$ | Standard normal cumulative distribution function | Probability mapping |
| $\gamma_3$ | Return skewness | Dimensionless |
| $\kappa$ | Raw kurtosis | Dimensionless |
| $SR^*$ | Benchmark Sharpe ratio | Same per-period convention as $SR$ |

A subscript identifies the bar/observation; a superscript such as SMA or Wilder identifies the smoothing convention. Unless a section says otherwise, price differences are in instrument price units, ratios are dimensionless, and return series use a consistent sampling interval.

## 1. Exponential moving average (EMA)

**Category:** Conventional time-series smoothing method.  
**Project status:** Implemented in trend and momentum feature modules.

Recursive form:

$$
EMA_t=\alpha C_t+(1-\alpha)EMA_{t-1},qquad
\alpha=\frac{2}{N+1}
$$

where (C_t) is the current close and (N) is the span/period. The initial seed depends on the library's initialization behavior; PulseViper uses pandas `ewm(span=N, adjust=False)`.

**Why used:** Smooths price history and creates comparable trend references (e.g., EMA20/50/200), distance and slope features.  
**Code:** `02_AI/Features/trend_features.py`; additional normalized E2 features are documented in [Research Methodology and Equations](Research_Methodology_and_Equations.md).  
**Limitations:** Lagging transform; period choice is a design parameter, not a universal market law. EMA ordering alone does not establish trend persistence or an entry signal.

## 2. EMA distance, slope and trend-stack heuristic

**Category:** Project-defined technical feature/heuristic.  
**Project status:** Implemented in `trend_features.py`.

Raw distance and slope:

$$
Distance_{N,t}=C_t-EMA_{N,t},qquad
Slope_{N,t}=EMA_{N,t}-EMA_{N,t-1}
$$

The legacy trend direction is +1 when EMA20 > EMA50 > EMA200, -1 for the reverse ordering, and 0 otherwise. Its trend-strength field is:

$$
Strength_t=|EMA20_t-EMA50_t|+|EMA50_t-EMA200_t|
$$

**Why used:** Encodes relative trend alignment and separation as machine-readable features.  
**Limitations:** The strength value is in price units and is not normalized by volatility. A stacked EMA state is a heuristic classification, not a statistically proven trend regime or a trading instruction.

## 3. Average True Range (ATR) and True Range

**Category:** Volatility/range indicator convention associated with J. Welles Wilder Jr.  
**Project status:** Multiple implementations exist; their smoothing details differ and must not be conflated.

True Range:

$$
TR_t=\max(H_t-L_t, |H_t-C_{t-1}|, |L_t-C_{t-1}|)
$$

A simple rolling ATR is:

$$
ATR^{SMA}_{N,t}=rac{1}{N}\sum_{i=0}^{N-1}TR_{t-i}
$$

Wilder's smoothed ATR uses a recursive smoothing update after initialization:

$$
ATR^{Wilder}_t=rac{(N-1)ATR^{Wilder}_{t-1}+TR_t}{N}
$$

**Important implementation distinction:** `02_AI/Features/volatility_features.py` uses a rolling simple mean for ATR14; `02_AI/Core/market_structure.py` also uses a rolling mean (with `min_periods=1`). Do not label those calculations “Wilder-smoothed ATR” without qualification.  
**Why used:** Scales range/volatility, swing reversals and normalized price movement.  
**Limitations:** ATR measures magnitude, not direction. Initialization and smoothing change values; comparisons must use the same convention.

## 4. Kaufman-style Efficiency Ratio (ER)

**Category:** Established technical-analysis indicator associated with Perry J. Kaufman's Adaptive Moving Average (KAMA).  
**Project status:** A Kaufman-style trailing path-efficiency calculation is implemented in `02_AI/Core/market_regime.py`.

$$
ER_t=\frac{|C_t-C_{t-N}|}{\sum_{i=0}^{N-1}|C_{t-i}-C_{t-i-1}|}
$$

The numerator is net displacement; the denominator is total path length. If the denominator is zero, implementation-specific missing/zero handling applies.

**Why used:** Distinguishes relatively directional movement (ratio nearer 1) from choppy back-and-forth movement (ratio nearer 0).  
**Limitations:** ER is not a probability of trend continuation. It depends on lookback and price sampling. The project uses it as trailing regime metadata; it should not be attributed to a complete KAMA implementation unless the adaptive smoothing constant and moving-average update are also present.

## 5. RSI (Relative Strength Index)

**Category:** Conventional momentum oscillator introduced by J. Welles Wilder Jr.  
**Project status:** Implemented in `02_AI/Features/momentum_features.py` using exponentially weighted gains/losses with `alpha=1/N`, `adjust=False`.

For price changes (\Delta C_t=C_t-C_{t-1}):

$$
Gain_t=\max(\Delta C_t,0),qquad Loss_t=\max(-\Delta C_t,0)
$$

$$
RS_t=rac{AvgGain_t}{AvgLoss_t},qquad
RSI_t=100-rac{100}{1+RS_t}
$$

The recursive averaging coefficient (1/N) is Wilder-style. The code uses `ewm(alpha=1/N, min_periods=N, adjust=False)` rather than explicitly seeding the Wilder averages with the first N-period simple mean. It also replaces a zero average-loss denominator with missing, so a perfectly one-sided rising window can yield NaN rather than the platform-specific 100 value. Treat this as Wilder-coefficient smoothing, not guaranteed bit-for-bit Wilder/platform RSI parity.

**Why used:** Encodes recent up-move versus down-move balance.  
**Limitations:** Overbought/oversold thresholds are not automatic reversal signals; strong trends can keep RSI elevated/depressed. Validate seed behavior against any external platform before comparing values.

## 6. MACD

**Category:** Conventional trend/momentum indicator commonly attributed to Gerald Appel.  
**Project status:** Implemented in `02_AI/Features/momentum_features.py` with conventional 12/26/9 periods.

$$
MACD_t=EMA_{12,t}-EMA_{26,t}
$$
$$
Signal_t=EMA_9(MACD_t),qquad Histogram_t=MACD_t-Signal_t
$$

**Why used:** Encodes the relationship between faster and slower smoothed price movement and its signal-line difference.  
**Limitations:** Lagging and parameter-dependent; crossovers can whipsaw in ranges. It is a feature, not proof of edge.

## 7. Rate of Change (ROC) and momentum

For lag (N):

$$
ROC_{N,t}=rac{C_t-C_{t-N}}{C_{t-N}}	imes100
$$

A raw momentum difference may instead be (M_{N,t}=C_t-C_{t-N}). These are not interchangeable: ROC is relative/percentage-scaled, while raw momentum is in price units.

**Project status:** ROC10 and Momentum10 are implemented in `momentum_features.py`; E2 returns use their own explicitly documented relative-return definitions.  
**Why used:** Represents direction and magnitude of recent price change.  
**Limitations:** Sensitive to lookback, price scale (for raw momentum), gaps and stale/missing history.

## 8. Candle geometry and named candle patterns

**Category:** Descriptive price-action conventions; not a single formal scientific theory.  
**Project status:** Implemented in `02_AI/Features/candle_features.py`.

For open (O), high (H), low (L), close (C):

$$
Body=|C-O|,\quad Range=H-L
$$
$$
UpperWick=H-\max(O,C),\quad LowerWick=\min(O,C)-L
$$
$$
BodyRatio=rac{Body}{Range},\quad
UpperWickRatio=\frac{UpperWick}{Range},\quad
LowerWickRatio=rac{LowerWick}{Range}
$$

Zero-range bars are represented as missing ratios rather than dividing by zero. The source defines doji as body ratio < 0.10, marubozu > 0.90, and pinbar when either wick ratio > 0.60. It also defines bullish/bearish engulfing, inside/outside bars, and range expansion/compression relative to a 20-bar average.

**Why used:** Converts candle shape and relative range into deterministic features.  
**Limitations:** Thresholds are project choices. Pattern names do not establish order-flow intent, institutional activity or future direction. “Pinbar” and similar labels are operational code definitions here.

## 9. Adaptive causal swing structure

**Category:** Project-defined state machine using volatility-scaled reversals; not a fixed-window pivot algorithm.  
**Project status:** Implemented in `02_AI/Core/market_structure.py`.

The module computes True Range and a rolling ATR reference. A candidate extreme is maintained until price reverses by a configured ATR multiple. The v6.1 code uses one causal reversal threshold for confirmation; the leg excursion multiple is retained for scale classification (MICRO / INTERNAL / MAJOR), not as a second confirmation gate.

Conceptually:

$$
ReversalThreshold_t=k_{rev}	imes ATR_{reference,t}
$$

$$
ExcursionATR=rac{|P_{extreme}-P_{prior swing}|}{ATR_{reference}}
$$

The implementation uses the greater of candidate ATR and current ATR as its ATR reference to avoid a sharp ATR collapse on the confirmation bar making reversal artificially easy. Exact event placement is on the confirmation row; the actual extreme's origin index/time/price is stored separately.

**Why used:** Avoids look-ahead confirmation from centered pivots and adapts swing confirmation to recent volatility.  
**Limitations:** Thresholds such as 0.55 ATR, 1.50 ATR and 2.50 ATR are engineering parameters, not universal constants. Confirmation delay is inherent; downstream code must respect confirmation time, not retroactively treat the origin extreme as known at that time.

## 10. Equal-high / equal-low liquidity heuristic

**Category:** Market-structure convention used in price-action/SMC/ICT communities; not a universal exchange-level liquidity measurement.  
**Project status:** Equal-high/low clustering is implemented in `02_AI/Core/liquidity_engine.py`.

The engine compares candidate highs/lows within a configured tolerance and maintains state. Equal highs are labelled buy-side liquidity and equal lows sell-side liquidity according to the project's convention.

A tolerance may be expressed as a price distance or normalized by volatility, depending on the exact caller/configuration. The code's exact configured tolerance is authoritative.

**Why used:** Creates repeatable candidate reference zones for later research.  
**Limitations:** A chart-level equal high/low does not reveal the actual resting order book, stop locations or institutional intent. “Liquidity sweep” must be documented as an operational price-event definition wherever implemented; it must not be inferred merely from touching an equal-high/low zone.

## 11. Pearson correlation and Spearman rank correlation (Information Coefficient)

**Category:** Standard statistical association measures.  
**Project status:** Implemented in `02_AI/MarketIntelligence/information_coefficient.py`.

Pearson correlation:

$$
r_{xy}=\frac{\sum_i(x_i-\bar{x})(y_i-\bar{y})}
{\sqrt{\sum_i(x_i-\bar{x})^2\sum_i(y_i-\bar{y})^2}}
$$

Spearman's rank correlation is Pearson correlation applied to ranked observations; the project uses average ranks for ties.

**Why used:** Measures linear association (Pearson) and monotonic rank association (Spearman) between feature values and outcomes.  
**Limitations:** Association is not causation, not necessarily predictive out of sample, and not by itself a significance test. Serial dependence, overlapping horizons, selection and multiple testing can distort inference.

## 12. Sharpe ratio and return moments

**Category:** Portfolio-performance statistic; the classic Sharpe ratio is associated with William F. Sharpe's 1966 work on mutual fund performance.  
**Project status:** Implemented in `02_AI/MarketIntelligence/sharpe_research_statistics.py`.

$$
SR=rac{ar r}{s_r}
$$

The source uses sample standard deviation ((ddof=1)) and does not automatically annualize. It calculates empirical skewness and raw kurtosis for the PSR calculation.

**Why used:** Summarizes mean return relative to return variability on the supplied period basis.  
**Limitations:** Sensitive to sampling frequency, serial correlation, fat tails, nonstationarity, costs and strategy selection. Never compare annualized and non-annualized Sharpe values as if they were the same unit.

## 13. Probabilistic Sharpe Ratio (PSR) and Deflated Sharpe Ratio (DSR)

**Category:** Published statistical framework.  
**Research attribution:** Bailey and López de Prado, “The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality” (2014).  
**Project status:** Implemented in `sharpe_research_statistics.py`.

The source's PSR form is:

$$
PSR=\Phi\left(
rac{(SR-SR^*)\sqrt{T-1}}
{\sqrt{1-\gamma_3 SR+rac{\kappa-1}{4}SR^2}}
ight)
$$

where (SR^*) is the benchmark Sharpe, (T) sample count, (gamma_3) skewness, and (kappa) raw kurtosis. DSR evaluates PSR against an expected-maximum Sharpe benchmark reflecting the effective number of trials and dispersion of trial Sharpes. The implementation has special handling for one and two trials and uses the cited approximation for larger trial counts.

**Why used:** Addresses uncertainty, non-normal return moments and selection bias from trying multiple strategies.  
**Limitations:** Depends on defensible trial-universe accounting, consistent return units and assumptions behind the asymptotic approximation. It cannot repair bad data, hidden trials or invalid sampling, and is not a profitability guarantee.

## 14. Combinatorially Symmetric Cross-Validation (CSCV) and Probability of Backtest Overfitting (PBO)

**Category:** Published backtest-overfitting diagnostic.  
**Research attribution:** Bailey, Borwein, López de Prado and Zhu, “The Probability of Backtest Overfitting” (2017).  
**Project status:** Implemented in `02_AI/MarketIntelligence/overfitting_research.py`, alongside a separate purged chronological split planner.

CSCV partitions the common return history into an even number of blocks, evaluates combinations of half the blocks in-sample and the complementary half out-of-sample, selects the in-sample winner, then ranks that selected candidate out of sample. The source computes a rank logit and reports the fraction of splits where the selected candidate's relative OOS rank is at or below the midpoint (logit <= 0) as PBO.

For candidate rank (r) among (N) candidates, the implementation uses:

$$
\omega=\frac{r}{N+1},\qquad
logit=\ln\left(\frac{\omega}{1-\omega}\right)
$$

$$
PBO=\frac{\#\{splits:logit\le0\}}{\#splits}
$$

**Why used:** Estimates how often an in-sample-selected winner ranks poorly on complementary data under the declared candidate universe.  
**Limitations:** It is not a replacement for chronological walk-forward evaluation, untouched holdouts or prospective validation. Results depend on the complete candidate universe, common aligned periods, metric choice and data assumptions. The source also provides a distinct purged validation planner; do not describe that planner as the same operation as CSCV.

## 15. Purging, embargo and causal validation intervals

**Category:** Published financial-ML validation concepts, commonly discussed in López de Prado's *Advances in Financial Machine Learning* (2018); project-specific planner behavior must be described from source.  
**Project status:** Planning infrastructure is implemented in `overfitting_research.py`.

Each sample carries an information-start timestamp, prediction-available timestamp, label-end timestamp and outcome-available timestamp. The planner removes training samples whose information/outcome intervals overlap the protected test interval, can apply pre-test gap and post-test embargo, and supports `FORWARD_ONLY` and `PURGED_BLOCK` modes.

**Why used:** Prevents overlapping information and labels from contaminating validation splits.  
**Limitations:** Correct interval definitions are essential. A split planner returning IDs does not itself prove data isolation unless the downstream loader enforces those IDs. The source describes `PURGED_BLOCK` as an offline diagnostic, not a live-causal walk-forward policy.

## 16. Causal multi-timeframe alignment and availability

**Category:** Time-series data engineering and information-set discipline; project contract rather than a single researcher's proprietary theory.  
**Project status:** Implemented in E2-A/E2-B/E2-C source modules.

A higher-timeframe candle may only be used after it is complete and available to the decision process. The relevant timestamp is not merely the candle's open time: the decision timestamp and data-availability timestamp must be respected. E2 aligns M1/M5/M15/H1/H4 completed-bar histories and builds base/fusion features from the allowed information set.

**Why used:** Prevents future-bar leakage when lower and higher timeframes are joined.  
**Limitations:** Correctness depends on timestamp basis, broker server-time normalization, session gaps, bar completion, stale/missing data and downstream consumers respecting readiness/availability metadata.

## 17. BOS (Break of Structure)

**Category:** Price-action / market-structure convention; no single universally standardized scientific definition.  
**Project status:** Implemented in `02_AI/Core/bos_engine.py`, consuming confirmed swings from `market_structure.py`.

The engine checks current close against structure levels known before the current candle, applies a configurable ATR break buffer (default 0.05 ATR), emits bullish/bearish BOS once per swing, and only then registers swings confirmed on the current candle. Context is classified as continuation or reversal relative to the supplied structure bias.

A conceptual bullish break is (C_t > H_{known}+b\cdot ATR_t); bearish is (C_t < L_{known}-b\cdot ATR_t), where (H_{known}) / (L_{known}) are prior confirmed swing levels and (b) is the configured buffer. Exact event logic is defined by the source.

**Why used:** Turns a confirmed structural level break into a causal event with a stable swing identity.  
**Limitations:** BOS is a project operational definition, not proof of institutional order flow. Its meaning depends on swing confirmation and buffer settings.

## 18. Displacement and impulse score

**Category:** Project-defined candle-expansion heuristic, not a named academic model.  
**Project status:** Implemented in `02_AI/Core/displacement_engine.py`.

The module computes a rolling-mean True Range ATR (period 14 by default), candle body ratio and range-to-ATR expansion:

$$
BodyRatio_t=\frac{|C_t-O_t|}{H_t-L_t},\qquad
Expansion_t=\frac{H_t-L_t}{ATR_t}
$$

A displacement flag is set when (BodyRatio_t\ge0.70) and (Expansion_t\ge1.50) under the default configuration. The score is:

$$
Score_t=50\cdot BodyRatio_t+
50\cdot\min\left(1,\frac{Expansion_t}{1.50}\right)
$$

clipped to [0,100]. `institutional_move` is +1 for bullish displacement, -1 for bearish displacement, otherwise 0.

**Why used:** Captures a large-range candle with a relatively large body in a deterministic way.  
**Limitations:** Thresholds and score weights are engineering choices. The field name `institutional_move` is a label, not evidence that an institution caused the candle.

## 19. Fair Value Gap (FVG)

**Category:** Three-candle price-action convention used in SMC/ICT-style chart analysis; not a direct measurement of exchange order-book imbalance.  
**Project status:** Detection in `02_AI/Core/fvg_engine.py`; lifecycle in `fvg_mitigation_engine.py`; weighted quality heuristic in `fvg_quality_engine.py`.

For candle index (t), the detector uses a three-candle gap:
- Bullish: (Low_t > High_{t-2}), zone ([High_{t-2},Low_t]).
- Bearish: (High_t < Low_{t-2}), zone ([High_t,Low_{t-2}]).

Gap size is normalized by ATR and filtered by configured minimum/maximum ATR ratios (defaults 0.10 and 5.00). The detector emits an event at the third candle; the mitigation engine later tracks fill, rejection and lifecycle. A rejection threshold defaults to 0.25 and full mitigation defaults to 1.0.

**Why used:** Represents a visible non-overlap between the first and third candle ranges as a candidate price zone.  
**Limitations:** OHLC gaps between candle ranges are not proof of untraded prices, institutional activity or future support/resistance. Results depend on timeframe, feed, candle construction and ATR convention.

## 20. Liquidity pools and equal highs/lows

**Category:** Price-action/SMC/ICT convention implemented as a chart-derived proxy.  
**Project status:** `02_AI/Core/liquidity_engine.py` and `liquidity_sweep_engine.py`.

The equal-high/low detector scans a trailing 20-bar history by default and checks whether at least two historical highs/lows fall within a fixed price tolerance (default 0.10) of the current candidate high/low. Equal highs are labelled buy-side liquidity; equal lows sell-side liquidity. This is a fixed price tolerance, not an ATR-normalized tolerance in this module.

The sweep engine replays existing active pools chronologically before registering current-bar liquidity. Default sweep buffer is 0.05 price units. A buy-side level is swept when current high exceeds level + buffer and current close returns below the level; a sell-side level is swept when current low falls below level - buffer and current close returns above it. It then removes the swept pool from active memory.

**Why used:** Creates repeatable, causal candidate liquidity levels and raid events from OHLC history.  
**Limitations:** The chart does not expose actual resting stops, depth or participant identity. A sweep is a coded price pattern, not proof that stops were triggered or that banks manipulated price.

## 21. Sweep confirmation validator

**Category:** Project-defined confluence rule.  
**Project status:** Implemented in `02_AI/Core/liquidity_sweep_validator.py`.

Defaults require displacement, displacement score at least 60, BOS and directional agreement. A buy-side sweep is validated only with bearish displacement/BOS; a sell-side sweep only with bullish displacement/BOS. The exact output fields and conditions are source-defined.

**Why used:** Filters raw sweep observations through additional price-action events.  
**Limitations:** It is a deterministic rule, not a calibrated probability. It may reduce event count without improving out-of-sample expectancy.

## 22. Institutional-style supply/demand zones

**Category:** Project-defined price-action proxy, not proof of institutional orders.  
**Project status:** Implemented in `02_AI/Core/institutional_zones.py` with separate causal and retrospective APIs.

The causal `generate()` / `generate_causal()` path emits a zone event only on the later confirmation candle after configured displacement; it stores origin and confirmation positions separately. The separate `detect()` / `generate_research()` path is retrospective and may use future candles; its `izlabel_` outputs must not enter a causal/live chain.

Default configuration includes minimum body ratio 0.25, minimum displacement score 55, maximum zone size 3 ATR and a three-bar confirmation/lookahead parameter (interpreted as a maximum confirmation delay in causal mode). Exact zone construction and strength scoring are in source.

**Why used:** Encodes a candidate supply/demand area with explicit origin and causal confirmation time.  
**Limitations:** The word “institutional” is conventional naming only. Retrospective outputs are look-ahead labels and must remain segregated.

## 23. Market-regime metadata

**Category:** Project-defined causal classification using standard range/volatility statistics.  
**Project status:** Implemented in `02_AI/Core/market_regime.py`; E2-B reuses it.

- ATR: rolling simple mean of True Range with a 14-bar full warmup unless a valid supplied ATR is present.
- ATR percentile: right-aligned rolling rank of current ATR over 240 bars, requiring 60 samples by default, expressed from 0 to 100.
- Efficiency ratio: absolute net close displacement divided by total absolute close-to-close path over 20 bars.
- Directional move in ATR units: signed net close displacement divided by ATR.
- Trend state: requires both efficiency at least 0.35 and absolute directional move at least 1.0 ATR by default.
- Trend strength combines efficiency and capped absolute directional movement; volatility labels use 33rd/67th percentile thresholds.

**Why used:** Produces causal descriptive metadata for trend/volatility conditions without itself making trade decisions.  
**Limitations:** All periods and cutoffs are provisional engineering defaults. Percentile ranks are rolling and sample-dependent; regime labels are not predictive probabilities.

## 24. FVG quality score

**Category:** Project-defined weighted confluence score.  
**Project status:** Implemented in `02_AI/Core/fvg_quality_engine.py`.

Default component weights are displacement 25, BOS 25, liquidity 20, mitigation 15 and structure 15. Each component is scaled from 0 to 100, then the weighted sum is:

$$
Q=0.25D+0.25B+0.20L+0.15M+0.15S
$$

where D, B, L, M and S are the respective component scores. The result is clipped to [0,100]. Grades are A at 80+, B at 65–under 80, C at 50–under 65, D above 0–under 50, and NONE at 0. The code derives component scores from available event columns and produces a weighted quality score/grade and confluence count.

**Why used:** Summarizes several coded event flags into a compact descriptive score.  
**Limitations:** The weights are hand-set, not estimated from a calibrated statistical model. The `fvg_institutional` output is a project label, not a verified claim about the actors behind the price movement.

## 25. RiskEngine: monetary risk and position sizing

**Category:** Deterministic risk arithmetic and rule checks; not a broker execution service.  
**Project status:** Implemented in `02_AI/Core/risk_engine.py`; test: `04_Testing/ai/core/test_risk_engine.py`.

Percentage risk amount:

$$
RiskAmount=Balance\times\frac{RiskPercent}{100}
$$

Position-size formula:

$$
PositionSize_{raw}=\frac{RiskAmount}{|Entry-SL|\times ValuePerPriceUnit}
$$

The result is rounded down to the configured volume step (default 0.01), then bounded by minimum/maximum size. Defaults include 1% requested risk (clamped 0.1%–2%), $3 minimum balance, fixed $1 risk for balances from $3 through $100, 0.01 minimum size, 100 maximum size, minimum reward/risk 1.5 and maximum spread 300 points.

**Important implementation limitations:** `value_per_price_unit` defaults to 1.0 and must be supplied correctly for the actual contract/account currency; the RiskEngine does not fetch broker specifications, convert currencies, model commission/slippage/swap, or place orders. `validate_spread(None)` currently passes the spread check, so a caller must enforce quote availability separately. These are current source semantics, not recommended risk settings.

**Why used:** Provides deterministic checks and a lot-size calculation from declared monetary risk and stop distance.  
**Limitations:** The configured small-account fixed $1 risk can represent a very large percentage of a small balance; it is legacy project policy, not a recommendation. A lot calculation is only as correct as its contract-value input.

## 26. Broker-aware execution-cost research

**Category:** Research accounting and descriptive execution-cost estimation.  
**Project status:** Implemented in `adaptive_execution_cost.py`, `broker_metadata_adapter.py` and `empirical_cost_intelligence.py`; tests are under `04_Testing/ai/shadow/test_*execution_cost*.py`, `test_broker_metadata_adapter.py` and `test_empirical_cost_intelligence.py`.

The adaptive calculator requires an explicit broker/server/symbol/account-currency/profit-currency/contract-size/tick/volume specification and supports only the declared linear calculation mode. It validates min/max/step volume. The cost scenario requires commission per lot round trip, entry/exit slippage and signed buy/sell swap inputs; missing costs raise an error rather than being treated as zero. Bid/ask quotes are used directly:

$$
Gross_{BUY}=Bid_{exit}-Ask_{entry},\
Gross_{SELL}=Bid_{entry}-Ask_{exit}
$$

Commission is round-trip commission-per-lot × lots; slippage cost is (entry + exit adverse price movement) × contract size × lots × FX conversion. Spread is already embedded in executable-side bid/ask returns and must not be deducted a second time.

The empirical estimator is bound to broker/server/symbol/account/specification identity and timestamps. Default sampling policy includes 24-hour spread lookback, 100 minimum spread samples, 30 fills per leg/side group, 30 commission observations per group, spread freshness 300 seconds and fill freshness 7 days. It reports descriptive mean/std/minimum/median/p90/p95/p99/maximum distributions and baseline/conservative/stress scenario percentiles (p50/p90/p95). These are provisional engineering policy requirements, not statistical guarantees or live authorization.

**Limitations:** The broker metadata adapter is read-only and does not initialize MT5 or submit orders. Cost estimates are research outputs, not live routing controls or a broker ranking. Only supported linear instruments are accepted; other calculation modes fail closed.

## 27. Attribution and terminology rules

Use the following attribution discipline:

- Attribute Wilder-style RSI and ATR concepts to J. Welles Wilder Jr., but document the exact project smoothing and initialization rather than claiming platform parity.
- Attribute MACD convention to Gerald Appel, while keeping project periods explicit.
- Attribute the Kaufman-style Efficiency Ratio to Perry J. Kaufman's KAMA literature, but do not claim the repository implements full KAMA unless it does.
- Attribute PSR/DSR to Bailey and López de Prado (2014), and CSCV/PBO to Bailey, Borwein, López de Prado and Zhu (2017).
- Attribute Sharpe's original performance-ratio work to William F. Sharpe (1966).
- Treat equal highs/lows, liquidity pools, sweep labels, candle patterns and EMA-stack classifications as operational conventions/heuristics unless a specific peer-reviewed definition is being implemented and cited.
- Do not describe any heuristic as “institutional order flow” unless the system actually observes order-book/transaction data capable of supporting that claim.

## 28. Implementation status is not trading authorization

The presence of a calculation in source code establishes only that a calculation exists. It does not establish:
- a profitable or statistically significant edge;
- broker-independent execution;
- live data parity;
- permission to train or evaluate on protected partitions;
- order-routing or live-execution capability;
- risk controls being enforced at runtime.

For current phase, evidence and authorization status, use [Current Development Status](Current_Development_Status.md), [Research Evidence Index](Research_Evidence_Index.md), and [Testing Guide](Testing_Guide.md). For equations already specific to E2 and E1 research engines, use [Research Methodology and Equations](Research_Methodology_and_Equations.md).

## 29. Selected references and attribution

These references explain the origin or published method behind named indicators/statistics. They do not establish that PulseViper's implementation is identical to the original method, nor that the method has a profitable edge on XAUUSD.

1. **Wilder, J. Welles Jr. (1978).** *New Concepts in Technical Trading Systems*. Trend Research. Reference for the original RSI, True Range/ATR and Directional Movement material. [Bibliographic record](https://books.google.com/books?vid=ISBN0894590278). PulseViper's ATR smoothing and RSI initialization differ in the specific ways described above.
2. **Kaufman, Perry J. (1995).** *Smarter Trading: Improving Performance in Changing Markets*. McGraw-Hill. Reference for the Efficiency Ratio and Kaufman's Adaptive Moving Average family. PulseViper's market-regime module uses the trailing path-efficiency ratio; it does not thereby implement full KAMA. [Kaufman's ER discussion](https://www.nzdr.ru/data/media/biblio/kolxoz/F/FT/Kaufman%20P.J.%20Smarter%20trading%20%28MGH%2C%201995%29%28ISBN%200070340021%29%28267s%29_FT_.pdf).
3. **Appel, Gerald (2005).** *Technical Analysis: Power Tools for Active Investors*. Financial Times/Prentice Hall. Reference for MACD; Appel identifies MACD as his late-1970s invention. [Publisher/book record](https://www.informit.com/store/technical-analysis-power-tools-for-active-investors-9780131479029).
4. **Sharpe, William F. (1966).** “Mutual Fund Performance.” *The Journal of Business*, 39(1), Part 2, 119–138. [DOI: 10.1086/294846](https://doi.org/10.1086/294846). PulseViper reports per-period Sharpe and does not automatically annualize.
5. **Bailey, David H., and Marcos López de Prado (2014).** “The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality.” *The Journal of Portfolio Management*, 40(5), 94–107. [SSRN record](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551). PulseViper's PSR/DSR implementation follows this research framework with explicit code-level assumptions and approximations.
6. **Bailey, David H., Jonathan M. Borwein, Marcos López de Prado, and Qiji Jim Zhu (2017).** “The Probability of Backtest Overfitting.” *The Journal of Computational Finance*. [DOI: 10.21314/JCF.2016.322](https://doi.org/10.21314/JCF.2016.322) and [institutional publication record](https://scholarworks.wmich.edu/math_pubs/42). The paper presents CSCV as a framework for estimating PBO; PulseViper's code should be interpreted according to its exact split/ranking implementation.
7. **López de Prado, Marcos (2018).** *Advances in Financial Machine Learning*. Wiley. Reference for financial-ML validation practices including purging and embargo concepts. The repository's split planner is an implementation-specific utility; it is not a substitute for verifying the downstream data loader's actual isolation.
8. **Pearson correlation and Spearman rank correlation.** These are standard statistical association measures named for Karl Pearson and Charles Spearman. They are descriptive measures of linear and monotonic association, respectively; neither implies causation. The IC implementation uses average ranks for ties.

### Attribution boundaries

- Wilder, Kaufman, Appel, Sharpe, Bailey, Borwein, López de Prado, Zhu, Pearson and Spearman are cited only for the named indicator/statistical method they are associated with.
- No researcher is credited with PulseViper's custom swing state machine, displacement score, equal-high/low tolerance, sweep validator, FVG quality weights, market-regime thresholds, E2 fusion schema or broker-cost policy. Those are project-specific engineering definitions.
- “SMC”, “ICT”, “institutional liquidity”, “order block”, “fair value gap”, “BOS” and “liquidity sweep” are not treated here as a single peer-reviewed scientific theory. Where the repository uses these labels, the source-code event definition is the operational authority.
