# PulseViper XAU AI — Quantum Brain Development Handover

> **Historical handover — generated 2026-12-08:** This is an immutable point-in-time record of the earlier Quantum Brain Phase D / Volume Memory state. It is not the current project status or current development instructions. Use [Current Development Status](../05_Documentation/Current_Development_Status.md) and [Current Developer Handover](QUANTUM_BRAIN_CURRENT_HANDOVER.md) for the later E1/E2 source snapshot. Do not apply its old phase labels, sample targets, environment paths or next tasks to the current branch without a fresh source audit.

**Generated:** `2026-12-08T21:13:00+05:00` (`2026-12-08T16:13:00Z`)  
**Project Owner:** Muhammad Adan  
**Repository:** `Adnan6000/PulseViper_XAU_AI`

---

## 1. Git Branch, HEAD Commit & Working Tree Status

- **Current Branch:** `feature/quantum-brain-v2` (tracking `origin/feature/quantum-brain-v2`)
- **Pre-Handover HEAD:** `8112e3a8f2d77d36aeda7262a8a7b30f4e2a6678` (`8112e3a`)
- **Working Tree State (intentional local-only exclusions):**
  - `M 04_Testing/production_portability/test_true_forward_observation_attestation.py` (pre-existing local modification)
  - `?? 01_Data/VolumeMemory/` (`1.82 GB` local runtime outputs; excluded from git)
  - `?? 04_Testing/production_portability/reports/` (`xau_signal_chart.html`; excluded from git)

---

## 2. Completed Phases & Checkpoint Tags

| Phase | Summary | Commit | Tag |
|:---|:---|:---|:---|
| **Phase A** | Emergency stabilization: mocked `test_history_downloader.py` (`@pytest.mark.mt5` split), causal rolling median + TRAIN-only selection in `native_evolution.py`, README sync | `1aea860` | — |
| **Phase B** | Forensic audit of `feature/quantum-brain-v2` (Quantum Brain V3–V10.2, 55 frozen artifacts, MQ5 safety) | — | — |
| **Phase C** | V10.2 auto timestamp detection (`UNIX_UTC`/NY-close), exclusive PID/token/create-time process lock, fail-closed JSONL corruption handling + torn backup | `913c74c18bfe5b291c38afd476bc334b4deccbba` | `phase-c-checkpoint` |
| **Phase C Evidence** | Preserved original V1 MT5 recorder `.mq5` (`4659ecd562...`), verified `edf7bf0458347d71` `models.joblib` SHA256 | `84e06301ceeabe5b44f8d88fded15a33cf960431` | — |
| **Phase D & D+** | Recorder V2 (`PulseViper_Volume_Memory_Recorder_V2.mq5`), `DatasetRegistry` file/checksum binding, immutable model artifact infra, V10.2 training gate & strict lifecycle recovery/accounting | `05ca7937d4e0504d9a49a40441e0bf14d4253208` | — |
| **Phase D Runtime & Closure** | Config-bound V2 dataset, 31-col tail recovery, MetaEditor compile (`0` errors/`0` warnings), isolated smoke + restart tests (`233` rows across 2 sessions), V1 CSV incident record | `8112e3a8f2d77d36aeda7262a8a7b30f4e2a6678` | `phase-d-checkpoint` |

---

## 3. Implemented Architecture & Key Module Inventory

- **MT5 Recorders (`03_MT5/Indicators/`):**
  - `PulseViper_Volume_Memory_Recorder.mq5` — Original V1 indicator (preserved unmodified; do not attach).
  - `PulseViper_Volume_Memory_Recorder_V2.mq5` — Hardened V2 indicator: `TimeGMT()` freshness + conservative `feature_available_utc_msc` upper bound, exact `CopyRates == 120` + OHLC geometry, `100 ms` capture bound + post-profile tick/bar re-read, exclusive `.lock`, `.config` enforcement, 31-col `.watermark`/CSV-tail reconciliation, per-session `manifest.json` & `stats.json`.
- **Dataset & Model Authority (`02_AI/MarketIntelligence/volume_memory_dataset_registry.py`):**
  - `DatasetRegistry` classifying V1 (`PV_V1_XAUUSD_PERIOD_M1`) as `HISTORICAL_EVIDENCE_ONLY` (blocked for training/calibration/validation).
  - Canonical path, size, SHA256, config fingerprint, and manifest verification (`verify_dataset_file`, `verify_v2_session_manifest_hashes`, `verify_v2_runtime_session`).
  - Immutable model artifact persistence & verification (`save_immutable_model_artifact`, `load_and_verify_model_artifact`).
- **Forward Shadow Logger (`02_AI/MarketIntelligence/pulseviper_shadow_logger_v10_2.py`):**
  - P0.1 fail-closed training gate (`authorize_training_dataset` inside `main()` and `train_frozen_model()`).
  - P0.6 immutable artifact verification (`load_verified_model_for_logger`).
  - Auto broker-offset detection via `02_AI/Adapters/mt5_read_only_forward_acquisition_adapter.py` (`detect_timestamp_basis_from_tick`), default symbol `XAUUSD`.
  - Exclusive global + per-run PID/token/create-time lock; fail-closed JSONL reader (newline delimiter repair under lock; SHA256-verified `.bak` + `.recovery.json` for torn final records).
  - Strict lifecycle validation (`_validate_run_lifecycle`), bounded terminal statuses (`MATURED`, `ENTRY_TIMEOUT`, `MISSING_ENTRY_DATA`, `MISSING_EXIT_DATA`, `INVALID_QUOTE`, `RECORDER_INTERRUPTION`), and denominator accounting (`compute_lifecycle_accounting`).
- **Evidence & Tests (`04_Testing/`):**
  - `04_Testing/ai/shadow/test_pulseviper_shadow_logger_v10_2.py` (`23` tests)
  - `04_Testing/ai/shadow/test_volume_memory_v2_and_registry.py` (`10` tests)
  - `04_Testing/evidence/research/volume_memory/v1_historical_csv_append_incident_20261208.json`
  - `04_Testing/evidence/research/volume_memory/phase_d_recorder_v2_closure_evidence.json`

---

## 4. Local Python Environment & Dependency Versions

- **Virtual Environment:** `D:\PulseViper_XAU_AI\.venv\Scripts\python.exe`
- **Python:** `3.12.10`
- **Core Packages:**
  - `numpy`: `2.5.1`
  - `pandas`: `3.0.5`
  - `scikit-learn`: `1.9.0`
  - `joblib`: `1.5.3`
  - `MetaTrader5`: `5.0.6090`
  - `pytest`: `9.1.1`

---

## 5. Safe Offline Test & Static Analysis Commands

```powershell
# Focused Phase D / V10.2 + V2 Registry deterministic suite (33 passed):
.venv\Scripts\python.exe -m pytest 04_Testing/ai/shadow/test_pulseviper_shadow_logger_v10_2.py 04_Testing/ai/shadow/test_volume_memory_v2_and_registry.py -v

# Static analysis (0 errors, 0 warnings):
.venv\Scripts\python.exe -m pyright 02_AI/MarketIntelligence/pulseviper_shadow_logger_v10_2.py 02_AI/MarketIntelligence/volume_memory_dataset_registry.py 04_Testing/ai/shadow/test_pulseviper_shadow_logger_v10_2.py 04_Testing/ai/shadow/test_volume_memory_v2_and_registry.py

# Full non-MT5 regression suite (last run at Phase C: 2572 passed, 1 deselected):
.venv\Scripts\python.exe -m pytest 04_Testing/ -x --no-header -m "not mt5"
```

---

## 6. MT5 Recorder Configuration, Paths & Current Collection Status

- **MT5 Terminal:** `terminal64.exe` (running on local Windows host, `XAUUSD` `UNIX_UTC` live feed; `XAUUSDm` unavailable).
- **MT5 Indicator Paths (`C:\Users\Super\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Indicators\`):**
  - `PulseViper_Volume_Memory_Recorder_V2.mq5` (`SHA256: 643eee49ad3c2411888cf1f73dad5effcb94c860a7e88b0cdcddceb0544b2389`)
  - `PulseViper_Volume_Memory_Recorder_V2.ex5` (`48,360` bytes, `0` errors/`0` warnings, `SHA256: 6868a2edb8d3bb2b4f2c601b4d9fd0e831e1a41ae8ce1063f906c1c809a17fd8`)
- **Active Diagnostic Config:** `OHLC_V4_PERIOD_M1_B120_N64_C1_S1_D100_UNIX_UTC` (`config_fingerprint: e78cd63a110650844808581d8118173565af917ad85e561166c04bac365df296`, `dataset_id: PV_V2_DIAG_XAUUSD_PERIOD_M1_AD55588C`, `InpDatasetNamespace = "V2_DIAG"`).
- **Live Collection Status (`Common\Files\PulseViper\VolumeMemory\V2\`):**
  - **Active:** `V2_LOCK_EXISTS = True`, `V2_WATERMARK = 1796746383255` (actively advancing).
  - **CSV:** `V2_DIAG_XAUUSD_PERIOD_M1_AD55588C_observations_v2.csv` (collection-only diagnostic; **NOT authorized for training**).

---

## 7. Protected Artifact Paths & Integrity Hashes

| Artifact | SHA256 |
|:---|:---|
| `03_MT5/Indicators/PulseViper_Volume_Memory_Recorder.mq5` | `4659ecd56258073648b145b7d9d4ca9765575d9b64f9a6d31cd59daf9e446a4e` |
| `04_Testing/evidence/research/portable_331/remediation/xauusd_gate_15d_c_b2d_g7_g_b_one_shot_sealed_test_evaluation.json` | `df6de696e413ade5a1a6cf52bd6ec4c290a46895d97c1fff2c30e9e7e6e09e0b` |
| `04_Testing/evidence/research/portable_331/remediation/xauusd_gate_15d_c_b2d_g7_h_e_b_r2_first_genuine_r03_capture_recovery.json` | `590ec301c8464b19a2a98ecad60e228b192af5f2fecfc50b5b6f2e2dc6c9db0e` |
| `01_Data/VolumeMemory/StableMemoryV2/checkpoints/edf7bf0458347d71/models.joblib` | `460ea436617de81ac6215b0f3c0f2b34cbe2c96985e35a5becf3f337cbff53bb` |
| `01_Data/VolumeMemory/StableMemoryV2/checkpoints/edf7bf0458347d71/metadata.json` | `f1a3d8f0b99889109d395f43255572cba6ddd48ddcb282554b08997663fa78a0` |
| V1 `XAUUSD_PERIOD_M1_observations.csv` (`118,087,538`-byte original prefix) | `842d1e9380fc171f83fd666f41e86cf4ddfc7c23bdbd00024e42c6531ca3906f` |
| V1 `XAUUSD_PERIOD_M1_observations.csv` (current `118,586,297` bytes, `54,395` rows after `233`-row incident) | `053a195d2d3ad40928ae7320ffd047f4da87d5ad25b57ff46aad1c87e3e94431` |

---

## 8. Pending Defects & Incomplete Integrations

1. **V10.2 Training Pipeline Still Wired to Legacy `v7.stable_copies()`:** `train_frozen_model()` in `pulseviper_shadow_logger_v10_2.py` is currently **fail-closed blocked** by `authorize_training_dataset()` when given V1 or `None`; it has not yet been re-wired to load an authorized V2 dataset.
2. **Legacy `v7.stable_copies()` / `live_pattern_features_v1.csv` Bridge:** `pulseviper_fast_live_bridge_v10_1.py` and `pulseviper_decision_intelligence_v7.py` still reference V1 `XAUUSD_PERIOD_M1_observations.csv` paths (`01_Data/VolumeMemory/`), not V2 `PV_MEMORY_V2` 31-column CSVs.
3. **Sufficient V2 Sample Size Not Yet Collected:** `V2_DIAG` is newly started; multi-regime V2 data collection (target `>= 10,000` samples / 30+ days for 60s or 8,640+ bars for 5m) is still in progress.
4. **Statistical & Economic Evaluation Gap:** Purged CPCV + Deflated Sharpe Ratio (DSR) + Probability of Backtest Overfitting (PBO) + full transaction-cost-adjusted Sharpe evaluator are not yet implemented for Quantum Brain.
5. **Pre-existing Local Dirty File:** `04_Testing/production_portability/test_true_forward_observation_attestation.py` has an uncommitted 1-line local diff (`M`).

---

## 9. Phase E Implementation Status

- **Phase E Status:** **NOT STARTED** (`0` Phase E files or uncommitted Phase E code exist).
- **Authorization State:** `training_authorized = false`, `live_authorized = false`, `execution_authorized = false`, `automatic_champion_promotion = false`.

---

## 10. Exact Next Actionable Development Task (Phase E.1)

1. Keep `PulseViper_Volume_Memory_Recorder_V2` running continuously to accumulate multi-regime `PV_MEMORY_V2` observations (`V2_DIAG` / authorized V2 collection dataset).
2. Implement **Phase E.1 — V2 Feature & Multi-Horizon Target Pipeline** (`60s` control, `5m` candidate, `15m` candidate):
   - Build a V2 reader/loader that consumes `PV_MEMORY_V2` 31-column CSVs exclusively through `DatasetRegistry.load_authorized_csv()` after `verify_v2_runtime_session()`.
   - Replace `v7.stable_copies()` in `pulseviper_shadow_logger_v10_2.py` and `pulseviper_fast_live_bridge_v10_1.py` with authorized V2 dataset loading.
   - Add purged CPCV + DSR + PBO + spread/commission-inclusive economic evaluation before any model selection or V10.2 live shadow run.
