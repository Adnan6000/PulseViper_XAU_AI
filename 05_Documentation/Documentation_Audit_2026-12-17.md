# PulseViper XAU AI — Documentation Audit

**Audit date:** 2026-12-17  
**Repository:** Adnan6000/PulseViper_XAU_AI  
**Source lineage reviewed:** feature/quantum-brain-v2  
**Latest application-source commit identified:** 84a12d932515c18a4574edcf22710ef11d2ee253 (E2-C)  
**Development-branch HEAD at audit start:** 17e30e921cc8dd7d1be081ac00ee33f3a7af044b  
**Documentation work branch:** docs/scientific-documentation-audit-2026-12-17

## 1. Audit outcome and scope

The recursive Git tree at the audit-start branch head contained 760 tracked files, including 33 tracked Markdown documents, templates and protocols. All 33 Markdown paths were inventoried and reviewed for ownership, chronology, status authority, links, safety boundaries and whether each record should be maintained or preserved. Technical claims in maintained guides were cross-checked against relevant source modules and test definitions.

This was a repository/source review through GitHub file contents. It was not local runtime verification. No pytest, Pyright, MT5, model evaluation, protected holdout workflow, prospective capture or broker execution was run as part of this audit.

### Git chronology correction

The E2-C application-source commit is 84a12d9. The development branch then advanced to 17e30e9 through seven commits whose changed files were documentation only. Therefore 84a12d9 is the latest application-source milestone, but it is not the Git branch HEAD. The README, current status and current handover now distinguish these facts.

The audit itself is isolated on this documentation branch. It is not merged into feature/quantum-brain-v2.

## 2. Current project authority

- E1-F.3-A/B.1/B.2/C and E2-A/B/C are committed in the reviewed source lineage.
- E2-A aligns M1/M5/M15/H1/H4 histories using decision-time, completed-bar and availability-time constraints.
- E2-B defines 28 base features per timeframe × five timeframes = 140 ordered base features.
- E2-C adds 60 pairwise, 12 global and 8 hierarchy features = 80 fusion features; total provisional representation = 220.
- E2-D remains the next read-only feature-quality, redundancy, missing-data, causality, warmup/session, broker-provenance and offline/runtime-parity review.
- E2-E remains gated on E2-D.
- The portable 331-feature/C04/R03 research lineage is separate. Its features, model, datasets, protected partitions, protocols and evidence must not be merged with E2's 140/220 feature representation.
- E2 feature counts and passing tests do not prove predictive skill, profitability, model-training authorization, order-routing capability or live-trading readiness.

## 3. Source and test traceability reviewed

| Topic | Source reviewed | Related test files |
|---|---|---|
| EMA and trend stack | 02_AI/Features/trend_features.py | 04_Testing/integration/test_trend_features.py |
| Candle geometry and patterns | 02_AI/Features/candle_features.py | 04_Testing/integration/test_candle_features.py |
| ATR and volatility | 02_AI/Features/volatility_features.py; 02_AI/Core/market_regime.py; 02_AI/Core/market_structure.py | 04_Testing/integration/test_volatility_features.py |
| RSI, MACD, ROC and momentum | 02_AI/Features/momentum_features.py | 04_Testing/integration/test_momentum_features.py |
| BOS | 02_AI/Core/bos_engine.py | 04_Testing/ai/core/test_bos.py |
| Equal highs/lows and liquidity lifecycle | 02_AI/Core/liquidity_engine.py; 02_AI/Core/liquidity_sweep_engine.py | 04_Testing/integration/test_liquidity_sweep.py |
| Sweep validation | 02_AI/Core/liquidity_sweep_validator.py | 04_Testing/ai/core/test_liquidity_sweep_validator.py |
| Displacement | 02_AI/Core/displacement_engine.py | 04_Testing/integration/test_displacement.py |
| FVG detection/lifecycle/quality | 02_AI/Core/fvg_engine.py; fvg_mitigation_engine.py; fvg_quality_engine.py | test_fvg.py; test_fvg_mitigation.py; test_fvg_quality.py |
| Institutional-style zones | 02_AI/Core/institutional_zones.py | Related core/integration tests |
| Risk arithmetic | 02_AI/Core/risk_engine.py | 04_Testing/ai/core/test_risk_engine.py |
| Broker metadata | 02_AI/MarketIntelligence/broker_metadata_adapter.py | 04_Testing/ai/shadow/test_broker_metadata_adapter.py |
| Hypothetical execution-cost accounting | 02_AI/MarketIntelligence/adaptive_execution_cost.py | 04_Testing/ai/shadow/test_adaptive_execution_cost.py |
| Empirical broker-cost distributions | 02_AI/MarketIntelligence/empirical_cost_intelligence.py | 04_Testing/ai/shadow/test_empirical_cost_intelligence.py |
| Information Coefficient | 02_AI/MarketIntelligence/information_coefficient.py | 04_Testing/ai/shadow/test_information_coefficient.py |
| Sharpe, PSR and DSR | 02_AI/MarketIntelligence/sharpe_research_statistics.py | 04_Testing/ai/shadow/test_sharpe_research_statistics.py |
| CSCV/PBO and purged split planning | 02_AI/MarketIntelligence/overfitting_research.py | 04_Testing/ai/shadow/test_overfitting_research.py |
| E2 causal alignment | 02_AI/MarketIntelligence/multi_timeframe_alignment.py | test_multi_timeframe_alignment.py |
| E2 base feature pipeline | 02_AI/MarketIntelligence/multi_timeframe_features.py | test_multi_timeframe_features.py |
| E2 cross-timeframe fusion | 02_AI/MarketIntelligence/multi_timeframe_fusion.py | test_multi_timeframe_fusion.py |

The paths above establish traceability and validation locations. They do not assert that tests were executed in this audit.

## 4. Material documentation corrections and clarifications

### Broker mechanics versus implementation

The broker guide distinguishes generic execution models (market maker/dealing desk, STP, ECN-style, DMA and hybrid), legal-entity/regulator due diligence, bid/ask, spread, points/pips/ticks, commission, swap, slippage, FX conversion, margin, position sizing, expectancy, drawdown, and broker suitability for scalping, intraday and swing trading. No broker is ranked or endorsed. Brand labels are not treated as proof of execution model or regulation.

### RiskEngine is not a complete broker-aware sizing engine

02_AI/Core/risk_engine.py calculates risk amount and position size using caller-provided value_per_price_unit (default 1.0), stop distance and configured lot-step normalization. It does not retrieve broker specifications, perform FX conversion, include commission/slippage/swap in that sizing formula, or execute orders. Its spread validator accepts None, so callers must independently enforce quote availability. Its fixed $1 risk for $3–$100 balances is legacy code behavior, not a recommendation.

The separate broker metadata, adaptive cost and empirical cost modules are research components. They do not silently make the legacy RiskEngine broker-aware or authorize live execution.

### Indicator initialization and units

- Feature ATR14 and adaptive market-structure ATR use rolling simple means, not Wilder recursive smoothing. market_structure.py allows min_periods=1; market_regime.py requires its configured full ATR period unless a valid supplied ATR is available.
- RSI uses EWM with alpha=1/N, adjust=False and min_periods=N; it does not explicitly seed with an N-period SMA and replaces a zero average-loss denominator with missing. It should be described as Wilder-coefficient smoothing, not guaranteed exact platform Wilder RSI parity.
- LiquidityEngine equal-high/low tolerance is a fixed price distance (default 0.10), not ATR-normalized in that module.
- Market-structure swing confirmation uses the 0.55 ATR reversal threshold by default. 1.50/2.50 ATR values classify swing scale; the legacy 0.80 ATR minimum swing value is not a second confirmation gate in v6.1.
- E2 ATR percentile is inherited from the regime engine; it is a trailing rank, not a fitted predictive model.

### Price-action labels are proxies

BOS, displacement, FVG, equal-high/low liquidity pools, liquidity sweeps and institutional-style supply/demand zones are documented as project operational definitions or heuristics. OHLC patterns do not establish actual resting stops, order-book liquidity, institutional identity or intent.

institutional_zones.py has a causal confirmation-event path and a separate retrospective look-ahead research path. Retrospective izlabel_ outputs must not be described as causal or used in a live-safe chain.

### Statistical research methods

The theory catalogue documents Pearson/Spearman IC, Sharpe, PSR/DSR, CSCV/PBO and purged validation planning, including attribution and assumptions. These are statistical diagnostics and validation methods, not profitability proofs. Complete trial accounting, serial dependence, data leakage, selection bias, costs and prospective evaluation remain material.

## 5. Documentation file inventory and disposition

All 33 tracked Markdown paths at the audit-start tree were inventoried.

| File | Disposition |
|---|---|
| .github/ISSUE_TEMPLATE/bug_report.md | Reviewed; unchanged template |
| .github/ISSUE_TEMPLATE/feature_request.md | Reviewed; unchanged template |
| .github/pull_request_template.md | Reviewed; unchanged template |
| 04_Testing/production_portability/R03_V2_SCIENTIFIC_PROTOCOL.md | Reviewed; frozen protocol preserved unchanged |
| 05_Documentation/Architecture.md | Updated current E2 overlay and dated R03 context |
| 05_Documentation/Current_Development_Status.md | Updated source/branch chronology and 2026-12-17 status |
| 05_Documentation/Developer_Guide.md | Updated current source/lineage authority |
| 05_Documentation/Development_Roadmap.md | Updated E2 authority and labelled older V10.2/migration notes as historical |
| 05_Documentation/Documentation_Maintenance_Guide.md | Updated audit and immutability rules |
| 05_Documentation/Feature_List.md | Clarified separate 331 and E2 140/220 contracts |
| 05_Documentation/Module_List.md | Updated module status and broker/risk boundaries |
| 05_Documentation/Multi_Timeframe_Intelligence.md | Updated snapshot date and source milestone |
| 05_Documentation/Repository_Migration_Execution_Log_v2.md | Reviewed; execution log preserved as historical evidence |
| 05_Documentation/Repository_Migration_Manifest.md | Reviewed; original manifest preserved as historical planning record |
| 05_Documentation/Repository_Migration_Manifest_v2.md | Reviewed; frozen V2 decision manifest preserved |
| 05_Documentation/Repository_Migration_Readiness_v2_current.md | Reviewed; current companion report retained |
| 05_Documentation/Repository_Testing_Evidence_Map.md | Updated to distinguish test inventory from test execution |
| 05_Documentation/Research_Evidence_Index.md | Updated current E1/E2 lineage overlay; frozen evidence unchanged |
| 05_Documentation/Research_Methodology_and_Equations.md | Updated source-backed references and educational boundary |
| 05_Documentation/Testing_Guide.md | Updated verification scope and no-test-run boundary |
| 05_Documentation/Theory_and_Research_Reference.md | Added/expanded source-traceable theories, formulas, attribution and limitations |
| 05_Documentation/Trading_Foundations_Broker_Mechanics_and_Risk.md | Added/expanded broker, spread/pip, costs, sizing, risk and broker-selection guide |
| 05_Documentation/Trading_Rules.md | Clarified RiskEngine and broker-cost research boundary |
| 05_Documentation/Troubleshooting.md | Updated recovery and protected-artifact boundary |
| 05_Documentation/Version_History.md | Updated current lineage/source milestone note |
| CODE_OF_CONDUCT.md | Reviewed; unchanged |
| CONTRIBUTING.md | Reviewed; unchanged |
| README.md | Updated source/branch identity and documentation index |
| SECURITY.md | Reviewed; unchanged |
| docs/QUANTUM_BRAIN_CURRENT_HANDOVER.md | Updated to 2026-12-17 source snapshot |
| docs/QUANTUM_BRAIN_DEVELOPMENT_HANDOVER.md | Labelled as 2026-12-08 historical handover; technical record preserved |
| docs/archive/Current_Development_Status_2026-10-31_historical.md | Reviewed; historical snapshot preserved unchanged |
| docs/archive/README_2026-10-31_historical.md | Historical text preserved; archive-relative links corrected for navigation |

Historical and frozen records are not files to overwrite simply because they are old. They are retained as provenance and must be read with their snapshot dates and current authority links. The archived README received only a wrapper note and relative-link corrections; its historical status claims were not rewritten.

## 6. Maintained documentation updated on this branch

README.md; Architecture.md; Current_Development_Status.md; Developer_Guide.md; Development_Roadmap.md; Documentation_Maintenance_Guide.md; Feature_List.md; Module_List.md; Multi_Timeframe_Intelligence.md; Repository_Testing_Evidence_Map.md; Research_Evidence_Index.md; Research_Methodology_and_Equations.md; Testing_Guide.md; Theory_and_Research_Reference.md; Trading_Foundations_Broker_Mechanics_and_Risk.md; Trading_Rules.md; Troubleshooting.md; Version_History.md; docs/QUANTUM_BRAIN_CURRENT_HANDOVER.md; docs/QUANTUM_BRAIN_DEVELOPMENT_HANDOVER.md.

New file: this audit report.

The root README links the audit, theory catalogue and trading foundations.

## 7. Verification and limitations

Completed:
- Recursive tracked-file inventory and README/documentation path inventory.
- Git commit comparison separating source commit from documentation-only branch advancement.
- Source review of feature, market-structure, liquidity, BOS, displacement, FVG, institutional-zone, risk, E1 statistical and E2 MTF modules listed above.
- Test-path and test-definition inspection for the linked modules.
- Formula/notation inspection and correction of malformed mathematical delimiters in the new theory and trading guides.
- Review of historical/frozen records to determine which must remain unchanged.

Not performed:
- No local checkout or filesystem-wide Markdown linter was run.
- No full pytest or Pyright run.
- No MT5 connection or broker quote/commission/spread verification.
- No protected VALIDATION/TEST access, training, tuning, model evaluation or forward-observation capture.
- No live/demo order execution.
- No profitability, broker ranking or execution-quality claim.

Any broker-specific fee, legal status, account protection, contract size, tick value, spread, swap or execution condition must be checked against the exact contracting legal entity, account and instrument at the time of use.

## 8. Change-safety statement

This branch is documentation-only. No application source code, tests, datasets, frozen models, research evidence, manifests, ledgers, protected protocols or trading logic were intentionally modified. The original feature/quantum-brain-v2 branch was not merged, reset, rebased or force-updated by this audit. The audit branch is left separate for review.
