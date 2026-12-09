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
    csv_path = tmp_path / "synthetic_v2.csv"
    csv_path.write_text("col1\n1\n", encoding="utf-8")

    registry = reg.DatasetRegistry()
    registry.register(
        reg.DatasetRecord(
            dataset_id="PV_V2_SYNTHETIC_TEST",
            classification=reg.CLASS_V2_AUTHORIZED_RESEARCH,
            schema_version="PV_MEMORY_V2",
            symbol="XAUUSD",
            timeframe="PERIOD_M1",
            sha256="synthetic_sha",
            size_bytes=csv_path.stat().st_size,
            row_count=100,
            date_range=("2026-12-08T00:00:00Z", "2026-12-08T01:00:00Z"),
            training_authorized=True,
            calibration_authorized=True,
            validation_authorized=False,
            canonical_path=csv_path,
            config_fingerprint="cfg_fp_synthetic",
            session_id="sess_synthetic",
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


def test_registry_file_binding_substitution_checksum_and_replacement(tmp_path: Path) -> None:
    import hashlib

    registry = reg.DatasetRegistry()
    csv_path = tmp_path / "v2_obs.csv"
    csv_path.write_text("col1,col2\n1,2\n", encoding="utf-8")
    actual_sha = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    actual_size = csv_path.stat().st_size

    # Inconsistent flags (HISTORICAL_EVIDENCE_ONLY with training_authorized=True) must fail.
    with pytest.raises(reg.DatasetAuthorizationError, match="INCONSISTENT_AUTHORIZATION_FLAGS"):
        registry.register(
            reg.DatasetRecord(
                dataset_id="BAD_HIST",
                classification=reg.CLASS_HISTORICAL_EVIDENCE_ONLY,
                schema_version="PV_MEMORY_V1",
                symbol="XAUUSD",
                timeframe="PERIOD_M1",
                sha256=actual_sha,
                size_bytes=actual_size,
                row_count=1,
                date_range=("a", "b"),
                training_authorized=True,
                calibration_authorized=False,
                validation_authorized=False,
            )
        )

    rec = reg.DatasetRecord(
        dataset_id="PV_V2_BOUND_TEST",
        classification=reg.CLASS_V2_AUTHORIZED_RESEARCH,
        schema_version="PV_MEMORY_V2",
        symbol="XAUUSD",
        timeframe="PERIOD_M1",
        sha256=actual_sha,
        size_bytes=actual_size,
        row_count=1,
        date_range=("2026-12-08T00:00:00Z", "2026-12-08T00:01:00Z"),
        training_authorized=True,
        calibration_authorized=True,
        validation_authorized=False,
        canonical_path=csv_path,
        config_fingerprint="cfg_fp_1",
        session_id="sess_1",
    )
    registry.register(rec)

    # Silent replacement of existing authority record must fail.
    with pytest.raises(reg.DatasetAuthorizationError, match="DATASET_ALREADY_REGISTERED"):
        registry.register(rec)

    # Path substitution must fail.
    alt_path = tmp_path / "other.csv"
    alt_path.write_bytes(csv_path.read_bytes())
    with pytest.raises(reg.DatasetAuthorizationError, match="DATASET_PATH_SUBSTITUTION"):
        registry.load_authorized_csv("PV_V2_BOUND_TEST", alt_path, "TRAINING")

    # Valid path + hash loads cleanly.
    df = registry.load_authorized_csv("PV_V2_BOUND_TEST", csv_path, "TRAINING")
    assert len(df) == 1

    # Checksum/size tamper must fail.
    csv_path.write_text("col1,col2\n9,9\n", encoding="utf-8")
    with pytest.raises(reg.DatasetAuthorizationError, match="DATASET_SHA256_MISMATCH"):
        registry.load_authorized_csv("PV_V2_BOUND_TEST", csv_path, "TRAINING")


def test_timestamp_precision_clock_jump_and_second_boundary() -> None:
    manifest = _sample_manifest()

    # Second-boundary crossing with conservative upper bound passes.
    boundary_row = _sample_v2_row(tick_msc=1796742507900)
    boundary_row["capture_start_utc_msc"] = 1796742507000
    boundary_row["calc_duration_us"] = 25000  # 25ms
    boundary_row["profile_complete_utc_msc"] = 1796742508999
    boundary_row["feature_available_utc_msc"] = 1796742508999
    assert reg.validate_v2_observation_row(boundary_row, manifest=manifest) == 1796742507900

    # Clock jump backwards fails.
    jump_row = _sample_v2_row()
    jump_row["profile_complete_utc_msc"] = jump_row["capture_start_utc_msc"] - 1000
    with pytest.raises(reg.RecorderContractError, match="CAUSAL_FEATURE_AVAILABILITY_VIOLATION"):
        reg.validate_v2_observation_row(jump_row, manifest=manifest)

    # Feature availability preceding capture_start + ceil(calc_us / 1000) fails.
    early_row = _sample_v2_row()
    early_row["calc_duration_us"] = 50_000  # 50ms
    early_row["profile_complete_utc_msc"] = early_row["capture_start_utc_msc"] + 10
    early_row["feature_available_utc_msc"] = early_row["capture_start_utc_msc"] + 10
    with pytest.raises(reg.RecorderContractError, match="FEATURE_AVAILABILITY_PRECEDES_CALCULATION"):
        reg.validate_v2_observation_row(early_row, manifest=manifest)


def test_reconcile_v2_csv_tail_and_watermark_restart_safety(tmp_path: Path) -> None:
    csv_path = tmp_path / "obs_v2.csv"
    wm_path = tmp_path / "obs_v2.watermark"
    hdr = ",".join(reg.V2_OBSERVATION_COLUMNS)
    row1 = ",".join(
        str(_sample_v2_row(10000)[c]) for c in reg.V2_OBSERVATION_COLUMNS
    )
    row2 = ",".join(
        str(_sample_v2_row(20000)[c]) for c in reg.V2_OBSERVATION_COLUMNS
    )
    csv_path.write_text(f"{hdr}\n{row1}\n{row2}\n", encoding="utf-8")
    wm_path.write_text("10000\n", encoding="utf-8")

    # Crash between CSV flush (20000) and watermark update (10000) advances watermark.
    assert reg.reconcile_v2_csv_tail_and_watermark(csv_path, wm_path) == 20000
    assert wm_path.read_text(encoding="utf-8").strip() == "20000"

    # Watermark ahead of CSV tail fails closed.
    wm_path.write_text("30000\n", encoding="utf-8")
    with pytest.raises(reg.RecorderContractError, match="WATERMARK_AHEAD_OF_CSV_TAIL"):
        reg.reconcile_v2_csv_tail_and_watermark(csv_path, wm_path)

    # Corrupt watermark fails closed.
    wm_path.write_text("NOT_A_NUMBER\n", encoding="utf-8")
    with pytest.raises(reg.RecorderContractError, match="CORRUPT_WATERMARK"):
        reg.reconcile_v2_csv_tail_and_watermark(csv_path, wm_path)

    # Incomplete final record lacking newline fails closed.
    wm_path.write_text("20000\n", encoding="utf-8")
    csv_path.write_text(f"{hdr}\n{row1}\n{row2}", encoding="utf-8")
    with pytest.raises(reg.RecorderContractError, match="INCOMPLETE_FINAL_CSV_RECORD"):
        reg.reconcile_v2_csv_tail_and_watermark(csv_path, wm_path)

    # Short-column tail (< 31 cols) fails closed.
    csv_path.write_text(f"{hdr}\nPV_MEMORY_V2,short,row\n", encoding="utf-8")
    with pytest.raises(reg.RecorderContractError, match="CORRUPT_CSV_TAIL_COLUMN_COUNT"):
        reg.reconcile_v2_csv_tail_and_watermark(csv_path, wm_path)


def test_config_fingerprint_and_manifest_hash_verification(tmp_path: Path) -> None:
    import hashlib

    src = tmp_path / "Recorder_V2.mq5"
    ex5 = tmp_path / "Recorder_V2.ex5"
    src.write_bytes(b"source_bytes")
    ex5.write_bytes(b"ex5_bytes")

    manifest = _sample_manifest()
    manifest["source_sha256"] = hashlib.sha256(src.read_bytes()).hexdigest()
    manifest["ex5_sha256"] = hashlib.sha256(ex5.read_bytes()).hexdigest()

    fp = reg.verify_v2_session_manifest_hashes(manifest, source_path=src, ex5_path=ex5)
    assert len(fp) == 64

    bad_manifest = dict(manifest)
    bad_manifest["bin_count"] = 32
    with pytest.raises(reg.RecorderContractError, match="RECORDER_CONFIG_MISMATCH"):
        reg.verify_v2_session_manifest_hashes(
            bad_manifest,
            source_path=src,
            ex5_path=ex5,
            expected_config_fingerprint=fp,
        )


# Phase E.1-A: Verified dataset byte ingestion


def _make_e1a_registry(
    csv_path: Path,
    expected_rows: int = 2,
) -> Any:
    """Register a synthetic dataset for byte-integrity testing."""
    import hashlib

    raw = csv_path.read_bytes()
    registry = reg.DatasetRegistry()

    registry.register(
        reg.DatasetRecord(
            dataset_id="PV_V2_E1A_SYNTHETIC",
            classification=reg.CLASS_V2_AUTHORIZED_RESEARCH,
            schema_version="PV_MEMORY_V2",
            symbol="XAUUSD",
            timeframe="PERIOD_M1",
            sha256=hashlib.sha256(raw).hexdigest(),
            size_bytes=len(raw),
            row_count=expected_rows,
            date_range=(
                "2026-12-08T00:00:00Z",
                "2026-12-08T01:00:00Z",
            ),
            training_authorized=True,
            calibration_authorized=False,
            validation_authorized=False,
            canonical_path=csv_path,
            config_fingerprint="synthetic_config",
            session_id="synthetic_session",
        )
    )

    return registry


def test_e1a_verified_bytes_are_parsed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A changed disk file must not replace verified in-memory bytes."""
    import io

    csv_path = tmp_path / "synthetic.csv"
    csv_path.write_bytes(b"a,b\n1,2\n3,4\n")

    registry = _make_e1a_registry(csv_path)
    original_read_csv = reg.pd.read_csv

    def mutate_before_parse(
        source: Any,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        csv_path.write_bytes(b"a,b\n9,9\n8,8\n")

        assert isinstance(source, io.BytesIO)

        return original_read_csv(
            source,
            *args,
            **kwargs,
        )

    monkeypatch.setattr(
        reg.pd,
        "read_csv",
        mutate_before_parse,
    )

    df = registry.load_authorized_csv(
        "PV_V2_E1A_SYNTHETIC",
        csv_path,
        "TRAINING",
    )

    assert df["a"].tolist() == [1, 3]
    assert df["b"].tolist() == [2, 4]


def test_e1a_row_count_mismatch_rejected(
    tmp_path: Path,
) -> None:
    """Matching SHA256 alone must not bypass row-count validation."""
    csv_path = tmp_path / "synthetic.csv"
    csv_path.write_bytes(b"a,b\n1,2\n3,4\n")

    registry = _make_e1a_registry(
        csv_path,
        expected_rows=3,
    )

    with pytest.raises(
        reg.DatasetAuthorizationError,
        match="DATASET_ROW_COUNT_MISMATCH",
    ):
        registry.load_authorized_csv(
            "PV_V2_E1A_SYNTHETIC",
            csv_path,
            "TRAINING",
        )


def test_e1a_unauthorized_load_never_reads_bytes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Authorization must happen before reading any dataset bytes."""
    registry = reg.DatasetRegistry()

    def forbidden_read(
        *args: Any,
        **kwargs: Any,
    ) -> bytes:
        pytest.fail(
            "Unauthorized dataset reached file reader"
        )

    monkeypatch.setattr(
        Path,
        "read_bytes",
        forbidden_read,
    )

    with pytest.raises(
        reg.DatasetAuthorizationError,
        match="DATASET_HISTORICAL_ONLY",
    ):
        registry.load_authorized_csv(
            reg.V1_HISTORICAL_DATASET_ID,
            tmp_path / "forbidden.csv",
            "TRAINING",
        )


# Phase E.1-A: Strict V2 snapshot schema validation


def _make_v2_snapshot_bytes(
    rows: list[dict[str, Any]],
) -> bytes:
    """Serialize synthetic V2 observations."""
    import csv
    import io

    buffer = io.StringIO(newline="")

    writer = csv.DictWriter(
        buffer,
        fieldnames=reg.V2_OBSERVATION_COLUMNS,
    )

    writer.writeheader()
    writer.writerows(rows)

    return buffer.getvalue().encode("utf-8")


def _validate_test_snapshot(
    raw_bytes: bytes,
    expected_rows: int = 2,
) -> Any:
    return reg.validate_v2_snapshot_bytes(
        raw_bytes,
        expected_dataset_id="PV_V2_XAUUSD_PERIOD_M1",
        expected_symbol="XAUUSD",
        expected_timeframe="PERIOD_M1",
        expected_row_count=expected_rows,
    )


def test_e1a_valid_v2_snapshot_accepted() -> None:
    rows = [
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ]

    df = _validate_test_snapshot(
        _make_v2_snapshot_bytes(rows)
    )

    assert len(df) == 2
    assert tuple(df.columns) == reg.V2_OBSERVATION_COLUMNS


def test_e1a_invalid_v2_header_rejected() -> None:
    raw = b"a,b\n1,2\n3,4\n"

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SNAPSHOT_HEADER_MISMATCH",
    ):
        _validate_test_snapshot(raw)


def test_e1a_mixed_timeframes_rejected() -> None:
    rows = [
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ]

    rows[1]["timeframe"] = "PERIOD_M3"

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SNAPSHOT_TIMEFRAME_MISMATCH",
    ):
        _validate_test_snapshot(
            _make_v2_snapshot_bytes(rows)
        )


def test_e1a_mixed_dataset_ids_rejected() -> None:
    rows = [
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ]

    rows[1]["dataset_id"] = "UNRELATED_DATASET"

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SNAPSHOT_DATASET_ID_MISMATCH",
    ):
        _validate_test_snapshot(
            _make_v2_snapshot_bytes(rows)
        )


def test_e1a_duplicate_ticks_rejected() -> None:
    rows = [
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742507000),
    ]

    with pytest.raises(
        reg.RecorderContractError,
        match="NON_MONOTONIC_OR_DUPLICATE_TICK",
    ):
        _validate_test_snapshot(
            _make_v2_snapshot_bytes(rows)
        )


def test_e1a_invalid_spread_rejected() -> None:
    rows = [
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ]

    rows[1]["spread_price"] = 99.0

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SNAPSHOT_SPREAD_MISMATCH",
    ):
        _validate_test_snapshot(
            _make_v2_snapshot_bytes(rows)
        )


def test_e1a_torn_snapshot_rejected() -> None:
    raw = _make_v2_snapshot_bytes([
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ])

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SNAPSHOT_INCOMPLETE",
    ):
        _validate_test_snapshot(raw.rstrip(b"\r\n"))


def test_e1a_invalid_formula_rejected() -> None:
    rows = [
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ]

    rows[1]["formula_version"] = "LEGACY_FORMULA"

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SNAPSHOT_FORMULA_MISMATCH",
    ):
        _validate_test_snapshot(
            _make_v2_snapshot_bytes(rows)
        )




# Phase E.1-A: Multi-session provenance validation


def _make_multisession_fixture() -> tuple[
    Any,
    dict[str, dict[str, Any]],
    str,
]:
    """Build two consecutive synthetic recorder sessions."""

    manifest1 = _sample_manifest()

    manifest2 = dict(manifest1)
    manifest2["session_id"] = "synthetic_session_2"
    manifest2["startup_utc"] = "2026-12-08T15:08:28Z"

    rows = [
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ]

    rows[1]["session_id"] = manifest2["session_id"]

    dataframe = _validate_test_snapshot(
        _make_v2_snapshot_bytes(rows)
    )

    manifests = {
        manifest1["session_id"]: manifest1,
        manifest2["session_id"]: manifest2,
    }

    fingerprint = reg.compute_recorder_config_fingerprint(
        manifest1
    )

    return dataframe, manifests, fingerprint


def test_e1a_multisession_provenance_accepted() -> None:
    df, manifests, fingerprint = (
        _make_multisession_fixture()
    )

    counts = reg.validate_v2_session_provenance(
        df,
        manifests=manifests,
        expected_config_fingerprint=fingerprint,
    )

    assert len(counts) == 2
    assert sum(counts.values()) == 2
    assert all(count == 1 for count in counts.values())


def test_e1a_unknown_session_rejected() -> None:
    df, manifests, fingerprint = (
        _make_multisession_fixture()
    )

    df.loc[1, "session_id"] = "unknown_session"

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_UNKNOWN_SESSION",
    ):
        reg.validate_v2_session_provenance(
            df,
            manifests=manifests,
            expected_config_fingerprint=fingerprint,
        )


def test_e1a_session_config_change_rejected() -> None:
    df, manifests, fingerprint = (
        _make_multisession_fixture()
    )

    manifests["synthetic_session_2"]["profile_bars"] = 240

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SESSION_CONFIG_MISMATCH",
    ):
        reg.validate_v2_session_provenance(
            df,
            manifests=manifests,
            expected_config_fingerprint=fingerprint,
        )


def test_e1a_session_bin_count_mismatch_rejected() -> None:
    df, manifests, fingerprint = (
        _make_multisession_fixture()
    )

    df.loc[1, "bin_count"] = 32

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_SESSION_BIN_COUNT_MISMATCH",
    ):
        reg.validate_v2_session_provenance(
            df,
            manifests=manifests,
            expected_config_fingerprint=fingerprint,
        )


def test_e1a_manifest_identity_mismatch_rejected() -> None:
    df, manifests, fingerprint = (
        _make_multisession_fixture()
    )

    manifests["synthetic_session_2"]["session_id"] = (
        "incorrect_session_id"
    )

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_MANIFEST_SESSION_ID_MISMATCH",
    ):
        reg.validate_v2_session_provenance(
            df,
            manifests=manifests,
            expected_config_fingerprint=fingerprint,
        )


def test_e1a_cross_session_duplicate_rejected() -> None:
    df, manifests, fingerprint = (
        _make_multisession_fixture()
    )

    df.loc[1, "tick_server_msc"] = (
        df.loc[0, "tick_server_msc"]
    )

    with pytest.raises(
        reg.RecorderContractError,
        match="NON_MONOTONIC_OR_DUPLICATE_TICK",
    ):
        reg.validate_v2_session_provenance(
            df,
            manifests=manifests,
            expected_config_fingerprint=fingerprint,
        )




# Phase E.1-A: Authorized V2 ingestion integration


def _make_authorized_snapshot_fixture(
    tmp_path: Path,
) -> dict[str, Any]:
    """Create an independently registered synthetic snapshot."""
    import hashlib
    import json

    manifest = _sample_manifest()

    source_hash = hashlib.sha256(
        b"synthetic_recorder_source"
    ).hexdigest()

    ex5_hash = hashlib.sha256(
        b"synthetic_recorder_binary"
    ).hexdigest()

    manifest["source_sha256"] = source_hash
    manifest["ex5_sha256"] = ex5_hash

    manifest_path = tmp_path / "manifest.json"

    manifest_path.write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )

    manifest_hash = hashlib.sha256(
        manifest_path.read_bytes()
    ).hexdigest()

    raw_bytes = _make_v2_snapshot_bytes([
        _sample_v2_row(1796742507000),
        _sample_v2_row(1796742508000),
    ])

    csv_path = tmp_path / "snapshot.csv"
    csv_path.write_bytes(raw_bytes)

    registry = reg.DatasetRegistry()

    registry.register(
        reg.DatasetRecord(
            dataset_id=manifest["dataset_id"],
            classification=reg.CLASS_V2_AUTHORIZED_RESEARCH,
            schema_version="PV_MEMORY_V2",
            symbol="XAUUSD",
            timeframe="PERIOD_M1",
            sha256=hashlib.sha256(raw_bytes).hexdigest(),
            size_bytes=len(raw_bytes),
            row_count=2,
            date_range=(
                "2026-12-08T15:08:27Z",
                "2026-12-08T15:08:28Z",
            ),
            training_authorized=True,
            calibration_authorized=False,
            validation_authorized=False,
            canonical_path=csv_path,
            config_fingerprint=(
                reg.compute_recorder_config_fingerprint(
                    manifest
                )
            ),
            session_id=manifest["session_id"],
        )
    )

    return {
        "registry": registry,
        "dataset_id": manifest["dataset_id"],
        "csv_path": csv_path,
        "purpose": "TRAINING",
        "manifest_paths": {
            manifest["session_id"]: manifest_path,
        },
        "expected_manifest_sha256": {
            manifest["session_id"]: manifest_hash,
        },
        "expected_source_sha256": source_hash,
        "expected_ex5_sha256": ex5_hash,
    }


def test_e1a_authorized_snapshot_integration(
    tmp_path: Path,
) -> None:
    kwargs = _make_authorized_snapshot_fixture(
        tmp_path
    )

    df = reg.load_authorized_v2_snapshot(**kwargs)

    assert len(df) == 2
    assert tuple(df.columns) == reg.V2_OBSERVATION_COLUMNS
    assert set(df["timeframe"]) == {"PERIOD_M1"}


def test_e1a_manifest_tampering_rejected(
    tmp_path: Path,
) -> None:
    kwargs = _make_authorized_snapshot_fixture(
        tmp_path
    )

    manifest_path = next(
        iter(kwargs["manifest_paths"].values())
    )

    with manifest_path.open("ab") as handle:
        handle.write(b"\n")

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_MANIFEST_SHA256_MISMATCH",
    ):
        reg.load_authorized_v2_snapshot(**kwargs)


def test_e1a_snapshot_tampering_rejected(
    tmp_path: Path,
) -> None:
    kwargs = _make_authorized_snapshot_fixture(
        tmp_path
    )

    csv_path = kwargs["csv_path"]

    raw = csv_path.read_bytes()
    modified = raw.replace(
        b"3784.44",
        b"3784.45",
        1,
    )

    assert modified != raw
    assert len(modified) == len(raw)

    csv_path.write_bytes(modified)

    with pytest.raises(
        reg.DatasetAuthorizationError,
        match="DATASET_SHA256_MISMATCH",
    ):
        reg.load_authorized_v2_snapshot(**kwargs)


def test_e1a_wrong_source_identity_rejected(
    tmp_path: Path,
) -> None:
    kwargs = _make_authorized_snapshot_fixture(
        tmp_path
    )

    kwargs["expected_source_sha256"] = "a" * 64

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_MANIFEST_SOURCE_HASH_MISMATCH",
    ):
        reg.load_authorized_v2_snapshot(**kwargs)


def test_e1a_wrong_ex5_identity_rejected(
    tmp_path: Path,
) -> None:
    kwargs = _make_authorized_snapshot_fixture(
        tmp_path
    )

    kwargs["expected_ex5_sha256"] = "b" * 64

    with pytest.raises(
        reg.RecorderContractError,
        match="V2_MANIFEST_EX5_HASH_MISMATCH",
    ):
        reg.load_authorized_v2_snapshot(**kwargs)


def test_e1a_unauthorized_purpose_rejected(
    tmp_path: Path,
) -> None:
    kwargs = _make_authorized_snapshot_fixture(
        tmp_path
    )

    kwargs["purpose"] = "VALIDATION"

    with pytest.raises(
        reg.DatasetAuthorizationError,
        match="DATASET_NOT_AUTHORIZED_FOR_VALIDATION",
    ):
        reg.load_authorized_v2_snapshot(**kwargs)


def test_e1a_missing_manifest_trust_rejected(
    tmp_path: Path,
) -> None:
    kwargs = _make_authorized_snapshot_fixture(
        tmp_path
    )

    kwargs["expected_manifest_sha256"] = {}

    with pytest.raises(
        reg.DatasetAuthorizationError,
        match="V2_MANIFEST_TRUST_SET_MISMATCH",
    ):
        reg.load_authorized_v2_snapshot(**kwargs)
