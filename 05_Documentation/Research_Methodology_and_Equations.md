# Research Methodology and Equations

**Snapshot:** 2026-12-18. Formula blocks use GitHub-compatible display math delimiters (`$$` on separate lines); inline symbols use single-dollar delimiters. Source-backed equations and limitations for the active E1/E2 research modules.

. Formula descriptions are checked against the source-code baseline at E2-C and the related E1 research modules. Source-backed equations and limitations for the active E1/E2 research modules.


## Table of contents

- [Notation and variable definitions](#notation-and-variable-definitions)
- [Evidence rules](#evidence-rules)
- [E2 returns and normalized features](#e2-returns-and-normalized-features)
- [E2 fusion relationships](#e2-fusion-relationships)
- [Sharpe and return moments](#sharpe-and-return-moments)
- [Probabilistic Sharpe Ratio](#probabilistic-sharpe-ratio)
- [Deflated Sharpe Ratio](#deflated-sharpe-ratio)
- [Information Coefficient](#information-coefficient)
- [CSCV / PBO](#cscv-pbo)
- [Outcomes and costs](#outcomes-and-costs)
- [Evidence governance modules](#evidence-governance-modules)
- [Source modules](#source-modules)
- [Theory and indicator traceability](#theory-and-indicator-traceability)
- [Trading and broker mechanics (educational reference)](#trading-and-broker-mechanics-educational-reference)

## Notation and variable definitions

| Symbol | Definition |
|---|---|
| $C_t$ | Close price at bar $t$ |
| $k$ | Lag in bars |
| $R_{t,k}$ | Relative close-to-close return over $k$ bars |
| $EMA_{N,t}$ | N-period EMA at bar $t$ |
| $ATR_t$ | ATR value supplied by the existing regime/feature implementation |
| $d_i,d_j$ | Encoded timeframe direction in $\{-1,0,+1\}$ |
| $A_{ij}$ | Pairwise direction agreement product |
| $B$ | Mean direction balance across five timeframes |
| $r_t$ | Per-period return observation |
| $\bar r,s_r$ | Sample mean and sample standard deviation of returns |
| $T$ | Number of return observations |
| $SR,SR^*$ | Observed and benchmark per-period Sharpe ratios |
| $\gamma_3,\kappa$ | Return skewness and raw kurtosis |
| $\Phi$ | Standard normal cumulative distribution function |

The period, bar interval, price units and return convention must remain consistent within each calculation. These definitions describe notation; source code remains authoritative for initialization, missing values and implementation defaults.

## Evidence rules

A metric is not valid inference merely because it can be calculated. Data provenance, sampling, independence, costs, selection effects, availability and frozen policy must also be justified. Software tests do not establish profitability. The 331-feature portable/C04/R03 lineage is separate from E2's 140/220 MTF feature representation.

## E2 returns and normalized features

For close (C_t) and lag (k), the code's relative return is:

$$
R_{t,k}=\frac{C_t-C_{t-k}}{C_{t-k}}
$$

Momentum acceleration is the difference between the current five-bar return and the preceding five-bar return:

$$
A_t=R_{t,5}-R_{t-5,5}
$$

EMA distance and gap are normalized by current close:

$$
D_{20}=\frac{C_t-EMA_{20,t}}{C_t},\quad
D_{50}=\frac{C_t-EMA_{50,t}}{C_t},\quad
G_{20,50}=\frac{EMA_{20,t}-EMA_{50,t}}{C_t}
$$

ATR-relative volatility is (ATR_t/C_t). Rolling return dispersion uses sample standard deviation (`ddof=1`) over the latest 20 close percentage changes. ATR percentile is inherited from the existing regime engine and divided by 100; it is not a newly fitted percentile model.

## E2 fusion relationships

For direction encodings (d_i,d_j\in\{-1,0,+1\}):

$$
A_{ij}=d_i d_j
$$

Opposition is 1 only when the two directions are strictly opposite and nonzero. Other pairwise features are left-minus-right differences in EMA gap, efficiency, ATR percentile and range position.

Global direction balance is:

$$
B=\frac{1}{5}\sum_{i=1}^{5}d_i
$$

Global bullish/bearish/ranging fractions are counts divided by five. Pairwise agreement/conflict fractions use all ten unordered timeframe pairs. Global ATR-percentile dispersion is population standard deviation. Global features require all five timeframes; the denominator is never silently reduced.

## Sharpe and return moments

The source computes per-period Sharpe:

$$
SR=\frac{\bar r}{s_r}
$$

where (s_r) is sample standard deviation with (ddof=1). The implementation does not automatically annualize. Skewness and raw kurtosis use empirical central moments with denominator (T).

## Probabilistic Sharpe Ratio

The implemented conditional asymptotic expression is:

$$
PSR=\Phi\!\left(
\frac{(SR-SR^*)\sqrt{T-1}}
{\sqrt{1-\gamma_3 SR+\frac{\kappa-1}{4}SR^2}}
\right)
$$

Here (SR^*) is the benchmark Sharpe, (T) the sample count, (gamma_3) skewness and (kappa) raw kurtosis. The implementation requires consistent non-annualized Sharpe units and checks (kappa\ge\gamma_3^2+1). Its docstring explicitly does not establish whether return-independence assumptions hold.

## Deflated Sharpe Ratio

DSR evaluates PSR against an expected-maximum null Sharpe benchmark based on effective trial count and trial-Sharpe variance. Source behavior: one trial gives zero benchmark; two trials use the exact Gaussian result (sigma/\sqrt{\pi}); three or more use the implemented Bailey–López de Prado approximation. Interpretation requires a defensible complete trial universe and matching per-period units.

## Information Coefficient

The IC module calculates Pearson correlation and Spearman rank correlation using average tie ranks. Its Pearson function explicitly makes no significance claim. IC is descriptive association, not causal proof or standalone evidence of out-of-sample skill.

## CSCV / PBO

The overfitting module evaluates a declared frozen candidate universe using CSCV. The default policy uses eight even-numbered blocks, a minimum sample count per block, a combination budget and either Sharpe or mean excess return as the ranking metric. Candidate returns must be cost-adjusted excess returns on a common period basis and available before evaluation time. The report is descriptive; CSCV/PBO does not replace an untouched holdout or prospective evaluation.

## Outcomes and costs

The multi-horizon outcome generator supports 60-, 300- and 900-second horizons and aligns outcomes to quote observations at or after the horizon. Bid/ask pricing already incorporates spread in that calculation. Cost research keeps spread, commission, slippage and swap distinct. Unknown cost inputs must not be silently replaced with zero; empirical estimates are broker-context-bound.

## Evidence governance modules

- `research_policy_binding.py`: frozen policy binding.
- `statistical_evidence_contract.py`: statistical evidence contract and ledger verification.
- `statistical_recomputation_engine.py`: ledger-bound recomputation.
- `research_acceptance_engine.py`: acceptance and assurance binding.

## Source modules

`information_coefficient.py`, `sharpe_research_statistics.py`, `overfitting_research.py`, `multi_horizon_outcome_generator.py`, `adaptive_execution_cost.py`, `empirical_cost_intelligence.py`, `causal_regime_intelligence.py`, and the four E1-F modules above. Exact runtime behavior and policy defaults remain defined by source and frozen research artifacts.

## Theory and indicator traceability

For source-mapped explanations of EMA, ATR, RSI, MACD, Kaufman-style efficiency ratio, candle geometry, adaptive causal swings, equal-high/low liquidity heuristics, IC, Sharpe/PSR/DSR, CSCV/PBO and purged validation, see [Theory and Research Reference](Theory_and_Research_Reference.md). It identifies attribution, formulas, source locations, rationale and limitations; it does not imply a validated trading edge.

## Trading and broker mechanics (educational reference)

For foundational definitions and worked formulas covering bid/ask, spread conversion, pips/points/ticks, contract and tick value, commission, swap, slippage, total cost, position sizing, risk budget, drawdown, leverage/margin and broker due diligence, see [Trading Foundations, Broker Mechanics and Risk](Trading_Foundations_Broker_Mechanics_and_Risk.md).

That guide is deliberately broader than the current implementation. Its formulas are educational reference material unless a specific source module and test are identified. In particular, a documented lot-sizing formula does not imply PulseViper places orders or calculates live position size. Broker costs must remain bound to the exact legal entity, account type, symbol, contract specification, feed and observation period. Avoid double-counting spread when bid/ask fills already embed it.
