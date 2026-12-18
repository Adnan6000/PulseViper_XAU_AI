# PulseViper XAU AI — Module Reference & Developer Map

> **Source snapshot — 2026-12-17:** Module descriptions must be read with the current phase boundary: E2-A/B/C are research/shadow-intelligence components, E2-D remains pending, and the portable 331-feature/C04/R03 lane is separate. Broker-cost research modules do not turn the legacy RiskEngine into a broker-aware execution service. See [Current Development Status](Current_Development_Status.md), [Theory and Research Reference](Theory_and_Research_Reference.md), and [Trading Foundations](Trading_Foundations_Broker_Mechanics_and_Risk.md).

> **Current module-map overlay — 2026-12-10:** Add these active research modules to the historical inventory: `02_AI/MarketIntelligence/research_policy_binding.py`, `statistical_evidence_contract.py`, `statistical_recomputation_engine.py`, `research_acceptance_engine.py`, `multi_timeframe_alignment.py`, `multi_timeframe_features.py`, and `multi_timeframe_fusion.py`. E2 shadow tests are under `04_Testing/ai/shadow/test_multi_timeframe_*.py`; E1-F shadow tests cover policy binding, statistical evidence contracts, recomputation and research acceptance. See [Multi-Timeframe Intelligence](Multi_Timeframe_Intelligence.md) and [Research Evidence Index](Research_Evidence_Index.md).


## 1. Purpose

This document is a practical map of important PulseViper modules.

It answers four questions for a new developer:

1. What does this module do?
2. What goes into it?
3. What comes out of it?
4. Is it safe to modify?

The repository contains both production/runtime modules and research/testing modules.

Do not assume that a file under `04_Testing/` is unimportant.

Many scientific contracts and evidence generators intentionally live there.

---

# 2. Module Safety Levels

Each module in this guide is conceptually classified as one of the following.

## GREEN — Safe research/documentation area

Usually safe for isolated development with focused tests.

Examples:

```text
report generators
documentation
synthetic tests
research inspectors
```

---

## YELLOW — Contract-sensitive

Changes may invalidate research artifacts.

Examples:

```text
feature projection
dataset loader
target normalization
model evaluator
```

A change requires careful contract review.

---

## RED — Protected runtime area

Do not change without a dedicated authorized task.

Examples:

```text
RiskEngine
trade_ready
execution
position sizing
account protection
```

---

# 3. `02_AI/Core/market_structure.py`

**Area:** Core market analysis
**Safety:** YELLOW

## Responsibility

Analyzes market structure.

Typical outputs may include:

```text
swing highs
swing lows
BOS
CHoCH
trend
internal/external legs
```

## Input

Conceptually:

```text
OHLC / market DataFrame
```

Example:

```text
timestamp
open
high
low
close
volume
```

## Output

Structured market-state information.

Example:

```text
trend = bullish
bos = true
choch = false
```

## Used by

Potentially:

```text
feature generation
liquidity analysis
confidence/context systems
```

## Student guidance

Good first task:

```text
read its tests
trace one DataFrame through the engine
document output columns
```

Avoid changing structural definitions without understanding downstream feature impact.

---

# 4. `02_AI/Core/liquidity_engine.py`

**Area:** Core market analysis
**Safety:** YELLOW

## Responsibility

Detects liquidity-related structures.

Typical concepts:

```text
EQH
EQL
buy-side sweeps
sell-side sweeps
inducement
liquidity pools
```

## Input

Conceptually:

```text
market DataFrame
+
market structure context
```

## Output

Liquidity flags and measurements.

## Example

```text
equal_high_detected = true
high_swept = true
close_back_below = true

→ possible buy-side liquidity sweep
```

## Modification risk

Changing sweep definitions may alter downstream model features.

Treat such a change as feature-semantic research.

---

# 5. `02_AI/Core/pattern_engine.py`

**Area:** Core analysis
**Safety:** YELLOW

## Responsibility

Detects pattern/regime behavior such as:

```text
compression
expansion
rectangles
breakouts
fake breakouts
```

## Input

```text
price data
+
volatility context
```

## Output

Pattern states/scores.

## Example

```text
range_width ↓
ATR ↓
candle_size ↓

→ compression = true
```

---

# 6. `02_AI/Core/institutional_zones.py`

**Area:** Core analysis
**Safety:** YELLOW

## Responsibility

Institutional-style price-zone analysis.

Typical concepts:

```text
order blocks
fair value gaps
imbalances
zones
```

## Important rule

Output is context/features.

It should not independently bypass the main trading permission/risk system.

---

# 7. `02_AI/Core/market_regime.py`

**Area:** Market-state classification
**Safety:** YELLOW

## Responsibility

Describes current market environment.

Possible outputs:

```text
trend
range
high volatility
low volatility
expansion
compression
```

## Why it matters

A model or trading rule can behave differently in different regimes.

Forward shadow testing should later compare performance by regime.

---

# 8. `02_AI/Core/feature_generator.py`

**Area:** Feature generation
**Safety:** YELLOW / HIGH CONTRACT SENSITIVITY

## Responsibility

Combines market-analysis outputs into machine-readable features.

Conceptual flow:

```text
Structure ──────┐
Liquidity ──────┤
Patterns ───────┤
Zones ──────────┤
Regime ─────────┼──→ Feature Generator
MTF Context ────┘
```

## Output

Feature values used by downstream AI/research pipelines.

## Important warning

Changing feature meaning may require:

```text
new feature contract
new dataset
new model lineage
```

Do not modify a frozen feature while continuing to claim the old fingerprint.

---

# 8.1 `02_AI/Features/portable_feature_contract.py`

**Area:** Feature contract authority
**Safety:** YELLOW / FROZEN CONTRACT SENSITIVITY

## Responsibility

Defines the authoritative 331-feature schema required by frozen models (C04 winner):
- `FROZEN_FEATURE_COLUMNS`: 331 exactly ordered feature column names.
- `EXPECTED_FEATURE_COLUMNS_SHA256`: `65637cc25cf36b52cbfb3eaed9df51fdb66a0ad8c5bd618a25733454935f6cd2`.
- Canonical research identity: `XAUUSD`.
- Broker-specific Gold symbols are resolved dynamically at the broker/instrument-context boundary (examples include `XAUUSD`, `XAUUSDm`, `XAUUSDb`).
- `D1_SESSION_BOUNDARY_UTC`: `"00:00:00"`.
- `PortableFeatureContract`: Typed validation functions enforcing exact count, order, finite values, and validated instrument context.

---

# 8.2 `02_AI/Features/portable_feature_pipeline.py`

**Area:** Production feature generation
**Safety:** YELLOW / PRODUCTION PORTABILITY

## Responsibility

Generates the exact 331-feature matrix from broker multi-timeframe OHLC data:
- Reconstructs canonical D1 from H1 data aligned to 00:00:00 UTC (matching native broker D1 with zero mismatch).
- Computes 43 technical features across 6 timeframes (M5, M15, M30, H1, H4, D1).
- Generates 1 retained M5 tick volume feature (`m5_tick_volume_ratio20`).
- Generates 63 domain features (structure, liquidity, patterns, institutional zones, regimes) across MTFs.
- Generates 5 age features and 4 UTC cyclical time features (`sin_hour_utc`, `cos_hour_utc`, `sin_dow_utc`, `cos_dow_utc`).
- Enforces strict no-future-leakage causal alignment (`available_time` with backward `merge_asof`).
- Fails closed via `PortableFeatureGenerationError` on invalid inputs, missing history, non-monotonic timestamps, or unknown symbols.

---

# 8.3 `02_AI/Models/frozen_c04_inference_adapter.py`

**Area:** Model inference adapter
**Safety:** YELLOW / FROZEN MODEL CONSUMER

## Responsibility

Production offline inference adapter for the frozen C04 ExtraTrees model (`xauusd_portable_331_c04_full_train_model.joblib`):
- Verifies model SHA256 (`48a1d70de37b4dfa5f37d5788bbb070a73710a64260243db436f6ffd00893769`), class (`ExtraTreesClassifier`), `n_features_in_ == 331`, and `classes_ == [-1, 0, 1]`.
- Validates input features against the exact Gate 13 331-feature schema (names, count, order).
- Enforces strict fail-closed rejection of non-finite values (NaN, +inf, -inf) and non-numeric dtypes.
- Calls read-only `predict_proba` and verifies output shapes and finite unit-interval distributions.
- Applies the frozen decision rule: `classes_[np.argmax(probabilities, axis=1)]`.
- Emits typed immutable result containers (`FrozenC04InferenceBatch`, `FrozenC04InferenceRow`).
- Enforces `live_authorized = False` and `shadow_authorized = False` with zero trading runtime side effects.

---

# 8.4 `02_AI/Models/frozen_c04_shadow_observer.py`

**Area:** Forward shadow observation infrastructure (Gate 15A)
**Safety:** YELLOW / OBSERVATION ONLY / NO TRADING WRITE

## Responsibility

Production-side observation infrastructure for future unseen-regime forward shadow validation:
- Consumes validated Gate 13 features and Gate 14 inference adapter.
- Emits typed immutable `FrozenC04ObservationRecord` containers.
- Implements decoupled `logical_observation_id` (decision point) vs `semantic_record_fingerprint` (observation content).
- Implements `FrozenC04ObservationLedger` providing locked durable append (`msvcrt`/`fcntl`) with fail-closed corruption detection (`CorruptedLedgerError`).
- Rejects conflicting observations for the same logical ID (`ConflictingObservationError`).
- Strictly enforces machine-readable frozen research boundary (`2026-08-14T20:55:00Z`) and activation authority (`2026-09-06T13:20:00Z`).
- Enforces provenance-based forward eligibility (`HISTORICAL_ENGINEERING`, `SYNTHETIC_ENGINEERING`, `TRUE_FORWARD_OBSERVATION`).
- Rejects `TRUE_FORWARD_OBSERVATION` attempts without a valid, non-synthetic `ForwardAcquisitionAttestation` (`TrueForwardAcquisitionNotAuthorizedError`).
- Marks outcome horizon contract `BLOCKED_NOT_PREDEFINED`.
- Enforces `live_authorized = False`, `execution_authorized = False`, `forward_performance_evaluated = False`.
- Zero dependencies on `RiskEngine`, `trade_ready`, or broker write APIs.

---

# 8.5 `02_AI/Adapters/mt5_read_only_forward_acquisition_adapter.py`

**Area:** Read-only forward market data acquisition authority (Gate 15B-A v2.1.0)
**Safety:** YELLOW / READ-ONLY MARKET DATA / ZERO TRADING WRITE

## Responsibility

Production-safe, provably isolated, read-only MetaTrader 5 market data acquisition adapter:
- Wraps MT5 session in `MT5ReadOnlyCapabilityFacade`, exposing strictly whitelisted read-only methods (`symbols_get`, `symbol_info`, `symbol_info_tick`, `copy_rates_from_pos`).
- Raises `PermissionError` on any attempt to invoke mutating broker/order methods (`order_send`, `positions_get`, etc.).
- Enforces `start_pos >= 1` in rate requests to strictly exclude forming/incomplete candles.
- Supports `AUTO`, `UNIX_UTC`, and `NY_CLOSE_SERVER_WALL_CLOCK` timestamp interpretation with dynamic per-row historical DST normalization (no fixed broker offset assumption).
- Acquires complete multi-timeframe OHLCV bars (`M5`, `M15`, `M30`, `H1`, `H4`, `D1`) required by Gate 13.
- Computes deterministic lowercase 64-hex SHA256 snapshot fingerprint (`source_snapshot_id`).
- Produces tamper-evident `ForwardAcquisitionAttestation` and `ForwardMarketSnapshot`.
- Strictly marks synthetic/mock data to prevent unauthorized true-forward escalation.
- Enforces frozen research boundary (`2026-08-14T20:55:00Z`) and Gate 15A activation authority (`2026-09-06T13:20:00Z`).
- Zero dependencies on `RiskEngine`, `trade_ready`, or execution order routing.

---

# 8.6 `02_AI/Models/frozen_c04_forward_outcome_contract.py`

**Area:** Frozen forward outcome contract authority (Gate 15C)
**Safety:** YELLOW / SPECIFICATION ONLY / ZERO RUNTIME MUTATION

## Responsibility

Pure declarative outcome specification for the frozen C04 model target:
- Freezes contract version: `FROZEN_C04_FORWARD_OUTCOME_CONTRACT_V1`.
- Fingerprint SHA256: `01fe52a2f068fcc8fb2fc5b89dd7e19dc974fc2d967cfb791e75c3415804ce87`.
- Target contract: `CLEAN_DIRECTIONAL_EXCURSION_V2`.
- Base timeframe: `M5`.
- Horizon: `12 completed M5 rows` (row-based, not wall-clock).
- Profit threshold: `1.25 ATR`.
- Maximum adverse excursion (MAE): `0.75 ATR`.
- Classes: SHORT = -1, NO_TRADE = 0, LONG = 1.
- Directional excursion rules (not barrier-first logic).
- Zero market data access, zero outcome calculation, zero performance evaluation, zero trading.

---

# 8.7 `02_AI/Models/frozen_c04_forward_outcome_eligibility.py`

**Area:** Prospective forward outcome eligibility authority (Gate 15D-A)
**Safety:** YELLOW / ELIGIBILITY AUDIT ONLY / ZERO RUNTIME MUTATION

## Responsibility

Prospective eligibility gate for formal forward performance evaluation:
- Freezes eligibility version: `FROZEN_C04_FORWARD_OUTCOME_ELIGIBILITY_V1`.
- Gate 15C activation cutoff: `2026-09-28T11:16:59Z`.
- Policy: Observations recorded at or before activation are classified `PRE_CONTRACT_AUDIT_ONLY`; retained for pipeline audit but permanently excluded from formal forward performance.
- Prospective rule: `decision_time > 2026-09-28T11:16:59Z`.
- Validates model SHA256, feature contract SHA256, and canonical instrument (`XAUUSD`).
- Enforces that timestamp eligibility alone does not constitute formal scoreability (a valid prospective anchor is also mandatory).

---

# 8.8 `02_AI/Models/frozen_c04_forward_outcome_anchor.py`

**Area:** Prospective forward outcome anchor authority (Gate 15D-C-B2A)
**Safety:** YELLOW / ANCHOR STORAGE ONLY / ZERO TRADING WRITE

## Responsibility

Prospective reference value capture from the same acquisition snapshot:
- Freezes anchor version: `FROZEN_C04_FORWARD_OUTCOME_ANCHOR_V1`.
- Freezes anchor ledger version: `FROZEN_C04_FORWARD_OUTCOME_ANCHOR_LEDGER_V1`.
- Capture policy: `SAME_ACQUISITION_SNAPSHOT_NO_FUTURE_M5_ROWS`.
- Enforces `FORMAL_MATURATION_REQUIRES_ANCHOR = true`.
- Freezes decision-bar open time (`decision_time - 5m`), exact decision M5 close, and exact decision M5 ATR14 before future outcome exposure.
- Implements `FrozenC04ForwardOutcomeAnchorLedger` providing locked durable append (`msvcrt`/`fcntl`) with byte-0 seek alignment, flush, and fsync into `01_Data/Shadow/xauusd_frozen_c04_forward_outcome_anchors.jsonl`.
- Enforces orphan anchor retention rule (never delete, rewrite, or truncate anchor ledger).

---

# 8.9 `02_AI/Models/frozen_c04_forward_outcome_maturer.py`

**Area:** Anchor-required forward outcome maturation authority (Gate 15D-C-B2B)
**Safety:** YELLOW / OFFLINE MATURATION ONLY / ZERO LIVE TRADING

## Responsibility

Anchor-required prospective forward outcome maturation:
- Freezes maturation version: `FROZEN_C04_FORWARD_OUTCOME_MATURER_V2`.
- Supersedes `FROZEN_C04_FORWARD_OUTCOME_MATURER_V1_1` (which established `decision_bar_open = decision_time - 5m` but retrospectively reconstructed entry close and ATR14).
- Entry reference policy: `PROSPECTIVE_ANCHOR_DECISION_M5_CLOSE`.
- ATR reference policy: `PROSPECTIVE_ANCHOR_DECISION_M5_ATR14`.
- Enforces `POST_HOC_ENTRY_AND_ATR_RECONSTRUCTION_FORBIDDEN`.
- Later completed M5 frame is used strictly to locate the decision row and collect the NEXT 12 completed M5 rows.
- Links output outcomes to source observation fingerprint, source anchor fingerprint, and source anchor version.

---

# 8.10 `02_AI/Models/frozen_c04_forward_outcome_ledger.py`

**Area:** Anchor-required forward outcome ledger authority (Gate 15D-C-B2C)
**Safety:** YELLOW / DURABLE OUTCOME STORAGE / ZERO TRADING WRITE

## Responsibility

Append-only storage authority for matured prospective outcomes:
- Freezes ledger version: `FROZEN_C04_FORWARD_OUTCOME_LEDGER_V2`.
- Supersedes `FROZEN_C04_FORWARD_OUTCOME_LEDGER_V1_1`.
- Accepts only outcomes produced by `FROZEN_C04_FORWARD_OUTCOME_MATURER_V2`.
- Persists source observation fingerprint, source anchor fingerprint, source anchor version, anchor entry reference, anchor ATR reference, and reconstruction-forbidden policy.
- Implements `FrozenC04ForwardOutcomeLedger` with locked append, flush, and fsync into `01_Data/Shadow/xauusd_frozen_c04_forward_outcomes.jsonl`.
- Rejects conflicting outcomes fail-closed; detects corruption fail-closed.

---

# 9. `02_AI/Core/confidence_engine.py`

**Area:** Trading context / decision support
**Safety:** RED/YELLOW depending on use

## Responsibility

Combines engine-level confidence or confluence information.

Potential output:

```text
combined confidence
directional confidence
engine agreement
```

## Important distinction

The frozen C04 model uses its own probability output.

Do not silently mix model probabilities with legacy confidence thresholds and claim it is the same ML experiment.

Such an integration requires an explicit shadow/inference contract.

---

# 10. `02_AI/Core/risk_engine.py`

**Area:** Risk management
**Safety:** RED — PROTECTED

## Responsibility

Risk-related trading controls.

Possible responsibilities include:

```text
position sizing
risk percentage
exposure checks
SL/TP risk
account protection
trade permission
```

## Modification rule

Do not modify RiskEngine to improve ML research metrics.

Model research and risk management must remain separate.

## Student guidance

Read-only study is encouraged.

Modification should happen only under an explicitly scoped runtime/risk task.

---

# 11. `market_dna.py`

**Area:** Candle / pattern analysis
**Safety:** YELLOW

The existing module documentation identifies a candle-DNA style engine.

Typical responsibility:

```text
single/multi-candle attributes
manipulation
impulse
trap
expansion
exhaustion
```

## Input

Single-candle or multi-candle vectors.

## Output

Candle personality/context encodings.

## Development rule

If outputs are consumed by model features, semantic changes require feature-contract review.

---

# 12. `db_archiver.py`

**Area:** Persistence / database
**Safety:** YELLOW

Existing project documentation describes a market database archiver.

Typical responsibility:

```text
market bars
calculated features
        ↓
SQLite persistence
```

Historical database path documented by the project:

```text
01_Data/pulseviper_market.db
```

## Developer warning

Do not overwrite immutable research evidence simply because database or archival logic changes.

Research datasets should be explicitly versioned/fingerprinted.

---

# 13. `02_AI/Dataset/portable_331_training_input_loader.py`

**Area:** Portable research dataset
**Safety:** YELLOW — FROZEN-CONTRACT SENSITIVE

This is one of the most important current research modules.

## Main class

```text
Portable331TrainingInputLoader
```

## Responsibilities

Includes:

```text
exact artifact discovery
manifest validation
feature-column validation
split validation
numeric conversion
target normalization
TRAIN feature loading
TRAIN target loading
supervised TRAIN batch creation
```

## Important methods

Current known methods include:

```text
inspect_contract()
load_train_features()
load_train_targets()
load_train_supervised()
```

Internal helpers include concepts such as:

```text
_discover_exact_artifact()
_validate_manifest()
_validate_split_structure()
_numeric_matrix()
_normalize_target_class_array()
_normalize_target_tradeable_array()
```

## Holdout methods

The original public accessors:

```text
load_validation_features()
load_validation_targets()
load_test_features()
load_test_targets()
```

were intentionally fail-closed during research.

Do not casually reopen them.

---

# 14. Portable TRAIN Batch Contract

The supervised TRAIN batch conceptually contains:

```text
dataset identity
manifest identity
feature columns
feature fingerprint
decision_time
X
target_class
target_tradeable
row count
```

Expected current dimensions:

```text
X.shape = (69966, 331)
```

---

# 15. `04_Testing/research/portable_331/train/evaluate_xauusd_portable_331_train_model_candidates.py`

**Area:** ML research
**Safety:** YELLOW — SCIENTIFIC CONTRACT

## Responsibility

Evaluates the six frozen model candidates using the frozen TRAIN-only walk-forward protocol.

## Does

```text
candidate construction
fold-level model fitting
probability prediction
15-metric calculation
eligibility checks
lexicographic selection
```

## Does not

```text
read TEST
read portable VALIDATION
write live orders
change RiskEngine
```

## Important prediction classes

```text
[-1, 0, 1]
```

---

# 16. Evaluator Metric Contract

Required fold metrics:

```text
balanced_accuracy_3class
macro_f1_3class
directional_macro_f1_short_long

short_precision
short_recall
short_f1

no_trade_precision
no_trade_recall
no_trade_f1

long_precision
long_recall
long_f1

log_loss_3class
multiclass_brier
predicted_trade_coverage
```

A developer adding metrics should determine whether they are:

```text
report-only
```

or:

```text
selection-driving
```

before results are observed.

---

# 17. `04_Testing/research/portable_331/train/run_xauusd_portable_331_candidate_evaluator_integration.py`

**Area:** Integration verification
**Safety:** GREEN/YELLOW

## Responsibility

Verifies that the candidate evaluator and real TRAIN supervised batch integrate correctly.

This type of runner confirms plumbing without necessarily performing the final candidate search.

## Student lesson

Integration tests answer:

> Do two real modules agree on their contracts?

This differs from a unit test.

---

# 18. `04_Testing/research/portable_331/train/run_xauusd_portable_331_train_candidate_walk_forward_evaluation.py`

**Area:** Real TRAIN research
**Safety:** YELLOW / FROZEN EVIDENCE

## Responsibility

Executes the frozen six-candidate, four-fold TRAIN-only evaluation.

## Scientific boundary

It was allowed to use:

```text
TRAIN
```

and forbidden to use:

```text
portable VALIDATION
TEST
```

## Result

Winner:

```text
C04_FLAT_EXTRA_TREES_CONSTRAINED
```

---

# 19. `04_Testing/research/portable_331/train/freeze_xauusd_portable_331_train_internal_winner.py`

**Area:** Research decision freeze
**Safety:** GREEN/YELLOW

## Responsibility

Freezes the TRAIN-internal winner after the walk-forward result.

## Important concept

This script should not:

```text
retrain models
invent new candidates
read VALIDATION
read TEST
```

It turns a research decision into immutable provenance.

---

# 20. `04_Testing/research/portable_331/train/fit_xauusd_portable_331_c04_full_train_model.py`

**Area:** Model fitting
**Safety:** YELLOW — FROZEN MODEL

## Responsibility

Fits the exact frozen C04 winner on all:

```text
69,966 TRAIN rows
```

using:

```text
331 features
```

## Output

```text
xauusd_portable_331_c04_full_train_model.joblib
```

## Current artifact SHA256

```text
48a1d70de37b4dfa5f37d5788bbb070a73710a64260243db436f6ffd00893769
```

## Modification warning

Changing C04 configuration requires a new experiment.

Do not overwrite this artifact with a modified model.

---

# 21. `04_Testing/research/portable_331/train/verify_xauusd_portable_331_c04_full_train_model_artifact.py`

**Area:** Artifact provenance
**Safety:** GREEN/YELLOW

## Responsibility

Confirms that the frozen `.joblib` artifact matches expected research provenance.

Checks include:

```text
artifact SHA
class order
feature count
model parameters
tree count
winner identity
parent fingerprints
```

## Student lesson

A serialized model is not sufficient evidence by itself.

Its provenance matters.

---

# 22. `04_Testing/design_xauusd_portable_331_one_time_validation_protocol.py`

**Area:** Holdout governance
**Safety:** YELLOW — FROZEN DECISION CONTRACT

## Responsibility

Defines VALIDATION acceptance rules before VALIDATION results are read.

Frozen hard requirements include:

```text
directional F1 floor
balanced accuracy floor
macro-F1 floor
SHORT recall > 0
LONG recall > 0
trade coverage range
all required metrics finite
all target classes present
```

## Why this module exists

Without it a researcher could inspect validation and then invent a convenient pass/fail rule.

---

# 23. `04_Testing/xauusd_portable_331_one_time_validation_core.py`

**Area:** Protected holdout infrastructure
**Safety:** YELLOW

## Responsibilities

```text
protocol validation
ValidationBatch validation
model inference validation
metric computation
acceptance gate
persistent access ledger
one-time consumption policy
```

## Important class

```text
ValidationAccessLedger
```

## Ledger principle

The ledger must exist before the first protected value read.

---

# 24. `ValidationAccessLedger`

Conceptual states:

```text
RESERVED_BEFORE_READ
READ_INITIATED_CONSUMED_BOUNDARY
VALIDATION_VALUES_LOADED
VALIDATION_COMPLETE_ACCEPTED
VALIDATION_COMPLETE_REJECTED
PRE_READ_TECHNICAL_FAILURE
CONSUMED_TECHNICAL_FAILURE
```

## Critical rule

```text
POST-READ FAILURE
        ↓
HOLDOUT CONSUMED
```

Do not rerun automatically.

---

# 25. `04_Testing/xauusd_portable_331_authorized_validation_source.py`

**Area:** Bounded validation data access
**Safety:** YELLOW / PROTECTED DATA

## Responsibility

Loads exactly the VALIDATION block without loading TEST feature/target values.

## Architecture

```text
Frozen dataset
    ↓
Read dataset_split structure
    ↓
Locate TRAIN / VALIDATION / TEST blocks
    ↓
Bounded VALIDATION read
    ↓
Stop before TEST values
```

## Reuses

Existing portable loader helpers for:

```text
manifest
features
numeric conversion
target normalization
```

## Important rule

The original loader's public holdout accessors remain unchanged.

---

# 26. `04_Testing/run_xauusd_portable_331_one_time_validation.py`

**Area:** One-time holdout runner
**Safety:** RED/YELLOW — CONSUMABLE SCIENTIFIC ASSET

## Responsibility

Controls:

```text
dry preflight
provenance checks
preflight fingerprint
ledger state
explicit one-time execution
result generation
```

## Default behavior

Dry preflight only.

## Real execution requires explicit authorization flag and exact preflight fingerprint.

This reduces accidental holdout consumption.

---

# 27. Current VALIDATION Runner Result

Current validation status:

```text
ONE_TIME_VALIDATION_ACCEPTED
```

Result fingerprint:

```text
ea8b482e60f854f58e27f3be387b7bb82f0c16a6cf1a99555b12643aeeca5fa1
```

VALIDATION is now consumed.

Do not execute the runner again for performance-driven reasons.

---

# 28. `04_Testing/freeze_xauusd_portable_331_one_time_validation_result.py`

**Area:** Evidence freeze
**Safety:** GREEN/YELLOW

## Responsibility

Binds together:

```text
preflight fingerprint
validation result fingerprint
validation ledger
model artifact
feature fingerprint
acceptance result
```

## Current freeze fingerprint

```text
521a97b41a86231b049cc65aebfd85ffc7c83ae7141134d6ae1158d112b1468c
```

## Current authorization

```text
TEST runner implementation = authorized next

R03 sealed TEST = SEALED_TEST_CONFIRMED
TEST rerun = not authorized

R03 prospective capture = blocked at timestamp proof
shadow = false
live = false
```

---

# 29. Test Files

Most important research modules should have focused tests.

Naming pattern:

```text
module.py
test_module.py
```

Examples:

```text
evaluate_xauusd_portable_331_train_model_candidates.py
test_evaluate_xauusd_portable_331_train_model_candidates.py
```

and:

```text
freeze_xauusd_portable_331_one_time_validation_result.py
test_freeze_xauusd_portable_331_one_time_validation_result.py
```

---

# 30. What Unit Tests Should Check

Examples:

```text
contract validation
tamper detection
shape validation
class order
probability sums
metric ordering
eligibility rules
ledger states
failure boundaries
```

Unit tests should prefer synthetic data when protected real data is unnecessary.

---

# 31. What Integration Tests Should Check

Examples:

```text
real module imports
loader/evaluator compatibility
real artifact identity
schema compatibility
package-aware imports
```

Integration does not always mean:

```text
run everything
```

A narrow real integration test is often better.

---

# 32. Generated JSON Evidence Files

Root-level JSON files are often scientific artifacts rather than ordinary logs.

Typical categories include:

```text
contract designs
integration reports
candidate evaluations
winner freezes
model-fit reports
artifact verification
holdout protocols
preflights
ledgers
holdout results
result freezes
```

Do not delete them simply because they look like generated output.

Check `Research_Evidence_Index.md` first.

---

# 33. Frozen C04 Model Artifact

File:

```text
xauusd_portable_331_c04_full_train_model.joblib
```

This is a binary model artifact.

Important:

```text
Do not overwrite.
Do not refit in place.
Do not change hyperparameters and save to same identity.
```

New experiments should produce new artifacts.

---

# 34. Root-Level Research Reports

A root report commonly contains:

```text
analysis_version
valid
research_scope
artifact identities
fingerprints
decision
scientific_policy
```

Always inspect:

```text
decision
```

before deciding what operation is authorized next.

---

# 35. `README.md`

**Area:** Onboarding
**Safety:** GREEN

Purpose:

```text
5–10 minute project orientation
```

It should tell a new developer:

```text
what project is
current status
where to start
what not to touch
where full documentation lives
```

---

# 36. `05_Documentation/Developer_Guide.md`

**Area:** Developer handbook
**Safety:** GREEN

Purpose:

```text
complete student/developer onboarding
```

Read before significant coding.

---

# 37. `05_Documentation/Architecture.md`

**Area:** System design
**Safety:** GREEN

Purpose:

```text
explain how all layers connect
```

Use it to determine which subsystem owns a proposed change.

---

# 38. `05_Documentation/Development_Roadmap.md`

**Area:** Project planning
**Safety:** GREEN

Purpose:

```text
what is done
what is current
what remains
```

This document should always distinguish:

```text
research complete
```

from:

```text
production/live ready
```

---

# 39. `05_Documentation/Feature_List.md`

**Area:** Feature semantics
**Safety:** GREEN documentation / YELLOW source semantics

Purpose:

```text
feature families
feature portability
feature contract
examples
```

A student researching feature changes should start here.

---

# 40. `05_Documentation/Trading_Rules.md`

**Area:** Trading behavior
**Safety:** GREEN documentation / RED underlying runtime

Purpose:

```text
trade permission
risk rules
execution boundaries
```

Do not change actual trading behavior by editing documentation alone.

Code remains authoritative.

---

# 41. `05_Documentation/Research_Evidence_Index.md`

**Area:** Scientific provenance
**Safety:** GREEN

Purpose:

Provide human-readable mapping from:

```text
research milestone
        ↓
JSON report
        ↓
fingerprint
        ↓
decision
```

This is particularly important because the repository contains many generated JSON evidence files.

---

# 42. `05_Documentation/Testing_Guide.md`

**Area:** Development workflow
**Safety:** GREEN

Purpose:

Explain:

```text
py_compile
unit tests
synthetic tests
integration tests
real protected operations
regression timing
```

---

# 43. `05_Documentation/Troubleshooting.md`

**Area:** Developer support
**Safety:** GREEN

Should document known problems such as:

```text
UTF-16 JSON
UTF-8 BOM
package-relative imports
wrong feature count
wrong artifact fingerprint
holdout ledger consumed
joblib NumPy warnings
PowerShell command mistakes
```

---

# 44. `05_Documentation/Version_History.md`

**Area:** Project history
**Safety:** GREEN

Should describe major milestones rather than every tiny commit.

Examples:

```text
portable feature contract
TRAIN loader
candidate registry
walk-forward winner
full TRAIN model
VALIDATION pass
final TEST
shadow integration
```

---

# 45. Module Modification Decision Table

| Module Area              | Student Read |    Student Test |               Modify Freely? |
| ------------------------ | -----------: | --------------: | ---------------------------: |
| Documentation            |          Yes |             N/A |                      Usually |
| Synthetic research tests |          Yes |             Yes |                      Usually |
| Report generators        |          Yes |             Yes |      With contract awareness |
| Candidate evaluator      |          Yes |             Yes |                    Carefully |
| Dataset loader           |          Yes |             Yes |                    Carefully |
| Feature generation       |          Yes |             Yes | New contract may be required |
| Target generation        |          Yes |             Yes |   New dataset lineage likely |
| Model artifact           |          Yes |          Verify |             Do not overwrite |
| RiskEngine               |          Yes |  Existing tests |                    Protected |
| Execution                |          Yes |    Shadow tests |                    Protected |
| TEST access runner       |          Yes | Synthetic first |             Highly protected |

---

# 46. Example — Which Module Should I Edit?

## Goal

“I want to explain a feature better.”

Edit:

```text
Feature_List.md
```

---

## Goal

“I want to add a diagnostic report.”

Likely:

```text
04_Testing/
```

with synthetic tests.

---

## Goal

“I want to change target labels.”

This is not a small module edit.

It affects:

```text
target contract
dataset
model research
holdout lineage
```

Create a new research plan.

---

## Goal

“I want to change lot sizing.”

This belongs to:

```text
RiskEngine / runtime
```

Protected area.

Do not treat it as ML research.

---

## Goal

“I want to test a new model.”

Do not overwrite C04.

Create a new research lineage using TRAIN-only protocol.

---

# 47. Student Exercise — Find a Module Contract

Choose:

```text
portable_331_training_input_loader.py
```

Then answer:

```text
What data can it read?

What is its frozen feature count?

What does load_train_supervised return?

Which public holdout methods are blocked?

Which helper validates feature columns?

What fingerprint protects the feature order?
```

If you can answer these questions, you understand the module better than by only reading its function names.

---

# 48. Student Exercise — Follow One Research Result

Start from:

```text
C04 winner
```

Then locate conceptually:

```text
candidate registry
        ↓
walk-forward evaluation
        ↓
winner freeze
        ↓
full TRAIN fit
        ↓
model verification
        ↓
validation protocol
        ↓
validation preflight
        ↓
validation result
        ↓
validation freeze
```

This exercise teaches how PulseViper research provenance works.

---

# 49. Current Module Development Priority

Current immediate priority:

```text
R03 PROSPECTIVE FORWARD CAPTURE / EVIDENCE
```

Relevant frozen components include:

```text
frozen_r03_prospective_forward_validation_contract.py
r03_train_only_frozen_artifact_builder.py
frozen_r03_prospective_runtime.py
frozen_r03_prospective_outcome_maturer.py
r03_prospective_collection_controller.py
```

Current blocker:

```text
TIMESTAMP_BASIS_NOT_UNIQUELY_PROVEN
raw_tick=1790985539
candidate_count=0
```

# 50. Future Module Priority

After genuine R03 forward evidence is established:

```text
prospective evaluation
production/runtime integration review
broker-context integration
risk/execution verification
operational monitoring
recovery / kill-switch verification
controlled live-promotion review
```

# 51. Golden Rule for Module Development

Before modifying a file, classify it:

```text
DOCUMENTATION?
RESEARCH?
DATA?
FEATURE CONTRACT?
TARGET CONTRACT?
MODEL?
PROTECTED HOLDOUT?
RISK?
EXECUTION?
```

Then identify:

```text
inputs
outputs
tests
fingerprints
upstream dependencies
downstream dependencies
scientific authorization
```

Only then edit the module.

The most dangerous repository changes are not always syntax errors.

They are changes that still run successfully while silently invalidating a contract.

<!-- REPOSITORY-ARCHITECTURE-MANAGED:START -->
## Repository Structure Mapping

> Managed module-structure section.

### Production source domains

`02_AI` currently contains twelve source domains:

`Adapters`, `Common`, `Config`, `Core`, `Database`, `Dataset`, `Features`,
`Memory`, `Models`, `Objects`, `Shadow`, and `Utils`.

These domains are the preferred ownership basis for future unit-test
organization.

### Testing support domains

Current established testing structure:

- `04_Testing/ai/common/` — source-aligned tests owned by `02_AI/Common`.
- `04_Testing/ai/config/` — source-aligned tests for AI configuration.
- `04_Testing/ai/core/` — source-aligned tests owned by `02_AI/Core`.
- `04_Testing/ai/database/` — source-aligned tests for database layer.
- `04_Testing/ai/dataset/` — source-aligned tests owned by `02_AI/Dataset`.
- `04_Testing/ai/objects/` — source-aligned tests owned by `02_AI/Objects`.
- `04_Testing/ai/shadow/` — source-aligned tests owned by `02_AI/Shadow`.
- `04_Testing/integration/` — cross-domain feature and pipeline integration tests.
- `04_Testing/diagnostics/` — operational telemetry, attestation, and system diagnostics.
- `04_Testing/production_portability/` — production portability diagnostics and regression tests.
- `04_Testing/research/portable_331/train/` — research scripts and companion tests for model training and candidate selection.
- `04_Testing/research/legacy_ml/` — legacy training, feature stability, and tuning scripts.
- `04_Testing/research/shadow_experiments/` — experimental shadow operations and outcome diagnostics.
- `04_Testing/research/legacy_validation/` — historical offline validation workflows.
- `04_Testing/evidence/production_portability/` — portability evidence.
- `04_Testing/evidence/research/` — historical/research evidence.
- `04_Testing/` root — contains exclusively the 18 frozen validation/holdout files and `conftest.py`.

`04_Testing/conftest.py` provides test-root support and guards frozen holdout suites via `collect_ignore`.
<!-- REPOSITORY-ARCHITECTURE-MANAGED:END -->

<!-- REPOSITORY-MIGRATION-V2:START -->
## Architecture V2 Migration State

The repository now uses
`05_Documentation/Repository_Migration_Manifest_v2.csv`
and
`05_Documentation/Repository_Migration_Manifest_v2.md`
as the decision record for future testing/research relocation.

The V2 manifest currently covers 174 remaining loose/root Python
candidates.

Current classification:

- READY: 78
- REVIEW_REQUIRED: 77
- FROZEN_STAY: 18
- SUPPORT_STAY: 1

V2 is fail-closed. A proposed target is not permission to move a file unless
its status is READY and the later migration gate independently verifies path,
CI, import/dynamic-loader, frozen-artifact, and documentation constraints.

The original migration manifest remains historical planning evidence and must
not be used as automatic authority for remaining moves.
<!-- REPOSITORY-MIGRATION-V2:END -->

<!-- V2-CORE-SAFE-A-MIGRATION:START -->
## Source-Aligned Core Tests

`04_Testing/ai/core/` now contains the first source-aligned Architecture V2
test batch.

The directory contains 18 tests whose ownership maps to `02_AI/Core` and whose
migration safety analysis found no dependency on the test file's own location.

Tests that use `__file__`, parent-depth assumptions, or external Python
consumers remain outside this directory until separately verified.
<!-- V2-CORE-SAFE-A-MIGRATION:END -->

<!-- V2-SHADOW-SAFE-A-MIGRATION:START -->
## Source-Aligned Shadow Tests

`04_Testing/ai/shadow/` contains 35 tests owned by `02_AI/Shadow`.

One moved test contains an intentional structural module-path update because it
dynamically imports another moved Shadow test.

The migration demonstrated that test-to-test dotted module references are part
of module ownership and relocation semantics and must be tracked alongside
ordinary source dependencies.
<!-- V2-SHADOW-SAFE-A-MIGRATION:END -->

<!-- V2-FINAL-LOCATION-INDEPENDENT-BATCH:START -->
## Current Source-Aligned Test Counts

The source-aligned AI test layout now contains:

- `ai/common`: 1 test
- `ai/core`: 18 tests
- `ai/dataset`: 4 tests
- `ai/objects`: 1 test
- `ai/shadow`: 35 tests

Total: 59 tests.

The remaining READY tests are intentionally excluded because they still derive
repository-root/import behavior from their own filesystem depth.
<!-- V2-FINAL-LOCATION-INDEPENDENT-BATCH:END -->

<!-- V2-PYTEST-BOOTSTRAP-CONSOLIDATION:START -->
## Pytest Bootstrap Authority

`04_Testing/conftest.py` owns repository-root `sys.path` setup for ordinary
pytest collection.

Seventeen loose READY tests now rely on that shared bootstrap and contain no
per-file `__file__` repository-root calculation or `sys.path` mutation.

Two Dataset tests within that group were refreshed to use the current
InstrumentContext materialization contract and deterministic temporary output.

They remain loose only until their dedicated relocation gate.
<!-- V2-PYTEST-BOOTSTRAP-CONSOLIDATION:END -->

<!-- V2-DATABASE-IMPORT-NORMALIZATION:START -->
## Database Test Module Identity

The database test uses canonical module identity
`02_AI.Database.database` through dynamic import.

The former alternative identity `Database.database`, which required `02_AI`
itself to be placed on `sys.path`, is no longer used by this READY test.

This keeps test imports aligned with the repository-wide `02_AI.<Domain>`
module naming contract.
<!-- V2-DATABASE-IMPORT-NORMALIZATION:END -->

<!-- V2-READY-18-RELOCATION:START -->
## Current Source-Aligned Test Ownership

- Common: 2
- Config: 1
- Core: 22
- Database: 4
- Dataset: 10
- Features: 1
- Memory: 1
- Objects: 1
- Shadow: 35

Total: 77 source-aligned tests.

The only remaining READY loose test is `test_v1_health.py`.
<!-- V2-READY-18-RELOCATION:END -->

<!-- V2-V1-ROOT-ABSTRACTION-RELOCATION:START -->
## Completed Source-Aligned READY Ownership

Direct source-aligned test-file counts are now:

- Common: 2
- Config: 2
- Core: 22
- Database: 4
- Dataset: 10
- Features: 1
- Memory: 1
- Objects: 1
- Shadow: 35

Total: 78.

No V2 READY test remains loose solely because of filesystem-depth coupling.
<!-- V2-V1-ROOT-ABSTRACTION-RELOCATION:END -->

<!-- V2-REVIEW-INTEGRATION-BATCH-01:START -->
## Reviewed Integration Tests

`04_Testing/integration/` now contains:

- `test_instrument_frame_guard.py`
- `test_xauusd_hierarchical_model_v4_trainer.py`

These two files are tracked as reviewed cross-domain integration ownership.

The source-aligned READY population under `04_Testing/ai` remains 78; organized
test-file population is now 80 including the integration directory.
<!-- V2-REVIEW-INTEGRATION-BATCH-01:END -->

<!-- V2-REVIEW-DIAGNOSTICS-BATCH-01:START -->
## Diagnostics

`04_Testing/diagnostics/` contains standalone operational verification tools:

- `_repository_bootstrap.py`
- `logger_diagnostic.py`
- `settings_diagnostic.py`

The logger and settings files are diagnostics, not pytest test modules.
<!-- V2-REVIEW-DIAGNOSTICS-BATCH-01:END -->


# 2026-10-31 — Quantum Brain V3–V10.2 Module Map

The following modules are present in `02_AI/MarketIntelligence/` on `feature/quantum-brain-v2`. This is a repository source inventory, not a statement that every module has passed runtime validation.

| Module | Responsibility | Safety / status |
|---|---|---|
| `pulseviper_candidate_learning_v3.py` | Champion/challenger candidate comparison | Research; verify run manifests |
| `pulseviper_walk_forward_v4.py` | Chronological multi-fold walk-forward evaluation | Research; preserve fold boundaries |
| `pulseviper_session_validation_v5.py` | Spread-aware non-overlapping session validation | Research; small reported sample |
| `pulseviper_confidence_wait_v6.py` | Confidence calibration and WAIT policy analysis | Research; promotion rejected in reported test |
| `pulseviper_decision_intelligence_v7.py` | Cost-sensitive decision outputs | Research; 100% WAIT in reported run |
| `pulseviper_decision_diagnostics_v8.py` | WAIT and cost-sensitivity diagnostics | Diagnostic; one short session reported |
| `pulseviper_reversal_audit_v9.py` | Historical reversal opportunity audit | Diagnostic; no retrospective claim |
| `pulseviper_shadow_logger_v10.py` | Initial forward shadow logging | Stale feature issue reported |
| `pulseviper_fast_live_bridge_v10_1.py` | Fast live feature generation bridge | One-shot parity passed; continuous stability unverified |
| `pulseviper_shadow_logger_v10_2.py` | Forward prediction, entry and outcome lifecycle | Drafted; static/runtime verification pending |
| `pulseviper_pattern_intelligence.py` | Pattern feature generation | Contract-sensitive; protect feature semantics |
| `pulseviper_reaction_learning.py` | Reaction/outcome dataset generation | Data-intensive; avoid repeated full rebuilds |
| `pulseviper_temporal_memory.py` | Temporal sequence/state memory | Research; audit chronological alignment |
| `pulseviper_stable_memory_v2.py` | Stable memory and checkpoint workflow | Checkpoint-sensitive; do not overwrite champion |
| `pulseviper_adaptive_event_discovery.py` | Adaptive event discovery | Research-only until validated |
| `pulseviper_adaptive_events.py` | Adaptive event processing | Research-only until validated |
| `pulseviper_drift_monitor.py` | Drift monitoring | Diagnostic; define alert thresholds empirically |
| `pulseviper_auto_pipeline.py` | Coordinates feature/reaction pipeline | Review expensive rebuild and file-publication behavior |
| `pulseviper_training_audit.py` | Training audit support | Evidence tooling |
| `pulseviper_quantum_audit.py` | Quantum Brain audit support | Evidence tooling |
| `pulseviper_live_alignment_v2.py` | Live feature alignment support | Contract-sensitive; stale-data checks required |
| `r03_*.py` | Separate R03 discovery, event, MTF, overlay and signal-planning lane | Keep isolated from Quantum Brain V10.2 lifecycle |

## Modification rules

- Do not automatically promote a challenger or replace the frozen champion.
- Do not rewrite protected ledgers or sealed validation/test evidence.
- Do not use forming candles or future information.
- Do not treat estimated tick-volume buy/sell pressure as exchange-confirmed aggressive order flow.
- Keep shadow prediction separate from risk permission and broker execution.
- Add or change feature semantics only with an explicit feature-contract/version decision and parity tests.

## Theory and broker-mechanics references

For formulas and the source-level rationale behind indicators/research methods, see [Theory and Research Reference](Theory_and_Research_Reference.md). For general broker execution, costs, contract specifications and risk mathematics, see [Trading Foundations, Broker Mechanics and Risk](Trading_Foundations_Broker_Mechanics_and_Risk.md). Use source and tests—not these educational references alone—to decide whether a module implements a behavior.
