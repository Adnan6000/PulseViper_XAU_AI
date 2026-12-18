# PulseViper XAU AI

**Documentation snapshot:** 2026-12-18  
**Repository:** [Adnan6000/PulseViper_XAU_AI](https://github.com/Adnan6000/PulseViper_XAU_AI)  
**Project development branch:** `feature/quantum-brain-v2`  
**Latest source-code commit:** `84a12d932515c18a4574edcf22710ef11d2ee253` (E2-C)  
**Development-branch HEAD at documentation audit start:** `17e30e921cc8dd7d1be081ac00ee33f3a7af044b` (documentation-only commits after E2-C)  
**Documentation published to main by this docs-only PR:** `docs/main-readme-sync-2026-12-17`  
**Source-aligned documentation snapshot:** `docs/scientific-documentation-audit-2026-12-17`  
**Main source-code baseline:** older than the active development source; this documentation sync does not merge application commits.

PulseViper XAU AI is a research and engineering project for XAUUSD market intelligence.

> **Start here:** Open the [complete Documentation Index](05_Documentation/INDEX.md) for the clickable table of contents, equation lookup, variable definitions, glossary, architecture, development status, broker mechanics, risk mathematics and testing references.

The repository history includes market-structure tooling, Quantum Brain V3–V10.2, portable feature and C04/R03 research, E1 statistical/evidence infrastructure, and the current E2 causal multi-timeframe pipeline.

> **Operational boundary:** E2-A/B/C are research and shadow-intelligence components. They are not a validated trading strategy or authorization for model training, signal generation, order execution or live trading. Feature count, software tests, statistical diagnostics and historical results do not prove profitability.

## Table of contents

- [Current development state](#current-development-state)
- [E2 architecture](#e2-architecture)
- [E2 base feature families](#e2-base-feature-families)
- [Research methods represented in E1](#research-methods-represented-in-e1)
- [Historical documentation archive](#historical-documentation-archive)
- [Development lineage](#development-lineage)
- [Repository map](#repository-map)
- [Key documentation](#key-documentation)
- [Trading foundations and broker due diligence](#trading-foundations-and-broker-due-diligence)
- [Safety and evidence rules](#safety-and-evidence-rules)
- [Owner-reported working-tree state at baseline](#owner-reported-working-tree-state-at-baseline)
- [Next milestone](#next-milestone)
- [Documentation refresh commits](#documentation-refresh-commits)

## Current development state

**Source snapshot verified for this documentation audit:** 2026-12-17. The E2-C source commit remains the latest source-code change in the development lineage; the branch advanced afterward through documentation-only commits. Do not label the E2-C source commit as the current Git branch HEAD.

| Phase | State |
|---|---|
| E1-F.3-A policy binding | Committed |
| E1-F.3-B.1 statistical evidence contract | Committed |
| E1-F.3-B.2 ledger-bound statistical recomputation | Committed |
| E1-F.3-C research acceptance engine | Committed |
| E2-A causal MTF alignment | Committed |
| E2-B normalized 140-feature MTF engine | Committed |
| E2-C cross-timeframe fusion | Latest application-source milestone; branch later advanced through documentation-only commits |
| E2-D feature quality, redundancy and causal-governance review | Next |
| E2-E immutable feature contract | Planned, gated on E2-D |

Latest commits:
- E2-A `07d8936cac84344c38d3cce62b1f2205403b4ff2`
- E2-B `3bce4bfe5c8ace411e4e16095c03119a9991a184`
- E2-C `84a12d932515c18a4574edcf22710ef11d2ee253`

## E2 architecture

- **E2-A:** causal alignment of M1, M5, M15, H1 and H4 completed-bar histories using decision and availability timestamps.
- **E2-B:** 28 features per timeframe × 5 timeframes = 140 ordered base features.
- **E2-C:** 10 timeframe pairs × 6 pairwise features = 60; plus 12 global and 8 hierarchy features. Total: 140 + 80 = 220 provisional features.

The 331-feature portable/C04/R03 contract is a separate lineage and must not be merged with E2's 140/220 representation.

## E2 base feature families

- Returns/momentum: `return_1`, `return_5`, `return_10`, `return_20`, `momentum_acceleration`.
- EMA: `ema20_distance`, `ema50_distance`, `ema20_slope`, `ema50_slope`, `ema20_50_gap`.
- Volatility: `atr_relative`, `return_std20`, `range_atr`, `atr_percentile`.
- Range: `range_position20`, `distance_high20`, `distance_low20`, `range_width20`.
- Candle geometry: `signed_body_ratio`, `upper_wick_ratio`, `lower_wick_ratio`, `close_location`.
- Regime: `trend_efficiency`, `directional_move_atr`, `trend_strength`, `regime_trend_direction`, `regime_volatility_level`, `regime_ready`.

## Research methods represented in E1

Information Coefficient (Pearson and Spearman Rank IC), per-period Sharpe, Probabilistic Sharpe Ratio (PSR), Deflated Sharpe Ratio (DSR), CSCV/PBO, purged chronological validation planning, causal outcomes at 60/300/900 seconds, broker-bound spread/commission/slippage/swap research, immutable protocols, persistent trial ledger, statistical evidence contracts and research acceptance binding.

See [Research Methodology and Equations](05_Documentation/Research_Methodology_and_Equations.md) for formulas and assumptions. These methods are diagnostics and governance mechanisms, not proof of strategy edge.

## Historical documentation archive

The pre-refresh README and October 31, 2026 status snapshot are preserved as historical records in [`docs/archive/`](docs/archive/README_2026-10-31_historical.md) and [`Current_Development_Status_2026-10-31_historical.md`](docs/archive/Current_Development_Status_2026-10-31_historical.md). Archive-relative navigation links were corrected; the dated historical claims remain unchanged. These files are historical records, not current status authorities.

## Development lineage

1. Original V1 market reasoning and audit foundation.
2. Quantum Brain V3–V10.2: candidate learning, walk-forward research, confidence/WAIT logic, diagnostics, shadow logging and Volume Memory.
3. Portable 331-feature / C04 / R03 research with separate dataset, feature, target, model, holdout and prospective-evidence records.
4. E1 causal outcomes, broker-cost research, regime intelligence and statistical/evidence governance.
5. E2 causal alignment, normalized base features and cross-timeframe fusion.

Historical handovers and frozen protocols are retained as historical records. The current consolidated handover is [QUANTUM_BRAIN_CURRENT_HANDOVER.md](docs/QUANTUM_BRAIN_CURRENT_HANDOVER.md).

## Repository map

| Path | Purpose |
|---|---|
| `01_Data/` | Data and memory artifacts under lifecycle/provenance controls |
| `02_AI/Core/` | Core market-structure, liquidity, pattern, regime and feature logic |
| `02_AI/MarketIntelligence/` | Research, causal intelligence and E1/E2 engines |
| `04_Testing/` | Unit, integration, shadow, portability and evidence tests |
| `05_Documentation/` | Architecture, contracts, evidence maps and developer guides |
| `docs/` | Developer handovers |

## Key documentation

- [Documentation Index — full contents, equations and glossary](05_Documentation/INDEX.md)
- [Current Development Status](05_Documentation/Current_Development_Status.md)
- [Documentation Audit — 2026-12-17](05_Documentation/Documentation_Audit_2026-12-17.md)
- [Development Roadmap](05_Documentation/Development_Roadmap.md)
- [Architecture](05_Documentation/Architecture.md)
- [Developer Guide](05_Documentation/Developer_Guide.md)
- [Feature List](05_Documentation/Feature_List.md)
- [Module List](05_Documentation/Module_List.md)
- [Research Evidence Index](05_Documentation/Research_Evidence_Index.md)
- [Testing Guide](05_Documentation/Testing_Guide.md)
- [Trading Rules](05_Documentation/Trading_Rules.md)
- [Version History](05_Documentation/Version_History.md)
- [Multi-Timeframe Intelligence](05_Documentation/Multi_Timeframe_Intelligence.md)
- [Research Methodology and Equations](05_Documentation/Research_Methodology_and_Equations.md)
- [Theory and Research Reference](05_Documentation/Theory_and_Research_Reference.md)
- [Trading Foundations, Broker Mechanics and Risk](05_Documentation/Trading_Foundations_Broker_Mechanics_and_Risk.md)

## Trading foundations and broker due diligence

The theory reference maps implemented indicators and research methods to their equations, source modules, attribution, rationale and limitations. The trading reference explains broker execution models, legal-entity/regulatory checks, bid/ask spread, points/pips/ticks, commission, swap, slippage, position sizing, risk limits, leverage/margin and broker-selection criteria for scalping, intraday and swing approaches. It is educational material, not a broker endorsement. Exact symbol specifications and account terms must be verified with the contracting broker entity. See [Trading Foundations, Broker Mechanics and Risk](05_Documentation/Trading_Foundations_Broker_Mechanics_and_Risk.md).

## Safety and evidence rules

- Only use information available before the declared decision timestamp.
- Completed-bar status and availability time both matter.
- Missing, stale, invalid or non-finite inputs remain explicit; never silently replace unknown values with zero.
- Preserve broker/feed identity and research-context fingerprints.
- Do not read, rerun, tune against or refit using protected VALIDATION/TEST partitions except under the exact frozen authorization protocol.
- Preserve frozen protocols, manifests, ledgers, model artifacts and verdicts.
- Software correctness and statistical diagnostics are not profitability evidence.

## Owner-reported working-tree state at baseline

The owner reported no staged changes and three unrelated local entries: one modified production-portability test, plus untracked `01_Data/VolumeMemory/` and `04_Testing/production_portability/reports/`. These are outside this documentation update and must be preserved.

## Next milestone

E2-D is a read-only review of feature semantics, redundancy, missing-data propagation, causal availability, warmup/session continuity, broker provenance, fingerprint coverage and offline/runtime parity. Do not invent thresholds or freeze E2-E until that review is complete.

## Documentation refresh commits

The source-code baseline was `84a12d932515c18a4574edcf22710ef11d2ee253`. Documentation-only commits after that baseline include `7490f21d81c6856c5f6ff46bc8451a254b7a3bb9`, `dab06e1f0d400d2204a7637b40b9699d978d67a8`, `abf568d31375bee76b05eb93c5cdcb40ee40d9ba`, `bd2976d1126c673075aa350411d465f21d9d9801`, `5aae4980adc5e4691db14ac43f363d858aac0c60`, and `055e4719d816fe76790e1ca5ccb3ef548bd886ea`. The remote branch has advanced beyond the owner-reported local source baseline. No application source, tests, protected data or model artifacts were changed by these documentation commits.
