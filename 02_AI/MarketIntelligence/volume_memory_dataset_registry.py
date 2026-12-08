"""
PulseViper Quantum Brain — Phase D
Dataset Authority Registry, Recorder V2 Contract Validators, and Immutable Model Artifacts.

Covers D.1-D.7 and D.11 without touching V1 historical data or R03/C04 artifacts.
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

import joblib
import numpy as np
import pandas as pd
import sklearn


V1_HISTORICAL_DATASET_ID = "PV_V1_XAUUSD_PERIOD_M1"
V1_HISTORICAL_SHA256 = "842d1e9380fc171f83fd666f41e86cf4ddfc7c23bdbd00024e42c6531ca3906f"
V1_HISTORICAL_SIZE_BYTES = 118087538
V1_HISTORICAL_ROW_COUNT = 54162
V1_HISTORICAL_DATE_RANGE_LOCAL = ("2026-10-29 21:35:24", "2026-11-01 14:31:27")

CLASS_HISTORICAL_EVIDENCE_ONLY = "HISTORICAL_EVIDENCE_ONLY"
CLASS_V2_AUTHORIZED_RESEARCH = "V2_AUTHORIZED_RESEARCH"
CLASS_V2_COLLECTION_ONLY = "V2_COLLECTION_ONLY"

DEFAULT_MAX_CAPTURE_DURATION_MS = 100
DEFAULT_MAX_TICK_AGE_SECONDS = 180
DEFAULT_MAX_FUTURE_SKEW_SECONDS = 5

V2_OBSERVATION_COLUMNS = (
    "schema_version",
    "formula_version",
    "session_id",
    "dataset_id",
    "tick_event_msc",
    "capture_start_utc_msc",
    "profile_complete_utc_msc",
    "calc_duration_us",
    "feature_available_utc_msc",
    "tick_server_msc",
    "symbol",
    "timeframe",
    "bar_time",
    "source_bar_count",
    "bid",
    "ask",
    "spread_price",
    "buy_pct_est",
    "sell_pct_est",
    "delta_pp_est",
    "poc_price",
    "vah_price",
    "val_price",
    "profile_min",
    "profile_step",
    "bin_count",
    "peak_activity",
    "total_activity",
    "buy_bins",
    "sell_bins",
    "volume_bins",
)

MANIFEST_REQUIRED_FIELDS = (
    "schema_version",
    "recorder_version",
    "data_schema_version",
    "session_id",
    "dataset_id",
    "startup_utc",
    "symbol",
    "timeframe",
    "profile_bars",
    "bin_count",
    "include_current_bar",
    "sample_seconds",
    "timestamp_authority",
    "max_capture_duration_ms",
    "source_sha256",
    "ex5_sha256",
)


class DatasetAuthorizationError(RuntimeError):
    """Raised when an unauthorized or historical-only dataset is requested."""


class RecorderContractError(ValueError):
    """Raised when a V2 recorder observation, quote, history, or manifest violates contract."""


class ArtifactIntegrityError(RuntimeError):
    """Raised when an immutable model artifact fails SHA256 or metadata verification."""


@dataclass(frozen=True)
class DatasetRecord:
    dataset_id: str
    classification: str
    schema_version: str
    symbol: str
    timeframe: str
    sha256: str
    size_bytes: int
    row_count: int
    date_range: tuple[str, str]
    training_authorized: bool
    calibration_authorized: bool
    validation_authorized: bool
    canonical_path: Path | None = None
    config_fingerprint: str = ""
    session_id: str = ""
    notes: str = ""


class DatasetRegistry:
    """Fail-closed registry governing which VolumeMemory datasets may be loaded."""

    def __init__(self) -> None:
        self._records: dict[str, DatasetRecord] = {}
        self.register(
            DatasetRecord(
                dataset_id=V1_HISTORICAL_DATASET_ID,
                classification=CLASS_HISTORICAL_EVIDENCE_ONLY,
                schema_version="PV_MEMORY_V1",
                symbol="XAUUSD",
                timeframe="PERIOD_M1",
                sha256=V1_HISTORICAL_SHA256,
                size_bytes=V1_HISTORICAL_SIZE_BYTES,
                row_count=V1_HISTORICAL_ROW_COUNT,
                date_range=V1_HISTORICAL_DATE_RANGE_LOCAL,
                training_authorized=False,
                calibration_authorized=False,
                validation_authorized=False,
                notes="Preserved unmodified V1 CSV; excluded from new training/calibration/validation.",
            )
        )

    @staticmethod
    def _validate_record_consistency(record: DatasetRecord) -> None:
        if record.classification in {CLASS_HISTORICAL_EVIDENCE_ONLY, CLASS_V2_COLLECTION_ONLY}:
            if record.training_authorized or record.calibration_authorized or record.validation_authorized:
                raise DatasetAuthorizationError(
                    f"INCONSISTENT_AUTHORIZATION_FLAGS:{record.dataset_id}:{record.classification}"
                )
        elif record.classification == CLASS_V2_AUTHORIZED_RESEARCH:
            if record.schema_version != "PV_MEMORY_V2":
                raise DatasetAuthorizationError(f"INVALID_V2_SCHEMA:{record.dataset_id}")
            if record.canonical_path is None or not record.config_fingerprint or not record.session_id:
                raise DatasetAuthorizationError(
                    f"MISSING_V2_PROVENANCE:{record.dataset_id}"
                )
        else:
            raise DatasetAuthorizationError(f"UNKNOWN_CLASSIFICATION:{record.classification}")

    def register(self, record: DatasetRecord) -> None:
        if record.dataset_id in self._records:
            raise DatasetAuthorizationError(f"DATASET_ALREADY_REGISTERED:{record.dataset_id}")
        self._validate_record_consistency(record)
        self._records[record.dataset_id] = record

    def get(self, dataset_id: str) -> DatasetRecord:
        if dataset_id not in self._records:
            raise DatasetAuthorizationError(f"UNREGISTERED_DATASET:{dataset_id}")
        return self._records[dataset_id]

    def authorize_dataset(self, dataset_id: str, purpose: str) -> DatasetRecord:
        record = self.get(dataset_id)
        self._validate_record_consistency(record)
        norm_purpose = purpose.strip().upper()
        if norm_purpose == "HISTORICAL_INSPECTION":
            return record
        if record.classification == CLASS_HISTORICAL_EVIDENCE_ONLY:
            raise DatasetAuthorizationError(
                f"DATASET_HISTORICAL_ONLY:{dataset_id}:purpose={norm_purpose}"
            )
        if norm_purpose == "TRAINING" and not record.training_authorized:
            raise DatasetAuthorizationError(f"DATASET_NOT_AUTHORIZED_FOR_TRAINING:{dataset_id}")
        if norm_purpose == "CALIBRATION" and not record.calibration_authorized:
            raise DatasetAuthorizationError(f"DATASET_NOT_AUTHORIZED_FOR_CALIBRATION:{dataset_id}")
        if norm_purpose == "VALIDATION" and not record.validation_authorized:
            raise DatasetAuthorizationError(f"DATASET_NOT_AUTHORIZED_FOR_VALIDATION:{dataset_id}")
        if norm_purpose not in {"TRAINING", "CALIBRATION", "VALIDATION", "COLLECTION"}:
            raise DatasetAuthorizationError(f"UNKNOWN_DATASET_PURPOSE:{norm_purpose}")
        return record

    def verify_dataset_file(self, record: DatasetRecord, path: Path) -> None:
        if record.canonical_path is None:
            raise DatasetAuthorizationError(f"DATASET_MISSING_CANONICAL_PATH:{record.dataset_id}")
        if path.resolve() != record.canonical_path.resolve():
            raise DatasetAuthorizationError(
                f"DATASET_PATH_SUBSTITUTION:expected={record.canonical_path.resolve()}:actual={path.resolve()}"
            )
        if not path.is_file():
            raise DatasetAuthorizationError(f"DATASET_FILE_MISSING:{path}")
        actual_size = path.stat().st_size
        if actual_size != record.size_bytes:
            raise DatasetAuthorizationError(
                f"DATASET_SIZE_MISMATCH:expected={record.size_bytes}:actual={actual_size}"
            )
        actual_sha = _sha256_file(path)
        if actual_sha != record.sha256:
            raise DatasetAuthorizationError(
                f"DATASET_SHA256_MISMATCH:expected={record.sha256}:actual={actual_sha}"
            )

    def load_authorized_csv(self, dataset_id: str, path: Path, purpose: str) -> pd.DataFrame:
        record = self.authorize_dataset(dataset_id, purpose)
        self.verify_dataset_file(record, path)
        return pd.read_csv(path)


def validate_quote_freshness_and_geometry(
    *,
    tick_time_msc: int,
    now_utc_msc: int,
    bid: float,
    ask: float,
    max_tick_age_seconds: int = DEFAULT_MAX_TICK_AGE_SECONDS,
    max_future_skew_seconds: int = DEFAULT_MAX_FUTURE_SKEW_SECONDS,
) -> float:
    if tick_time_msc <= 0 or now_utc_msc <= 0:
        raise RecorderContractError("INVALID_TICK_OR_CLOCK_TIMESTAMP")
    if not (math.isfinite(bid) and math.isfinite(ask)) or bid <= 0.0 or ask <= 0.0 or ask < bid:
        raise RecorderContractError(f"INVALID_BID_ASK_GEOMETRY:bid={bid}:ask={ask}")
    age_seconds = (float(now_utc_msc) - float(tick_time_msc)) / 1000.0
    if age_seconds > float(max_tick_age_seconds):
        raise RecorderContractError(f"STALE_QUOTE:age_seconds={age_seconds:.3f}")
    if age_seconds < -float(max_future_skew_seconds):
        raise RecorderContractError(f"FUTURE_DATED_QUOTE:age_seconds={age_seconds:.3f}")
    return age_seconds


def validate_ohlc_history(bars: Iterable[Mapping[str, float]], expected_count: int) -> int:
    bar_list = list(bars)
    if len(bar_list) != expected_count:
        raise RecorderContractError(
            f"INCOMPLETE_HISTORY:expected={expected_count}:actual={len(bar_list)}"
        )
    for idx, bar in enumerate(bar_list):
        o = float(bar["open"])
        h = float(bar["high"])
        l = float(bar["low"])
        c = float(bar["close"])
        if not all(math.isfinite(v) and v > 0.0 for v in (o, h, l, c)):
            raise RecorderContractError(f"INVALID_BAR_PRICE:index={idx}")
        if h < max(o, c, l) or l > min(o, c, h):
            raise RecorderContractError(f"INVALID_OHLC_GEOMETRY:index={idx}")
    return len(bar_list)


def validate_v2_session_manifest(manifest: Mapping[str, Any]) -> None:
    missing = [k for k in MANIFEST_REQUIRED_FIELDS if k not in manifest]
    if missing:
        raise RecorderContractError(f"MANIFEST_MISSING_FIELDS:{','.join(missing)}")
    if manifest["schema_version"] != "PV_RECORDER_MANIFEST_V2":
        raise RecorderContractError("MANIFEST_INVALID_SCHEMA_VERSION")
    if manifest["data_schema_version"] != "PV_MEMORY_V2":
        raise RecorderContractError("MANIFEST_INVALID_DATA_SCHEMA_VERSION")
    if int(manifest["profile_bars"]) < 30 or int(manifest["bin_count"]) < 16:
        raise RecorderContractError("MANIFEST_INVALID_PROFILE_PARAMETERS")
    if int(manifest["max_capture_duration_ms"]) <= 0:
        raise RecorderContractError("MANIFEST_INVALID_CAPTURE_DURATION_POLICY")


def validate_v2_observation_row(
    row: Mapping[str, Any],
    *,
    manifest: Mapping[str, Any] | None = None,
    last_committed_tick_msc: int = -1,
    max_capture_duration_ms: int = DEFAULT_MAX_CAPTURE_DURATION_MS,
) -> int:
    missing = [col for col in V2_OBSERVATION_COLUMNS if col not in row]
    if missing:
        raise RecorderContractError(f"V2_ROW_MISSING_COLUMNS:{','.join(missing)}")
    if row["schema_version"] != "PV_MEMORY_V2":
        raise RecorderContractError("V2_ROW_INVALID_SCHEMA")

    tick_event_msc = int(row["tick_event_msc"])
    capture_start = int(row["capture_start_utc_msc"])
    profile_complete = int(row["profile_complete_utc_msc"])
    calc_us = int(row["calc_duration_us"])
    feature_avail = int(row["feature_available_utc_msc"])
    tick_server_msc = int(row["tick_server_msc"])
    source_bars = int(row["source_bar_count"])

    if tick_server_msc <= last_committed_tick_msc:
        raise RecorderContractError(
            f"NON_MONOTONIC_OR_DUPLICATE_TICK:tick={tick_server_msc}:last={last_committed_tick_msc}"
        )
    if calc_us < 0 or (calc_us / 1000.0) > float(max_capture_duration_ms):
        raise RecorderContractError(f"CAPTURE_DURATION_EXCEEDED:calc_us={calc_us}")
    if profile_complete < capture_start or feature_avail < profile_complete:
        raise RecorderContractError("CAUSAL_FEATURE_AVAILABILITY_VIOLATION")
    calc_ms_ceil = math.ceil(calc_us / 1000.0)
    if feature_avail < capture_start + calc_ms_ceil:
        raise RecorderContractError("FEATURE_AVAILABILITY_PRECEDES_CALCULATION")

    if manifest is not None:
        if row["session_id"] != manifest["session_id"]:
            raise RecorderContractError("SESSION_ID_MISMATCH")
        if row["dataset_id"] != manifest["dataset_id"]:
            raise RecorderContractError("DATASET_ID_MISMATCH")
        if row["symbol"] != manifest["symbol"]:
            raise RecorderContractError("SYMBOL_MISMATCH")
        if row["timeframe"] != manifest["timeframe"]:
            raise RecorderContractError("TIMEFRAME_MISMATCH")
        if source_bars != int(manifest["profile_bars"]):
            raise RecorderContractError("SOURCE_BAR_COUNT_MISMATCH")

    return tick_server_msc


def verify_recorder_and_python_timestamp_compatibility(
    *,
    recorder_tick_server_msc: int,
    python_reference_tick_utc_iso: str,
    python_offset_seconds: int,
    max_drift_seconds: float = 5.0,
) -> float:
    py_utc_sec = datetime.fromisoformat(
        python_reference_tick_utc_iso.replace("Z", "+00:00")
    ).timestamp()
    expected_server_sec = py_utc_sec + float(python_offset_seconds)
    recorder_sec = float(recorder_tick_server_msc) / 1000.0
    drift = abs(recorder_sec - expected_server_sec)
    if drift > max_drift_seconds:
        raise RecorderContractError(
            f"TIMESTAMP_BASIS_INCOMPATIBLE:drift_s={drift:.3f}:offset_s={python_offset_seconds}"
        )
    return drift


def compute_recorder_config_fingerprint(manifest: Mapping[str, Any]) -> str:
    config_payload = {
        "formula_version": str(manifest.get("formula_version", "OHLC_TICK_RANGE_V4_EST")),
        "timeframe": str(manifest["timeframe"]),
        "profile_bars": int(manifest["profile_bars"]),
        "bin_count": int(manifest["bin_count"]),
        "include_current_bar": bool(manifest["include_current_bar"]),
        "sample_seconds": int(manifest["sample_seconds"]),
        "timestamp_authority": str(manifest["timestamp_authority"]),
        "max_capture_duration_ms": int(manifest["max_capture_duration_ms"]),
    }
    return hashlib.sha256(
        json.dumps(config_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def verify_v2_session_manifest_hashes(
    manifest: Mapping[str, Any],
    *,
    source_path: Path,
    ex5_path: Path,
    expected_config_fingerprint: str | None = None,
) -> str:
    validate_v2_session_manifest(manifest)
    if not source_path.is_file() or not ex5_path.is_file():
        raise RecorderContractError("RECORDER_BINARY_OR_SOURCE_MISSING")
    actual_source_sha = _sha256_file(source_path)
    actual_ex5_sha = _sha256_file(ex5_path)
    if str(manifest["source_sha256"]) != actual_source_sha:
        raise RecorderContractError("RECORDER_SOURCE_SHA256_MISMATCH")
    if str(manifest["ex5_sha256"]) != actual_ex5_sha:
        raise RecorderContractError("RECORDER_EX5_SHA256_MISMATCH")
    fingerprint = compute_recorder_config_fingerprint(manifest)
    if expected_config_fingerprint is not None and fingerprint != expected_config_fingerprint:
        raise RecorderContractError(
            f"RECORDER_CONFIG_MISMATCH:expected={expected_config_fingerprint}:actual={fingerprint}"
        )
    return fingerprint


def reconcile_v2_csv_tail_and_watermark(csv_path: Path, watermark_path: Path) -> int:
    wm_tick = -1
    if watermark_path.is_file():
        raw = watermark_path.read_text(encoding="utf-8").strip()
        if not raw.isdigit() or int(raw) <= 0:
            raise RecorderContractError(f"CORRUPT_WATERMARK:{watermark_path}")
        wm_tick = int(raw)

    tail_tick = -1
    if csv_path.is_file() and csv_path.stat().st_size > 0:
        raw_bytes = csv_path.read_bytes()
        if not raw_bytes.endswith((b"\n", b"\r")):
            raise RecorderContractError(f"INCOMPLETE_FINAL_CSV_RECORD:{csv_path}")
        lines = [ln.strip() for ln in raw_bytes.decode("utf-8").splitlines() if ln.strip()]
        if len(lines) > 1:
            last_cols = lines[-1].split(",")
            if len(last_cols) != len(V2_OBSERVATION_COLUMNS):
                raise RecorderContractError(
                    f"CORRUPT_CSV_TAIL_COLUMN_COUNT:expected={len(V2_OBSERVATION_COLUMNS)}:actual={len(last_cols)}"
                )
            if last_cols[0] != "PV_MEMORY_V2" or not last_cols[9].strip().isdigit():
                raise RecorderContractError(f"CORRUPT_CSV_TAIL:{csv_path}")
            tail_tick = int(last_cols[9].strip())

    if wm_tick > 0 and tail_tick <= 0:
        raise RecorderContractError(
            f"WATERMARK_WITHOUT_CSV_DATA:wm={wm_tick}"
        )
    if wm_tick > 0 and tail_tick > 0 and wm_tick > tail_tick:
        raise RecorderContractError(
            f"WATERMARK_AHEAD_OF_CSV_TAIL:wm={wm_tick}:tail={tail_tick}"
        )
    reconciled = max(wm_tick, tail_tick)
    if tail_tick > wm_tick and tail_tick > 0:
        watermark_path.write_text(f"{tail_tick}\n", encoding="utf-8")
    return reconciled


def verify_v2_runtime_session(
    *,
    session_dir: Path,
    csv_path: Path,
    source_path: Path,
    ex5_path: Path,
) -> dict[str, Any]:
    """Verify live V2 recorder session manifest, 31-col CSV invariants, and hashes."""
    import csv as csv_mod

    manifest_path = session_dir / "manifest.json"
    if not manifest_path.is_file() or not csv_path.is_file():
        raise RecorderContractError("V2_RUNTIME_SESSION_FILES_MISSING")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    validate_v2_session_manifest(manifest)

    actual_source_sha = _sha256_file(source_path)
    actual_ex5_sha = _sha256_file(ex5_path)
    config_fp = compute_recorder_config_fingerprint(manifest)

    last_tick = -1
    durations_us: list[int] = []
    row_count = 0
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv_mod.DictReader(handle)
        if reader.fieldnames is None or tuple(reader.fieldnames) != V2_OBSERVATION_COLUMNS:
            raise RecorderContractError(
                f"V2_CSV_HEADER_MISMATCH:actual={reader.fieldnames}"
            )
        for row in reader:
            if None in row or len(row) != len(V2_OBSERVATION_COLUMNS):
                raise RecorderContractError("V2_CSV_ROW_COLUMN_COUNT_MISMATCH")
            last_tick = validate_v2_observation_row(
                row,
                manifest=manifest,
                last_committed_tick_msc=last_tick,
                max_capture_duration_ms=int(manifest["max_capture_duration_ms"]),
            )
            validate_quote_freshness_and_geometry(
                tick_time_msc=int(row["tick_server_msc"]),
                now_utc_msc=int(row["feature_available_utc_msc"]),
                bid=float(row["bid"]),
                ask=float(row["ask"]),
            )
            durations_us.append(int(row["calc_duration_us"]))
            row_count += 1

    stats_path = session_dir / "stats.json"
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.is_file() else {}

    return {
        "session_id": manifest["session_id"],
        "dataset_id": manifest["dataset_id"],
        "config_fingerprint": config_fp,
        "source_sha256": actual_source_sha,
        "ex5_sha256": actual_ex5_sha,
        "csv_rows": row_count,
        "last_tick_msc": last_tick,
        "calc_duration_us_min": min(durations_us) if durations_us else None,
        "calc_duration_us_median": float(np.median(durations_us)) if durations_us else None,
        "calc_duration_us_max": max(durations_us) if durations_us else None,
        "stats": stats,
    }


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def save_immutable_model_artifact(
    *,
    artifact_dir: Path,
    model: Any,
    feature_names: list[str],
    feature_schema_fingerprint: str,
    dataset_id: str,
    registry: DatasetRegistry,
    source_dataset_hashes: Mapping[str, str],
    train_boundary: Mapping[str, Any],
    calibration_boundary: Mapping[str, Any],
    hyperparameters: Mapping[str, Any],
    calibration_stats: Mapping[str, Any],
) -> Path:
    registry.authorize_dataset(dataset_id, "TRAINING")
    if artifact_dir.exists() and any(artifact_dir.iterdir()):
        raise ArtifactIntegrityError(f"IMMUTABLE_ARTIFACT_DIR_EXISTS:{artifact_dir}")
    artifact_dir.mkdir(parents=True, exist_ok=True)

    model_path = artifact_dir / "models.joblib"
    joblib.dump(model, model_path)
    model_sha256 = _sha256_file(model_path)

    metadata: dict[str, Any] = {
        "schema": "PV_IMMUTABLE_MODEL_ARTIFACT_V2",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "model_sha256": model_sha256,
        "feature_names": list(feature_names),
        "feature_dimensions": len(feature_names),
        "feature_schema_fingerprint": feature_schema_fingerprint,
        "dataset_authorization_id": dataset_id,
        "source_dataset_hashes": dict(source_dataset_hashes),
        "train_boundary": dict(train_boundary),
        "calibration_boundary": dict(calibration_boundary),
        "hyperparameters": dict(hyperparameters),
        "calibration_stats": dict(calibration_stats),
        "dependency_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__,
        },
        "trading_enabled": False,
    }

    metadata_path = artifact_dir / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True), encoding="utf-8")
    return artifact_dir


def load_and_verify_model_artifact(artifact_dir: Path) -> tuple[Any, dict[str, Any]]:
    model_path = artifact_dir / "models.joblib"
    metadata_path = artifact_dir / "metadata.json"
    if not model_path.is_file() or not metadata_path.is_file():
        raise ArtifactIntegrityError(f"ARTIFACT_FILES_MISSING:{artifact_dir}")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    expected_sha = str(metadata.get("model_sha256", ""))
    if not expected_sha:
        raise ArtifactIntegrityError("ARTIFACT_METADATA_MISSING_SHA256")

    actual_sha = _sha256_file(model_path)
    if actual_sha != expected_sha:
        raise ArtifactIntegrityError(
            f"ARTIFACT_SHA256_MISMATCH:expected={expected_sha}:actual={actual_sha}"
        )
    model = joblib.load(model_path)
    return model, metadata
