# PulseViper XAU AI — Documentation Index

**Documentation snapshot:** 2026-12-18  
**Source authority:** `feature/quantum-brain-v2`, reviewed through application-source commit `84a12d932515c18a4574edcf22710ef11d2ee253` (E2-C).  
**Important:** The code in `main` remains an older baseline. This documentation-only publication makes current explanations and navigation visible from the default branch; it does not merge feature-branch application code.

This is the starting point for readers. Use the links below instead of searching through long paragraphs. Every major concept has a dedicated heading, and the formula documents include a symbol/variable explanation, implementation note and limitation.

## 1. Start here

1. [Project overview and current snapshot](../README.md)
2. [Current development status](Current_Development_Status.md)
3. [Architecture and system boundaries](Architecture.md)
4. [Developer guide and setup](Developer_Guide.md)
5. [Development roadmap](Development_Roadmap.md)

## 2. Core technical documentation

| Topic | Document | What it answers |
|---|---|---|
| System design | [Architecture](Architecture.md) | How data, features, research, risk and execution layers are separated |
| Feature definitions | [Feature List](Feature_List.md) | What features exist and which feature lineage they belong to |
| Module definitions | [Module List](Module_List.md) | What each major source module is responsible for |
| Multi-timeframe engine | [Multi-Timeframe Intelligence](Multi_Timeframe_Intelligence.md) | M1/M5/M15/H1/H4 alignment, feature families and fusion |
| Current state | [Current Development Status](Current_Development_Status.md) | Completed, current, blocked and planned work |
| Version history | [Version History](Version_History.md) | Dated milestones and changes |

## 3. Equations, indicators and research mathematics

- [Research Methodology and Equations](Research_Methodology_and_Equations.md) — E2 returns, normalized features, fusion relationships, Sharpe, PSR, DSR, IC, CSCV/PBO, outcomes and cost accounting.
- [Theory and Research Reference](Theory_and_Research_Reference.md) — EMA, ATR, RSI, MACD, ROC, efficiency ratio, candle geometry, market structure, liquidity, BOS, displacement, FVG, zone heuristics, statistical methods and risk-engine mathematics.
- [Trading Foundations, Broker Mechanics and Risk](Trading_Foundations_Broker_Mechanics_and_Risk.md) — bid/ask, spread, pips/points/ticks, contract size, tick value, commission, swap, slippage, position sizing, expectancy, drawdown, leverage and margin.

### Equation lookup

| Equation / concept | Find it in |
|---|---|
| EMA recursion and EMA distance/slope | [Theory §1–2](Theory_and_Research_Reference.md#1-exponential-moving-average-ema) |
| True Range, simple ATR and Wilder ATR | [Theory §3](Theory_and_Research_Reference.md#3-average-true-range-atr-and-true-range) |
| Kaufman-style Efficiency Ratio | [Theory §4](Theory_and_Research_Reference.md#4-kaufman-style-efficiency-ratio-er) |
| RSI gains/losses and oscillator | [Theory §5](Theory_and_Research_Reference.md#5-rsi-relative-strength-index) |
| MACD and ROC | [Theory §6–7](Theory_and_Research_Reference.md#6-macd) |
| Candle geometry | [Theory §8](Theory_and_Research_Reference.md#8-candle-geometry-and-named-candle-patterns) |
| Information Coefficient | [Theory §11](Theory_and_Research_Reference.md#11-pearson-correlation-and-spearman-rank-correlation-information-coefficient) |
| Sharpe, PSR and DSR | [Theory §12–13](Theory_and_Research_Reference.md#12-sharpe-ratio-and-return-moments) |
| CSCV / Probability of Backtest Overfitting | [Theory §14](Theory_and_Research_Reference.md#14-combinatorially-symmetric-cross-validation-cscv-and-probability-of-backtest-overfitting-pbo) |
| Purging and embargo | [Theory §15](Theory_and_Research_Reference.md#15-purging-embargo-and-causal-validation-intervals) |
| BOS, displacement, FVG and liquidity sweeps | [Theory §17–21](Theory_and_Research_Reference.md#17-bos-break-of-structure) |
| FVG quality score | [Theory §24](Theory_and_Research_Reference.md#24-fvg-quality-score) |
| RiskEngine risk amount and lot sizing | [Theory §25](Theory_and_Research_Reference.md#25-riskengine-monetary-risk-and-position-sizing) |
| Spread conversion and spread cost | [Trading foundations §4](Trading_Foundations_Broker_Mechanics_and_Risk.md#4-bid-ask-spread-points-pips-and-ticks) |
| Total execution cost | [Trading foundations §5](Trading_Foundations_Broker_Mechanics_and_Risk.md#5-commission-swap-slippage-and-total-trading-cost) |
| Position size, risk/reward and expectancy | [Trading foundations §6](Trading_Foundations_Broker_Mechanics_and_Risk.md#6-position-sizing-and-risk-formulas) |
| Leverage and margin | [Trading foundations §6](Trading_Foundations_Broker_Mechanics_and_Risk.md#6-position-sizing-and-risk-formulas) |

## 4. Broker, trading and risk foundations

1. [Broker models and how to verify the legal entity](Trading_Foundations_Broker_Mechanics_and_Risk.md#2-broker-execution-models)
2. [Regulatory and broker due diligence checklist](Trading_Foundations_Broker_Mechanics_and_Risk.md#3-broker-due-diligence-and-safety-checks)
3. [Bid, ask, spread, pips, points and ticks](Trading_Foundations_Broker_Mechanics_and_Risk.md#4-bid-ask-spread-points-pips-and-ticks)
4. [Commission, swap, slippage and total cost](Trading_Foundations_Broker_Mechanics_and_Risk.md#5-commission-swap-slippage-and-total-trading-cost)
5. [Position sizing and risk formulas](Trading_Foundations_Broker_Mechanics_and_Risk.md#6-position-sizing-and-risk-formulas)
6. [Broker choice for scalping, intraday and swing](Trading_Foundations_Broker_Mechanics_and_Risk.md#8-choosing-a-broker-for-scalping-intraday-and-swing-trading)
7. [PulseViper implementation boundaries](Trading_Foundations_Broker_Mechanics_and_Risk.md#10-what-this-means-for-pulseviper)

## 5. Testing, evidence and maintenance

- [Testing Guide](Testing_Guide.md)
- [Repository Testing Evidence Map](Repository_Testing_Evidence_Map.md)
- [Research Evidence Index](Research_Evidence_Index.md)
- [Documentation Audit — 2026-12-17](Documentation_Audit_2026-12-17.md)
- [Documentation Maintenance Guide](Documentation_Maintenance_Guide.md)
- [Troubleshooting](Troubleshooting.md)
- [Trading Rules and safety boundaries](Trading_Rules.md)

## 6. Handover and historical records

- [Current Quantum Brain handover](../docs/QUANTUM_BRAIN_CURRENT_HANDOVER.md)
- [Quantum Brain development handover — historical snapshot](../docs/QUANTUM_BRAIN_DEVELOPMENT_HANDOVER.md)
- [Archived README — 2026-10-31](../docs/archive/README_2026-10-31_historical.md)

Historical documents preserve the state and decisions of their dates. They are not automatically current instructions. Check the [Current Development Status](Current_Development_Status.md) before relying on an older note.

## 7. Glossary — quick definitions

| Term | Definition |
|---|---|
| ATR | Average True Range; a measure of price-range magnitude, not direction |
| BOS | Break of Structure; a rule-defined break of a previously identified swing level |
| Causal feature | A feature calculated only from information available at its declared decision time |
| DSR | Deflated Sharpe Ratio; adjusts Sharpe inference for selection across multiple trials |
| EMA | Exponential Moving Average; a recursively weighted moving average |
| ER | Efficiency Ratio; net price displacement divided by total path length |
| FVG | Fair Value Gap; a three-candle price-imbalance heuristic under a specified rule |
| IC | Information Coefficient; correlation between a signal/score and a later outcome |
| MTF | Multi-timeframe; features or context aligned across more than one bar interval |
| PBO | Probability of Backtest Overfitting; a CSCV-based estimate of selection overfit |
| PSR | Probabilistic Sharpe Ratio; probability-style inference relative to a benchmark Sharpe under assumptions |
| RSI | Relative Strength Index; a smoothed ratio of recent upward and downward price changes |
| Spread | Ask price minus bid price |
| Slippage | Difference between a reference/requested price and the actual execution price |
| Tick | A minimum price increment or an individual quote update, depending on context |
| Wilder smoothing | Recursive smoothing using coefficient (1/N), with initialization affecting exact values |

## 8. Reading and interpretation rules

- A formula is not automatically a trading rule.
- An indicator implementation is not proof of predictive power.
- A project heuristic must not be described as verified institutional order flow.
- A test listed in an evidence map is not necessarily a test executed during the documentation audit.
- Educational broker and risk formulas do not imply that the current source code implements live broker-aware sizing or order execution.
- The 331-feature portable/C04/R03 lineage and the E2 140/220 MTF representation are separate contracts.
- Documentation and research progress do not authorize live or demo order execution.
