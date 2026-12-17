# Repository Testing and Evidence Map

> **Audit note — 2026-12-17:** This map is an inventory of test/source/evidence relationships, not a statement that all listed tests were run in this documentation pass. The latest application-source milestone reviewed is E2-C (`84a12d9`); E2-D remains pending. Protected one-time evidence and migration records remain unchanged. See [Documentation Audit](Documentation_Audit_2026-12-17.md).

> **Current E1/E2 test-source overlay — 2026-12-10:** The current branch also contains E2 shadow test sources: `04_Testing/ai/shadow/test_multi_timeframe_alignment.py`, `test_multi_timeframe_features.py`, and `test_multi_timeframe_fusion.py`. E1-F shadow test sources cover `test_research_policy_binding.py`, `test_statistical_evidence_contract.py`, `test_statistical_recomputation_engine.py`, and `test_research_acceptance_engine.py`. This is a source-presence index only; it does not assert that these tests were executed or passed in the current environment. Preserve the map's frozen-holdout and historical-evidence rules.


> Generated from Git-tracked files only.
> This index does not execute tests, models, VALIDATION, or TEST.

## Safety Rules

- FROZEN_HOLDOUT / FROZEN_HOLDOUT_EVIDENCE: do not execute, rerun, move, rename, or rewrite.
- FROZEN_FINAL_VERDICT: keep frozen and unchanged.
- HISTORICAL_FROZEN: keep in place until explicit migration gate.
- ACTIVE_GATE_13_INPUT: production portability evidence/tooling.
- This map does not authorize live or shadow deployment.

## Summary by Module

| Module | Files |
|---|---:|
| `ai.common` | 2 |
| `ai.config` | 2 |
| `ai.core` | 22 |
| `ai.database` | 4 |
| `ai.dataset` | 10 |
| `ai.objects` | 1 |
| `ai.shadow` | 35 |
| `diagnostics` | 11 |
| `integration` | 12 |
| `production_portability` | 73 |
| `research.legacy_ml` | 14 |
| `research.legacy_validation` | 6 |
| `research.portable_331.holdout` | 39 |
| `research.portable_331.train` | 37 |
| `research.shadow_experiments` | 9 |
| `testing_support` | 1 |

## Summary by Lifecycle

| Lifecycle | Files |
|---|---:|
| `ACTIVE_GATE_13_INPUT` | 71 |
| `ACTIVE_REGRESSION` | 94 |
| `FROZEN_FINAL_VERDICT` | 1 |
| `FROZEN_HOLDOUT` | 18 |
| `FROZEN_HOLDOUT_EVIDENCE` | 13 |
| `HISTORICAL` | 15 |
| `HISTORICAL_FROZEN` | 43 |
| `HISTORICAL_VALIDATION` | 6 |
| `REVIEW_EXECUTED` | 8 |
| `SHADOW_EXPERIMENT` | 9 |

## Full File Map

| Path | Module | Kind | Lifecycle | Current action |
|---|---|---|---|---|
| `04_Testing/production_portability/adjudicate_xauusd_broker_sensitive_feature_actions.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/adjudicate_xauusd_current_broker_full_333_portability.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/analyze_xauusd_broker_symbol_portability.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/analyze_xauusd_current_broker_domain_shift.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/analyze_xauusd_current_broker_full_mtf_portability.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/analyze_xauusd_current_broker_m5_domain_shift.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/analyze_xauusd_current_broker_m5_domain_shift_mapped.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/audit_xauusd_current_broker_d1_corrected_portability.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/audit_xauusd_portable_broker_sensitive_replacements.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/design_xauusd_portable_feature_contract_v1.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_d1_availability_alignment.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_d1_feature_state_warmup.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_d1_full_state_recovery.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_d1_h1_reaggregation_boundary.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_h1_session_hour_residual.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_m5_clock_offset.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_m5_clock_offset_temporal.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_m5_clock_transition_dates.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_m5_clock_transition_intraday.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_m5_feature_alignment.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_m5_feature_availability_lag.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_current_broker_m5_raw_ohlc_alignment.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_d1_short_session_state_gap.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_frozen_d1_feature_state_replay.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_frozen_d1_source_aggregation.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/diagnose_xauusd_frozen_m5_feature_availability_semantics.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/exness_broker_calibration_operation.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/inspect_xauusd_feature_pipeline_contract.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/inspect_xauusd_full_mtf_portability_contract.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/inspect_xauusd_portable_feature_projection_architecture.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/inspect_xauusd_unclassified_feature_provenance.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/run_xauusd_portable_training_feature_projection.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/shadow_broker_aware_risk_operation.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/test_broker_aware_risk_engine.py` | `production_portability` | `pytest` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/test_broker_execution_stress_matrix.py` | `production_portability` | `pytest` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/test_broker_instrument_context_binding.py` | `production_portability` | `pytest` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/test_xauusd_broker_adapter.py` | `production_portability` | `pytest` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/verify_xauusd_broker_adapter_mt5.py` | `production_portability` | `diagnostic_or_research_script` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_broker_adapter_mt5_integration.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_broker_sensitive_feature_actions.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_broker_symbol_portability.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_broker_symbol_portability_v2.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_d1_availability_alignment.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_d1_corrected_portability.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_d1_feature_state_warmup.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_d1_full_state_recovery.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_d1_h1_reaggregation_boundary.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_full_333_evidence_adjudication.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_full_mtf_portability.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_h1_session_hour_residual.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_clock_offset.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_clock_offset_temporal.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_clock_transition_dates.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_clock_transition_intraday.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_domain_shift.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_domain_shift_mapped.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_feature_alignment.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_feature_availability_lag.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_broker_m5_raw_ohlc_alignment.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_current_feature_pipeline.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_d1_short_session_state_gap.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_feature_pipeline_contract.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_frozen_d1_feature_state_replay.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_frozen_d1_source_aggregation.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_frozen_m5_feature_availability_semantics.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_full_mtf_portability_contract.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_portable_broker_sensitive_replacements.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_portable_feature_contract_v1.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_portable_feature_projection_architecture.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_portable_training_feature_projection.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/production_portability/xauusd_unclassified_feature_provenance.json` | `production_portability` | `evidence_json` | `ACTIVE_GATE_13_INPUT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/analyze_xauusd_hierarchical_model_v4_stage_b_feature_stability_reduction.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/analyze_xauusd_hierarchical_model_v4_stage_b_temporal_robustness.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/build_xauusd_training_matrix.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/build_xauusd_training_v2.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/build_xauusd_training_v3.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/swing_price_lattice_analysis.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_xauusd_hierarchical_model_v4_trainer.py` | `integration` | `pytest` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/train_xauusd_hierarchical_model_v4.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/train_xauusd_model_v1.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/train_xauusd_model_v2.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/train_xauusd_model_v3.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_ml/tune_xauusd_hierarchical_model_v4_stage_b.py` | `research.legacy_ml` | `research_script` | `HISTORICAL` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/legacy_ml/v4_stage_b_feature_stability_reduction.json` | `research.legacy_ml` | `evidence_json` | `HISTORICAL` | `ARCHIVE_CANDIDATE_AFTER_DEPENDENCY_REVIEW` |
| `04_Testing/evidence/research/legacy_ml/v4_stage_b_temporal_robustness.json` | `research.legacy_ml` | `evidence_json` | `HISTORICAL` | `ARCHIVE_CANDIDATE_AFTER_DEPENDENCY_REVIEW` |
| `04_Testing/evidence/research/legacy_ml/v4_stage_b_validation_sweep.json` | `research.legacy_ml` | `evidence_json` | `HISTORICAL` | `ARCHIVE_CANDIDATE_AFTER_DEPENDENCY_REVIEW` |
| `xauusd_portable_331_final_historical_research_verdict.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_FINAL_VERDICT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/design_xauusd_portable_331_one_time_test_protocol.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/design_xauusd_portable_331_one_time_validation_protocol.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/freeze_xauusd_portable_331_one_time_validation_result.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/run_xauusd_portable_331_one_time_test.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/run_xauusd_portable_331_one_time_validation.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_design_xauusd_portable_331_one_time_test_protocol.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_design_xauusd_portable_331_one_time_validation_protocol.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_freeze_xauusd_portable_331_one_time_validation_result.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_run_xauusd_portable_331_one_time_test.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_run_xauusd_portable_331_one_time_validation.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_xauusd_portable_331_authorized_test_source.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_xauusd_portable_331_authorized_validation_source.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_xauusd_portable_331_one_time_test_core.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/test_xauusd_portable_331_one_time_validation_core.py` | `research.portable_331.holdout` | `pytest` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/xauusd_portable_331_authorized_test_source.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/xauusd_portable_331_authorized_validation_source.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/xauusd_portable_331_one_time_test_core.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/xauusd_portable_331_one_time_validation_core.py` | `research.portable_331.holdout` | `research_script` | `FROZEN_HOLDOUT` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_test_access_ledger.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_test_core_attestation.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_test_preflight.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_test_protocol.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_test_recovery_preflight.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_test_recovery_result.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_test_result.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_validation_access_ledger.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_validation_core_attestation.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_validation_preflight.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_validation_protocol.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_validation_result.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `xauusd_portable_331_one_time_validation_result_freeze.json` | `research.portable_331.holdout` | `evidence_json` | `FROZEN_HOLDOUT_EVIDENCE` | `KEEP_ROOT_DO_NOT_MOVE` |
| `04_Testing/research/portable_331/train/audit_xauusd_portable_331_train_input_readiness.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/design_xauusd_portable_331_train_model_candidate_registry.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/design_xauusd_portable_331_train_model_research_protocol.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/design_xauusd_portable_331_train_supervised_batch_contract.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/design_xauusd_portable_331_train_target_access_contract.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/design_xauusd_portable_331_trainer_input_contract.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/diagnose_xauusd_portable_331_float_roundtrip.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/evaluate_xauusd_portable_331_train_model_candidates.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/fit_xauusd_portable_331_c04_full_train_model.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/freeze_xauusd_portable_331_train_internal_winner.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/inspect_xauusd_portable_331_candidate_evaluator_integration_contract.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/run_xauusd_portable_331_candidate_evaluator_integration.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/run_xauusd_portable_331_train_candidate_walk_forward_evaluation.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/run_xauusd_portable_331_train_supervised_batch_integration.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/run_xauusd_portable_331_train_target_loader_integration.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/run_xauusd_portable_331_training_input_loader_integration.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/test_evaluate_xauusd_portable_331_train_model_candidates.py` | `research.portable_331.train` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/test_fit_xauusd_portable_331_c04_full_train_model.py` | `research.portable_331.train` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/test_freeze_xauusd_portable_331_train_internal_winner.py` | `research.portable_331.train` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/test_run_xauusd_portable_331_candidate_evaluator_integration.py` | `research.portable_331.train` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/test_run_xauusd_portable_331_train_candidate_walk_forward_evaluation.py` | `research.portable_331.train` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/test_verify_xauusd_portable_331_c04_full_train_model_artifact.py` | `research.portable_331.train` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/test_xauusd_portable_331_candidate_evaluator_runtime_import.py` | `research.portable_331.train` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_xauusd_portable_331_training_input_loader.py` | `ai.dataset` | `pytest` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/portable_331/train/verify_xauusd_portable_331_c04_full_train_model_artifact.py` | `research.portable_331.train` | `research_script` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `xauusd_portable_331_authorized_test_source_attestation.json` | `research.portable_331.holdout` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `xauusd_portable_331_authorized_validation_source_attestation.json` | `research.portable_331.holdout` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `xauusd_portable_331_c04_full_train_model_artifact_verification.json` | `research.portable_331.holdout` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_c04_full_train_model_fit.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_candidate_evaluator_integration.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_candidate_evaluator_integration_contract.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_float_roundtrip.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_train_input_readiness.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_train_internal_winner_freeze.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `xauusd_portable_331_train_model_candidate_registry_design.json` | `research.portable_331.holdout` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `xauusd_portable_331_train_model_candidate_walk_forward_evaluation.json` | `research.portable_331.holdout` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_train_model_research_protocol_design.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_train_supervised_batch_contract_design.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_train_supervised_batch_integration.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_train_target_access_contract_design.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_train_target_loader_integration.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_trainer_input_contract_design.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/evidence/research/portable_331/train/xauusd_portable_331_training_input_loader_integration.json` | `research.portable_331.train` | `evidence_json` | `HISTORICAL_FROZEN` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_validation/confidence_v21_research_validation.py` | `research.legacy_validation` | `research_or_shadow_script` | `HISTORICAL_VALIDATION` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_validation/confidence_v21_shadow_validation.py` | `research.legacy_validation` | `research_or_shadow_script` | `HISTORICAL_VALIDATION` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_validation/confidence_v21_walk_forward_validation.py` | `research.legacy_validation` | `research_or_shadow_script` | `HISTORICAL_VALIDATION` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_validation/multi_day_scalping_validation.py` | `research.legacy_validation` | `research_or_shadow_script` | `HISTORICAL_VALIDATION` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_validation/regime_conditioned_quality_validation.py` | `research.legacy_validation` | `research_or_shadow_script` | `HISTORICAL_VALIDATION` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/legacy_validation/regime_hypothesis_validation.py` | `research.legacy_validation` | `research_or_shadow_script` | `HISTORICAL_VALIDATION` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/research_opportunity_quality_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/research_zone_context_outcome_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/scalping_setup_outcome_diagnostic.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/shadow_bootstrap_compounding_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/shadow_compounding_trade_lifecycle_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/shadow_paper_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/shadow_research_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/shadow_weight_forward_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/research/shadow_experiments/shadow_zone_context_forward_operation.py` | `research.shadow_experiments` | `research_or_shadow_script` | `SHADOW_EXPERIMENT` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_confidence.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_confidence_integration.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_confidence_pipeline.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_confidence_temporal.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_candidate_episode.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_candidate_ledger.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_research_intelligence_pipeline.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_opportunity_quality.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_opportunity_weight_engine.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_telemetry.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_weight_forward_ledger.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_zone_context_forward_ledger.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_research_zone_context_outcome.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/objects/test_scalping_pipeline.py` | `ai.objects` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_account_protected_compounding_admission.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_account_protected_execution_lifecycle.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_account_protection_guard.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_bootstrap_compounding_planner.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_compounding_account_state_adapter.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_compounding_lifecycle_accounting.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_compounding_pnl_ledger.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_compounding_risk_watermark.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_compounding_trade_state_machine.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_execution_aware_compounding_admission.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_execution_aware_lifecycle_gate.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_execution_friction_model.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/test_exness_historical_fill_telemetry_direct_script.py` | `diagnostics` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/test_exness_historical_fill_telemetry_diagnostic.py` | `diagnostics` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_forward_demo_execution_evidence_journal.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_forward_demo_journal_realized_fill_bridge_integration.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_forward_execution_evidence_capture.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/common/test_instrument_context.py` | `ai.common` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_mt5_read_only_completed_fill_adapter.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_mt5_read_only_fill_telemetry_adapter.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_paper_ledger.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_realized_execution_cost_accounting.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_realized_execution_cost_lifecycle_observer.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_realized_fill_observation_coordinator.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_realized_fill_telemetry_bridge.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_risk_engine.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_risk_mode_basket_reconciliation.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_risk_policy_scenario_matrix.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_risk_reconciled_account_protected_lifecycle.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/database/test_backup.py` | `ai.database` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_canonical_history_pipeline.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/config/test_config.py` | `ai.config` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/database/test_database.py` | `ai.database` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/common/test_enums.py` | `ai.common` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_exporter.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_feature_generator.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/features/test_feature_list.py` | `research.portable_331.holdout` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_fetcher.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_history_cleaner.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_history_downloader.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_history_manager.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_history_validator.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/database/test_repository.py` | `ai.database` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/database/test_schema.py` | `ai.database` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/config/test_v1_health.py` | `ai.config` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_bos.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/memory/test_bos_memory.py` | `research.portable_331.holdout` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_candle_features.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_candle_swing_intelligence.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_displacement.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_fvg.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_fvg_mitigation.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_fvg_quality.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_institutional_zone_context.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/shadow/test_institutional_zone_lifecycle.py` | `ai.shadow` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_institutional_zones.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_institutional_zones_causal.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_level_entry_intelligence.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_liquidity.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_liquidity_lifecycle.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_liquidity_memory.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_liquidity_object.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_liquidity_structure_intelligence.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_liquidity_sweep.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_liquidity_sweep_validator.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_market_context_liquidity.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_market_decision_clarity.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_market_regime.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_market_structure.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_momentum_features.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/core/test_setup_state.py` | `ai.core` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_trend_features.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_volatility_features.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/conftest.py` | `testing_support` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/test_exness_demo_xauusd_attestation_launcher.py` | `diagnostics` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/test_exness_demo_xauusd_context_attestation_operation.py` | `diagnostics` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/test_exness_demo_xauusd_resolver_readiness.py` | `diagnostics` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/integration/test_instrument_frame_guard.py` | `integration` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_mt5_read_only_instrument_attestation_adapter.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/ai/dataset/test_xauusd_portable_training_feature_projector.py` | `ai.dataset` | `pytest` | `ACTIVE_REGRESSION` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/build_exness_demo_xauusd_canonical_history.py` | `production_portability` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/check_symbols.py` | `diagnostics` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/check_terminal.py` | `diagnostics` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/daily_trade_readiness_diagnostic.py` | `diagnostics` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
| `04_Testing/production_portability/discover_xauusd_current_feature_pipeline.py` | `production_portability` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/exness_demo_xauusd_context_attestation_diagnostic.py` | `diagnostics` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/exness_historical_fill_telemetry_diagnostic.py` | `diagnostics` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
| `04_Testing/diagnostics/run_exness_demo_xauusd_context_attestation.py` | `diagnostics` | `script` | `REVIEW_EXECUTED` | `MIGRATED_TO_TARGET` |
