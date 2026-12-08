"""
Deterministic offline tests for Phase D:
- D.1-D.7: Recorder V2 contracts, freshness, complete history, manifests, dataset registry
- D.10: Recorder vs Python timestamp compatibility
- D.11: Immutable model artifact persistence and tamper-evident verification (synthetic only)
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from sklearn.ensemble import RandomForestRegressor

REPO_ROOT = Path(__file__).resolve().parents[3]
MI_DIR = REPO_ROOT / "02_AI" / "MarketIntelligence"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(MI_DIR) not in sys.path:
    sys.path.insert(0, str(MI_DIR))

reg: Any = importlib.import_module("volume_memory_dataset_registry")


def _sample_manifest() -> dict[str, Any]:
    return {
        "schema_version": "PV_RECORDER_MANIFEST_V2",
        "recorder_version": "PV_RECORDER_V2",
        "data_schema_version": "PV_MEMORY_V2",
        "session_id": "20261208T150000Z_123456",
        "dataset_id": "PV_V2_XAUUSD_PERIOD_M1",
        "startup_utc": "2026-12-08T15:00:00Z",
        "symbol": "XAUUSD",
        "timeframe": "PERIOD_M1",
        "profile_bars": 120,
        "bin_count": 64,
        "include_current_bar": True,
        "sample_seconds": 1,
        "timestamp_authority": "UNIX_UTC",
        "max_capture_duration_ms": 100,
        "source_sha256": "abc123",
        "ex5_sha256": "def456",
    }


def _sample_v2_row(tick_msc: int = 1796742507000) -> dict[str, Any]:
    return {
        "schema_version": "PV_MEMORY_V2",
        "formula_version": "OHLC_TICK_RANGE_V4_EST",
        "session_id": "20261208T150000Z_123456",
        "dataset_id": "PV_V2_XAUUSD_PERIOD_M1",
        "tick_event_msc": tick_msc,
        "capture_start_utc_msc": tick_msc + 2,
        "profile_complete_utc_msc": tick_msc + 12,
        "calc_duration_us": 10000,
        "feature_available_utc_msc": tick_msc + 12,
        "tick_server_msc": tick_msc,
        "symbol": "XAUUSD",
        "timeframe": "PERIOD_M1",
        "bar_time": "2026-12-08 15:00:00",
        "source_bar_count": 120,
        "bid": 3784.44,
        "ask": 3784.58,
        "spread_price": 0.14,
        "buy_pct_est": 55.0,
        "sell_pct_est": 45.0,
        "delta_pp_est": 10.0,
        "poc_price": 3784.50,
        "vah_price": 3786.00,
        "val_price": 3782.00,
        "profile_min": 3780.00,
        "profile_step": 0.10,
        "bin_count": 64,
        "peak_activity": 100.0,
        "total_activity": 1000.0,
        "buy_bins": "1.0|2.0",
        "sell_bins": "1.0|2.0",
        "volume_bins": "2.0|4.0",
    }


def test_quote_freshness_rejects_stale_future_and_bad_geometry() -> None:
    now_msc = 1_796_742_508_000
    age = reg.validate_quote_freshness_and_geometry(
        tick_time_msc=now_msc - 2_000,
        now_utc_msc=now_msc,
        bid=3784.44,
        ask=3784.58,
    )
    assert age == pytest.approx(2.0)

    with pytest.raises(reg.RecorderContractError, match="STALE_QUOTE"):
        reg.validate_quote_freshness_and_geometry(
            tick_time_msc=now_msc - 300_000,
            now_utc_msc=now_msc,
            bid=3784.44,
            ask=3784.58,
        )

    with pytest.raises(reg.RecorderContractError, match="FUTURE_DATED_QUOTE"):
        reg.validate_quote_freshness_and_geometry(
            tick_time_msc=now_msc + 15_000,
            now_utc_msc=now_msc,
            bid=3784.44,
            ask=3784.58,
        )

    with pytest.raises(reg.RecorderContractError, match="INVALID_BID_ASK_GEOMETRY"):
        reg.validate_quote_freshness_and_geometry(
            tick_time_msc=now_msc - 1_000,
            now_utc_msc=now_msc,
            bid=3785.00,
            ask=3784.00,
        )


def test_complete_history_and_ohlc_geometry_validation() -> None:
    valid_bars = [{"open": 100.0, "high": 102.0, "low": 99.0, "close": 101.0} for _ in range(120)]
    assert reg.validate_ohlc_history(valid_bars, expected_count=120) == 120

    with pytest.raises(reg.RecorderContractError, match="INCOMPLETE_HISTORY"):
        reg.validate_ohlc_history(valid_bars[:119], expected_count=120)

    bad_bars = list(valid_bars)
    bad_bars[10] = {"open": 100.0, "high": 99.5, "low": 99.0, "close": 101.0}
    with pytest.raises(reg.RecorderContractError, match="INVALID_OHLC_GEOMETRY"):
        reg.validate_ohlc_history(bad_bars, expected_count=120)


def test_v2_manifest_row_causality_and_duplicate_protection() -> None:
    manifest = _sample_manifest()
    reg.validate_v2_session_manifest(manifest)

    row = _sample_v2_row()
    ts = reg.validate_v2_observation_row(row, manifest=manifest, last_committed_tick_msc=-1)
    assert ts == row["tick_server_msc"]

    # Reject duplicate / non-monotonic tick
    with pytest.raises(reg.RecorderContractError, match="NON_MONOTONIC_OR_DUPLICATE_TICK"):
        reg.validate_v2_observation_row(row, manifest=manifest, last_committed_tick_msc=ts)

    # Reject slow capture > 100ms
    slow_row = _sample_v2_row(tick_msc=ts + 1000)
    slow_row["calc_duration_us"] = 150_000
    with pytest.raises(reg.RecorderContractError, match="CAPTURE_DURATION_EXCEEDED"):
        reg.validate_v2_observation_row(slow_row, manifest=manifest, last_committed_tick_msc=ts)

    # Reject causal violation (feature available before profile complete)
    bad_causal = _sample_v2_row(tick_msc=ts + 1000)
    bad_causal["feature_available_utc_msc"] = bad_causal["profile_complete_utc_msc"] - 1
    with pytest.raises(reg.RecorderContractError, match="CAUSAL_FEATURE_AVAILABILITY_VIOLATION"):
        reg.validate_v2_observation_row(bad_causal, manifest=manifest, last_committed_tick_msc=ts)


def test_dataset_registry_blocks_v1_and_unauthorized_datasets_before_load(tmp_path: Path) -> None:
    registry = reg.DatasetRegistry()
    v1 = registry.get(reg.V1_HISTORICAL_DATASET_ID)
    assert v1.classification == reg.CLASS_HISTORICAL_EVIDENCE_ONLY
    assert v1.row_count == 54162

    dummy_csv = tmp_path / "dummy.csv"
    dummy_csv.write_text("a,b\n1,2\n", encoding="utf-8")

    for purpose in ("TRAINING", "CALIBRATION", "VALIDATION"):
        with pytest.raises(reg.DatasetAuthorizationError, match="DATASET_HISTORICAL_ONLY"):
            registry.load_authorized_csv(reg.V1_HISTORICAL_DATASET_ID, dummy_csv, purpose)

    with pytest.raises(reg.DatasetAuthorizationError, match="UNREGISTERED_DATASET"):
        registry.load_authorized_csv("UNKNOWN_DATASET", dummy_csv, "TRAINING")


def test_recorder_and_python_timestamp_compatibility() -> None:
    drift = reg.verify_recorder_and_python_timestamp_compatibility(
        recorder_tick_server_msc=1796742507000,
        python_reference_tick_utc_iso="2026-12-08T15:08:27+00:00",
        python_offset_seconds=0,
    )
    assert drift < 1.0

    with pytest.raises(reg.RecorderContractError, match="TIMESTAMP_BASIS_INCOMPATIBLE"):
        reg.verify_recorder_and_python_timestamp_compatibility(
            recorder_tick_server_msc=1796742507000 + 7_200_000,
            python_reference_tick_utc_iso="2026-12-08T15:08:27+00:00",
            python_offset_seconds=0,
        )


def test_immutable_model_artifact_persistence_and_tamper_detection(tmp_path: Path) -> None:
    registry = reg.DatasetRegistry()
    registry.register(
        reg.DatasetRecord(
            dataset_id="PV_V2_SYNTHETIC_TEST",
            classification=reg.CLASS_V2_AUTHORIZED_RESEARCH,
            schema_version="PV_MEMORY_V2",
            symbol="XAUUSD",
            timeframe="PERIOD_M1",
            sha256="synthetic_sha",
            size_bytes=1024,
            row_count=100,
            date_range=("2026-12-08T00:00:00Z", "2026-12-08T01:00:00Z"),
            training_authorized=True,
            calibration_authorized=True,
            validation_authorized=False,
        )
    )

    rng = np.random.default_rng(7)
    X = rng.normal(size=(30, 4))
    y = rng.normal(size=(30, 2))
    model = RandomForestRegressor(n_estimators=5, random_state=42).fit(X, y)

    artifact_dir = tmp_path / "artifacts" / "run_001"
    reg.save_immutable_model_artifact(
        artifact_dir=artifact_dir,
        model=model,
        feature_names=["f1", "f2", "f3", "f4"],
        feature_schema_fingerprint="schema_fp_123",
        dataset_id="PV_V2_SYNTHETIC_TEST",
        registry=registry,
        source_dataset_hashes={"v2_obs": "synthetic_sha"},
        train_boundary={"start": 0, "end": 20},
        calibration_boundary={"start": 20, "end": 30},
        hyperparameters={"n_estimators": 5, "random_state": 42},
        calibration_stats={"buy_mae": 0.1, "sell_mae": 0.12},
    )

    loaded_model, meta = reg.load_and_verify_model_artifact(artifact_dir)
    assert meta["dataset_authorization_id"] == "PV_V2_SYNTHETIC_TEST"
    assert "scikit_learn" in meta["dependency_versions"]
    assert loaded_model.predict(X[:1]).shape == (1, 2)

    # Tamper with persisted model bytes -> must fail closed!
    (artifact_dir / "models.joblib").write_bytes(b"corrupted_model_bytes")
    with pytest.raises(reg.ArtifactIntegrityError, match="ARTIFACT_SHA256_MISMATCH"):
        reg.load_and_verify_model_artifact(artifact_dir)
