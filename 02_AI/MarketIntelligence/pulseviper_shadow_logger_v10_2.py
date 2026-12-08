
"""
PulseViper Quantum Brain
Forward Shadow Logger V10.2

COMPLETE SOURCE FILE

Features:
- Fast Live Bridge V10.1 feature input
- One frozen regression model per logger process
- Strict forward-only prediction recording
- Entry quote must be AFTER prediction
- 60-second spread-inclusive outcome
- JSONL persistent event records
- Recovery of unfinished V10.2 predictions
- UTC/server offset freshness validation
- No trades, no promotion, no champion changes

Requires:
    numpy
    scikit-learn
    pulseviper_decision_intelligence_v7.py

Research only.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import hashlib
import importlib
import json
import logging
import math
import os
import sys
import tempfile
import time
import uuid

from bisect import bisect_left
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from sklearn.ensemble import RandomForestRegressor

import pulseviper_decision_intelligence_v7 as v7


# ============================================================
# PATHS
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_mt5_forward_adapter: Any = importlib.import_module(
    "02_AI.Adapters.mt5_read_only_forward_acquisition_adapter"
)
_dataset_registry_mod: Any = importlib.import_module(
    "02_AI.MarketIntelligence.volume_memory_dataset_registry"
)

logger = logging.getLogger(__name__)

DATA = ROOT / "01_Data" / "VolumeMemory"

MEMORY = DATA / "StableMemoryV2"

OUTPUT = MEMORY / "ShadowLoggerV10_2"

LIVE_FEATURES = (
    DATA / "live_pattern_features_v1.csv"
)

RECORDER = v7.RECORDER


# ============================================================
# SETTINGS
# ============================================================

MAX_FEATURE_AGE_MS = 90_000
MAX_RECORDER_AGE_MS = 45_000

# Reject a feature too far behind the recorder.
MAX_FEATURE_QUOTE_GAP_MS = 90_000

# Entry must follow prediction by at least 2 seconds.
ENTRY_SAFETY_DELAY_MS = 2_000

ENTRY_TIMEOUT_MS = 180_000

HORIZON_MS = 60_000
MAX_EXIT_LAG_MS = 3_000

POLL_DEFAULT_SECONDS = 10


# ============================================================
# DATA STRUCTURES
# ============================================================

@dataclass(frozen=True)
class Quote:
    symbol: str
    timestamp: int
    bid: float
    ask: float


@dataclass
class Pending:
    prediction_id: str
    directory: Path
    symbol: str
    prediction_server_msc: int
    action: str
    extra_cost: float
    entry_timestamp: int | None = None
    entry_bid: float | None = None
    entry_ask: float | None = None


# ============================================================
# EXCEPTIONS & PROCESS LOCK
# ============================================================

class EvidenceCorruptionError(RuntimeError):
    """Raised when an interior JSONL record is malformed or corrupted."""


class LoggerLockError(RuntimeError):
    """Raised when another active logger process holds the exclusive lock."""


_STILL_ACTIVE = 259
_ERROR_ACCESS_DENIED = 5
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_OWNED_LOCK_TOKENS: dict[Path, str] = {}


class _FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", ctypes.c_uint32),
        ("dwHighDateTime", ctypes.c_uint32),
    ]


def _process_create_time_ns(pid: int) -> int | None:
    if pid <= 0 or os.name != "nt":
        return None
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = kernel32.OpenProcess(
        _PROCESS_QUERY_LIMITED_INFORMATION,
        False,
        int(pid),
    )
    if not handle:
        return None
    try:
        creation = _FILETIME()
        exit_ft = _FILETIME()
        kernel_ft = _FILETIME()
        user_ft = _FILETIME()
        ok = kernel32.GetProcessTimes(
            handle,
            ctypes.byref(creation),
            ctypes.byref(exit_ft),
            ctypes.byref(kernel_ft),
            ctypes.byref(user_ft),
        )
        if ok == 0:
            return None
        return (int(creation.dwHighDateTime) << 32) | int(creation.dwLowDateTime)
    finally:
        kernel32.CloseHandle(handle)


def _is_pid_alive(
    pid: int,
    expected_create_time: int | None = None,
) -> bool:
    if pid <= 0:
        return False

    if os.name == "nt":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.OpenProcess(
            _PROCESS_QUERY_LIMITED_INFORMATION,
            False,
            int(pid),
        )
        if not handle:
            # Fail closed on access denied (process exists under another privilege).
            return ctypes.get_last_error() == _ERROR_ACCESS_DENIED
        try:
            exit_code = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
            if ok == 0:
                return False
            if int(exit_code.value) != _STILL_ACTIVE:
                return False
            if expected_create_time is not None:
                actual_create = _process_create_time_ns(pid)
                if actual_create is not None and actual_create != expected_create_time:
                    # OS recycled the PID for a newer process.
                    return False
            return True
        finally:
            kernel32.CloseHandle(handle)

    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _read_lock_metadata(lock_path: Path) -> dict[str, Any] | None:
    try:
        raw = lock_path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not raw:
        return None
    try:
        payload = json.loads(raw)
        if isinstance(payload, dict) and "pid" in payload:
            return payload
    except (ValueError, TypeError):
        pass
    try:
        return {"pid": int(raw.splitlines()[0].strip())}
    except (ValueError, IndexError):
        return None


def _is_lock_owner_alive(metadata: dict[str, Any] | None) -> bool:
    if metadata is None:
        return False
    try:
        pid = int(metadata["pid"])
    except (KeyError, TypeError, ValueError):
        return False
    expected_create = metadata.get("process_create_time_100ns")
    expected_int = int(expected_create) if expected_create is not None else None
    return _is_pid_alive(pid, expected_create_time=expected_int)


def acquire_process_lock(lock_path: Path) -> Path:
    """
    Atomically acquire an exclusive PID lock file via os.O_CREAT | os.O_EXCL.

    If a lock exists for a live PID, fail closed with LoggerLockError.
    If a lock exists for a dead PID (or recycled PID), serialize recovery under
    an exclusive `.recovery` guard so concurrent recoverers cannot create two owners.
    """
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_token = uuid.uuid4().hex
    payload_dict: dict[str, Any] = {
        "pid": os.getpid(),
        "lock_token": lock_token,
        "process_create_time_100ns": _process_create_time_ns(os.getpid()),
        "created_at_utc": utc_now(),
    }
    payload = json.dumps(payload_dict, sort_keys=True).encode("utf-8")
    recovery_path = lock_path.with_name(lock_path.name + ".recovery")

    for _ in range(3):
        try:
            fd = os.open(
                str(lock_path),
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600,
            )
        except FileExistsError:
            metadata = _read_lock_metadata(lock_path)
            if metadata is None:
                # Brief grace window in case holder just created the file and is writing metadata.
                time.sleep(0.05)
                metadata = _read_lock_metadata(lock_path)

            if metadata is None:
                # D.8: Unknown/unreadable/missing metadata must NEVER authorize deletion.
                raise LoggerLockError(
                    f"Lock metadata missing or unreadable; refusing unsafe deletion: {lock_path}"
                )

            if _is_lock_owner_alive(metadata):
                raise LoggerLockError(
                    f"Shadow logger already running (pid={metadata.get('pid', 'unknown')}, lock={lock_path})"
                )

            # Serialize stale-lock cleanup with an exclusive recovery guard.
            try:
                rec_fd = os.open(
                    str(recovery_path),
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                    0o600,
                )
            except FileExistsError:
                time.sleep(0.05)
                continue

            try:
                # Re-verify inside recovery guard that lock was not replaced by a live or unreadable owner.
                current_meta = _read_lock_metadata(lock_path)
                if current_meta is None:
                    raise LoggerLockError(
                        f"Lock metadata missing or unreadable inside recovery guard: {lock_path}"
                    )
                if _is_lock_owner_alive(current_meta):
                    raise LoggerLockError(
                        f"Shadow logger already running (pid={current_meta.get('pid', 'unknown')}, lock={lock_path})"
                    )
                stale_pid = current_meta.get("pid") if current_meta else None
                logger.warning(
                    "Recovering stale shadow logger lock (dead pid=%s, lock=%s)",
                    stale_pid,
                    lock_path,
                )
                print(
                    f"STALE_LOCK_RECOVERED PID={stale_pid} LOCK={lock_path}",
                    flush=True,
                )
                try:
                    lock_path.unlink()
                except FileNotFoundError:
                    pass
            finally:
                os.close(rec_fd)
                try:
                    recovery_path.unlink()
                except FileNotFoundError:
                    pass
            continue

        try:
            os.write(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
        _OWNED_LOCK_TOKENS[lock_path.resolve()] = lock_token
        return lock_path

    raise LoggerLockError(f"Unable to acquire exclusive lock: {lock_path}")


def release_process_lock(lock_path: Path) -> None:
    resolved = lock_path.resolve()
    owned_token = _OWNED_LOCK_TOKENS.get(resolved)
    if owned_token is None:
        return
    try:
        metadata = _read_lock_metadata(lock_path)
        if metadata is None:
            return
        if (
            metadata.get("pid") == os.getpid()
            and metadata.get("lock_token") == owned_token
        ):
            lock_path.unlink(missing_ok=True)
            _OWNED_LOCK_TOKENS.pop(resolved, None)
    except OSError:
        pass


# ============================================================
# GENERAL HELPERS
# ============================================================

def utc_now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def append_jsonl(
    path: Path,
    record: dict[str, Any],
) -> None:
    payload = json.dumps(
        record,
        sort_keys=True,
        allow_nan=False,
    )

    with path.open(
        "a",
        encoding="utf-8",
    ) as handle:
        handle.write(payload + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []

    raw_bytes = path.read_bytes()
    if not raw_bytes:
        return []

    raw_lines = raw_bytes.splitlines(keepends=True)
    non_empty_indices = [
        idx for idx, raw_line in enumerate(raw_lines) if raw_line.strip()
    ]
    if not non_empty_indices:
        return []

    last_non_empty_idx = non_empty_indices[-1]
    result: list[dict[str, Any]] = []
    offset = 0

    for idx, raw_line in enumerate(raw_lines):
        line_len = len(raw_line)
        if not raw_line.strip():
            offset += line_len
            continue

        try:
            text = raw_line.decode("utf-8")
            value = json.loads(text)
            if not isinstance(value, dict):
                raise EvidenceCorruptionError(
                    f"Invalid JSONL record schema in {path} at line {idx + 1}: expected JSON object"
                )
            if idx == last_non_empty_idx and not raw_line.endswith((b"\n", b"\r")):
                # D.9: Valid JSON object missing final newline — restore delimiter under exclusive lock.
                repair_lock = path.with_name(path.name + ".repair.lock")
                acquire_process_lock(repair_lock)
                try:
                    with path.open("ab") as handle:
                        handle.write(b"\n")
                        handle.flush()
                        os.fsync(handle.fileno())
                finally:
                    release_process_lock(repair_lock)
                logger.warning(
                    "Restored missing trailing newline on final valid JSONL record in %s at line %d",
                    path,
                    idx + 1,
                )
            result.append(value)
        except EvidenceCorruptionError:
            raise
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            has_newline = raw_line.endswith((b"\n", b"\r"))
            if idx < last_non_empty_idx or has_newline:
                kind = "Interior" if idx < last_non_empty_idx else "Newline-terminated final"
                raise EvidenceCorruptionError(
                    f"{kind} JSONL corruption in {path} at line {idx + 1}: {exc}"
                ) from exc

            torn_bytes = raw_bytes[offset:]
            torn_sha256 = hashlib.sha256(torn_bytes).hexdigest()
            backup_path = path.with_name(
                f"{path.name}.torn.{torn_sha256[:12]}.bak"
            )
            with backup_path.open("wb") as bhandle:
                bhandle.write(torn_bytes)
                bhandle.flush()
                os.fsync(bhandle.fileno())
            verified_backup_sha256 = hashlib.sha256(backup_path.read_bytes()).hexdigest()
            if verified_backup_sha256 != torn_sha256:
                raise EvidenceCorruptionError(
                    f"Torn backup SHA256 verification failed for {backup_path}"
                )
            recovery_evidence_path = path.with_name(
                f"{path.name}.torn.{torn_sha256[:12]}.recovery.json"
            )
            recovery_evidence = {
                "schema": "PV_TORN_RECORD_RECOVERY_V1",
                "source_path": str(path),
                "line": idx + 1,
                "truncate_offset": offset,
                "corrupt_bytes_len": len(torn_bytes),
                "corrupt_sha256": torn_sha256,
                "backup_path": str(backup_path),
                "backup_sha256": verified_backup_sha256,
                "recovered_at_utc": utc_now(),
            }
            with recovery_evidence_path.open("w", encoding="utf-8") as rhandle:
                rhandle.write(json.dumps(recovery_evidence, indent=2, sort_keys=True) + "\n")
                rhandle.flush()
                os.fsync(rhandle.fileno())
            logger.warning(
                "Torn final JSONL record (no trailing newline) in %s at line %d; preserved %d bytes in %s (sha256=%s) before truncating (%s)",
                path,
                idx + 1,
                len(torn_bytes),
                backup_path,
                torn_sha256,
                exc,
            )
            print(
                f"TORN_FINAL_RECORD_RECOVERED PATH={path} LINE={idx + 1} BACKUP={backup_path} SHA256={torn_sha256}",
                flush=True,
            )
            with path.open("r+b") as handle:
                handle.truncate(offset)
                handle.flush()
                os.fsync(handle.fileno())
            break

        offset += line_len

    return result


def read_csv_stable(
    path: Path,
) -> list[dict[str, str]]:
    for _ in range(3):
        before = path.stat()

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as handle:
            rows = list(csv.DictReader(handle))

        after = path.stat()

        if (
            before.st_size == after.st_size
            and before.st_mtime_ns == after.st_mtime_ns
        ):
            return rows

    raise RuntimeError(
        f"File changed during read: {path}"
    )


DEFAULT_BROKER_SYMBOL = "XAUUSD"
VALID_ACTIONS = frozenset({"BUY", "SELL", "WAIT"})
TERMINAL_STATUSES = frozenset(
    {
        "MATURED",
        "ENTRY_TIMEOUT",
        "MISSING_ENTRY_DATA",
        "MISSING_EXIT_DATA",
        "INVALID_QUOTE",
        "RECORDER_INTERRUPTION",
    }
)
ACCEPTED_OUTCOME_STATUSES = TERMINAL_STATUSES | frozenset({"NO_VALID_EXIT_QUOTE"})


def verify_symbol_consistency(expected_symbol: str, *observed_symbols: str) -> str:
    expected = expected_symbol.strip()
    if not expected:
        raise RuntimeError("EMPTY_EXPECTED_SYMBOL")
    for sym in observed_symbols:
        if sym.strip() != expected:
            raise RuntimeError(f"SYMBOL_MISMATCH:expected={expected}:observed={sym}")
    return expected


def detect_broker_timestamp_offset(
    symbol: str = DEFAULT_BROKER_SYMBOL,
    *,
    mt5_api: Any | None = None,
    now_epoch: float | None = None,
) -> tuple[float, Any]:
    """
    Detect broker server UTC offset via the fail-closed MT5 forward acquisition
    adapter (`detect_timestamp_basis_from_tick`).
    """
    api = mt5_api
    if api is None:
        api = importlib.import_module("MetaTrader5")

    tick = api.symbol_info_tick(symbol)
    if tick is None and hasattr(api, "initialize"):
        if api.initialize():
            tick = api.symbol_info_tick(symbol)

    if tick is None:
        raise RuntimeError(f"MT5_TICK_UNAVAILABLE:{symbol}")

    raw_tick_epoch = int(getattr(tick, "time", 0) or 0)
    if raw_tick_epoch <= 0:
        raise RuntimeError(f"MT5_TICK_INVALID_TIME:{symbol}")

    resolution = _mt5_forward_adapter.detect_timestamp_basis_from_tick(
        raw_tick_epoch=raw_tick_epoch,
        now_epoch=time.time() if now_epoch is None else float(now_epoch),
    )
    offset_hours = float(resolution.reference_offset_seconds) / 3600.0
    return offset_hours, resolution


def verify_recorder_clock_compatibility(
    recorder_tick_server_msc: int,
    basis_resolution: Any,
    *,
    max_drift_seconds: float = 120.0,
) -> float:
    py_utc_sec = datetime.fromisoformat(
        str(basis_resolution.reference_tick_utc).replace("Z", "+00:00")
    ).timestamp()
    expected_server_sec = py_utc_sec + float(basis_resolution.reference_offset_seconds)
    recorder_sec = float(recorder_tick_server_msc) / 1000.0
    drift = abs(recorder_sec - expected_server_sec)
    if drift > max_drift_seconds:
        raise RuntimeError(
            f"RECORDER_PYTHON_CLOCK_MISMATCH:drift_s={drift:.3f}:policy={basis_resolution.policy}"
        )
    return drift


def server_now_ms(
    offset_hours: float,
) -> int:
    return int(
        time.time() * 1000
        + offset_hours * 3_600_000
    )


# ============================================================
# RECORDER
# ============================================================

def read_quotes() -> dict[str, list[Quote]]:
    """
    Reads complete recorder rows.

    Duplicate timestamps are deduplicated by symbol.
    """
    grouped: dict[
        str, dict[int, Quote]
    ] = {}

    for row in read_csv_stable(RECORDER):
        try:
            symbol = row["symbol"]
            timestamp = int(
                row["tick_server_msc"]
            )

            bid = float(row["bid"])
            ask = float(row["ask"])

            if (
                not symbol
                or timestamp <= 0
                or not math.isfinite(bid)
                or not math.isfinite(ask)
                or bid <= 0
                or ask < bid
            ):
                continue

            quote = Quote(
                symbol=symbol,
                timestamp=timestamp,
                bid=bid,
                ask=ask,
            )

            grouped.setdefault(
                symbol, {}
            )[timestamp] = quote

        except (
            KeyError,
            TypeError,
            ValueError,
        ):
            continue

    return {
        symbol: sorted(
            records.values(),
            key=lambda q: q.timestamp,
        )
        for symbol, records in grouped.items()
    }


def first_quote_after(
    quotes: list[Quote],
    timestamp: int,
) -> Quote | None:
    times = [
        q.timestamp for q in quotes
    ]

    index = bisect_left(
        times, timestamp
    )

    if index >= len(quotes):
        return None

    return quotes[index]


# ============================================================
# LIVE FEATURE INPUT
# ============================================================

def latest_live_feature(
    feature_names: list[str],
) -> tuple[str, int, NDArray[np.float64]] | None:
    if not LIVE_FEATURES.is_file():
        return None

    rows = read_csv_stable(
        LIVE_FEATURES
    )

    if not rows:
        return None

    required = (
        set(feature_names)
        | {"symbol", "tick_server_msc"}
    )

    if required - rows[0].keys():
        raise RuntimeError(
            "Live feature schema mismatch"
        )

    latest: tuple[
        str, int, NDArray[np.float64]
    ] | None = None

    for row in rows:
        try:
            symbol = row["symbol"]
            timestamp = int(
                row["tick_server_msc"]
            )

            vector = np.asarray(
                [
                    float(row[name])
                    for name in feature_names
                ],
                dtype=np.float64,
            )

            if not bool(
                np.all(np.isfinite(vector))
            ):
                continue

            if (
                latest is None
                or timestamp > latest[1]
            ):
                latest = (
                    symbol,
                    timestamp,
                    vector,
                )

        except (
            KeyError,
            TypeError,
            ValueError,
        ):
            continue

    return latest


# ============================================================
# DECISION LOGIC
# ============================================================

def choose_action(
    estimated_buy: float,
    estimated_sell: float,
    buy_mae: float,
    sell_mae: float,
    cost: float,
    risk: float,
) -> tuple[str, str]:
    if max(
        estimated_buy,
        estimated_sell,
    ) <= 0:
        return (
            "WAIT",
            "NEGATIVE_EXPECTED_PAYOFF",
        )

    buy_risk = (
        estimated_buy - risk * buy_mae
    )
    sell_risk = (
        estimated_sell - risk * sell_mae
    )

    if max(buy_risk, sell_risk) <= 0:
        return (
            "WAIT",
            "UNCERTAINTY_PENALTY",
        )

    buy_final = buy_risk - cost
    sell_final = sell_risk - cost

    if max(buy_final, sell_final) <= 0:
        return (
            "WAIT",
            "EXECUTION_COST",
        )

    if buy_final >= sell_final:
        return (
            "BUY",
            "POSITIVE_ADJUSTED_BUY",
        )

    return (
        "SELL",
        "POSITIVE_ADJUSTED_SELL",
    )


# ============================================================
# PENDING RECOVERY
# ============================================================

def _validate_run_lifecycle(
    directory: Path,
    manifest: dict[str, Any],
    predictions: list[dict[str, Any]],
    entries: list[dict[str, Any]],
    outcomes: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    manifest_run_id = manifest.get("run_id")
    manifest_model_sha = manifest.get("model_sha256")

    pred_map: dict[str, dict[str, Any]] = {}
    for row in predictions:
        identity = str(row.get("prediction_id", "")).strip()
        if not identity:
            raise EvidenceCorruptionError(f"Prediction missing prediction_id in {directory}")
        if identity in pred_map:
            raise EvidenceCorruptionError(f"Duplicate prediction_id={identity} in {directory}")
        if manifest_run_id is not None and "run_id" in row and row["run_id"] != manifest_run_id:
            raise EvidenceCorruptionError(f"Prediction run_id mismatch for {identity}")
        if manifest_model_sha is not None and "model_sha256" in row and row["model_sha256"] != manifest_model_sha:
            raise EvidenceCorruptionError(f"Prediction model_sha256 mismatch for {identity}")
        action = str(row.get("action", ""))
        if action not in VALID_ACTIONS:
            raise EvidenceCorruptionError(f"Invalid action={action} for {identity}")
        symbol = str(row.get("symbol", "")).strip()
        if not symbol:
            raise EvidenceCorruptionError(f"Empty symbol for {identity}")
        pred_msc = int(row["prediction_server_msc"])
        extra_cost = float(row["extra_cost"])
        if pred_msc <= 0 or not math.isfinite(extra_cost) or extra_cost < 0.0:
            raise EvidenceCorruptionError(f"Invalid prediction timing/cost for {identity}")
        pred_map[identity] = row

    entry_map: dict[str, dict[str, Any]] = {}
    for row in entries:
        identity = str(row.get("prediction_id", "")).strip()
        if not identity:
            raise EvidenceCorruptionError(f"Entry missing prediction_id in {directory}")
        if identity in entry_map:
            raise EvidenceCorruptionError(f"Duplicate entry for prediction_id={identity}")
        if identity not in pred_map:
            raise EvidenceCorruptionError(f"Orphan entry without prediction for {identity}")
        pred_row = pred_map[identity]
        if "symbol" in row and str(row["symbol"]).strip() != str(pred_row["symbol"]).strip():
            raise EvidenceCorruptionError(f"Entry symbol mismatch for {identity}")
        entry_msc = int(row["entry_timestamp_msc"])
        if entry_msc < int(pred_row["prediction_server_msc"]) + ENTRY_SAFETY_DELAY_MS:
            raise EvidenceCorruptionError(f"Entry violates safety delay for {identity}")
        ebid = float(row["entry_bid"])
        eask = float(row["entry_ask"])
        if not (math.isfinite(ebid) and math.isfinite(eask)) or ebid <= 0.0 or eask < ebid:
            raise EvidenceCorruptionError(f"Invalid entry prices for {identity}")
        entry_map[identity] = row

    outcome_map: dict[str, dict[str, Any]] = {}
    for row in outcomes:
        identity = str(row.get("prediction_id", "")).strip()
        if not identity:
            raise EvidenceCorruptionError(f"Outcome missing prediction_id in {directory}")
        if identity in outcome_map:
            raise EvidenceCorruptionError(f"Duplicate outcome for prediction_id={identity}")
        if identity not in pred_map:
            raise EvidenceCorruptionError(f"Orphan outcome without prediction for {identity}")
        status = str(row.get("status", ""))
        if status not in ACCEPTED_OUTCOME_STATUSES:
            raise EvidenceCorruptionError(f"Invalid outcome status={status} for {identity}")
        if status == "MATURED":
            if identity not in entry_map:
                raise EvidenceCorruptionError(f"MATURED outcome missing entry for {identity}")
            entry_msc = int(entry_map[identity]["entry_timestamp_msc"])
            exit_msc = int(row["exit_timestamp_msc"])
            if exit_msc < entry_msc + HORIZON_MS:
                raise EvidenceCorruptionError(f"MATURED exit precedes horizon for {identity}")
            xbid = float(row["exit_bid"])
            xask = float(row["exit_ask"])
            net = float(row["realized_net_price"])
            if not (math.isfinite(xbid) and math.isfinite(xask) and math.isfinite(net)) or xbid <= 0.0 or xask < xbid:
                raise EvidenceCorruptionError(f"Invalid MATURED exit prices for {identity}")
        outcome_map[identity] = row

    return pred_map, entry_map, outcome_map


def recover_pending() -> dict[str, Pending]:
    """
    Recover unfinished V10.2 records across runs with strict lifecycle validation.

    Fails closed (EvidenceCorruptionError) on duplicate IDs, orphan records,
    invalid prices/timings, or conflicting terminal outcomes.
    """
    pending: dict[str, Pending] = {}

    if not OUTPUT.exists():
        return pending

    for directory in OUTPUT.iterdir():
        if not directory.is_dir():
            continue

        manifest_path = (
            directory / "manifest.json"
        )

        if not manifest_path.is_file():
            continue

        try:
            manifest = json.loads(
                manifest_path.read_text(
                    encoding="utf-8"
                )
            )

            if (
                manifest.get("schema")
                != "PV_SHADOW_LOGGER_V10_2"
            ):
                continue

        except (
            OSError,
            ValueError,
        ) as exc:
            raise EvidenceCorruptionError(
                f"Corrupt manifest in {directory}: {exc}"
            ) from exc

        predictions = read_jsonl(
            directory / "predictions.jsonl"
        )

        entries = read_jsonl(
            directory / "entries.jsonl"
        )

        outcomes = read_jsonl(
            directory / "outcomes.jsonl"
        )

        pred_map, entry_map, outcome_map = _validate_run_lifecycle(
            directory,
            manifest,
            predictions,
            entries,
            outcomes,
        )

        for identity, row in pred_map.items():
            if identity in outcome_map:
                continue

            item = Pending(
                prediction_id=identity,
                directory=directory,
                symbol=str(row["symbol"]),
                prediction_server_msc=int(
                    row["prediction_server_msc"]
                ),
                action=str(row["action"]),
                extra_cost=float(
                    row["extra_cost"]
                ),
            )

            entry = entry_map.get(
                identity
            )

            if entry is not None:
                item.entry_timestamp = int(
                    entry["entry_timestamp_msc"]
                )
                item.entry_bid = float(
                    entry["entry_bid"]
                )
                item.entry_ask = float(
                    entry["entry_ask"]
                )

            pending[identity] = item

    return pending


# ============================================================
# ENTRY AND OUTCOME SETTLEMENT
# ============================================================

def _emit_terminal_outcome(
    pending: dict[str, Pending],
    identity: str,
    outcome_path: Path,
    status: str,
    **extra_fields: Any,
) -> None:
    if status not in TERMINAL_STATUSES:
        raise ValueError(f"Unsupported terminal status: {status}")
    payload: dict[str, Any] = {
        "prediction_id": identity,
        "status": status,
        "recorded_at_utc": utc_now(),
        "trading_enabled": False,
        **extra_fields,
    }
    append_jsonl(outcome_path, payload)
    del pending[identity]


def mark_recorder_interruption(
    pending: dict[str, Pending],
    current_server_ms: int,
    *,
    max_pending_age_ms: int = ENTRY_TIMEOUT_MS + HORIZON_MS + MAX_EXIT_LAG_MS,
) -> list[str]:
    """Bound pending lifetime after recorder outage by settling stale unresolved predictions."""
    settled: list[str] = []
    for identity, item in list(pending.items()):
        anchor = item.entry_timestamp if item.entry_timestamp is not None else item.prediction_server_msc
        if current_server_ms - anchor > max_pending_age_ms:
            _emit_terminal_outcome(
                pending,
                identity,
                item.directory / "outcomes.jsonl",
                "RECORDER_INTERRUPTION",
            )
            settled.append(identity)
    return settled


def compute_lifecycle_accounting(run_dir: Path) -> dict[str, Any]:
    """Return denominator-preserving accounting for every prediction in a run."""
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    predictions = read_jsonl(run_dir / "predictions.jsonl")
    entries = read_jsonl(run_dir / "entries.jsonl")
    outcomes = read_jsonl(run_dir / "outcomes.jsonl")
    pred_map, _, outcome_map = _validate_run_lifecycle(
        run_dir, manifest, predictions, entries, outcomes
    )
    status_counts: dict[str, int] = {s: 0 for s in sorted(ACCEPTED_OUTCOME_STATUSES)}
    for row in outcome_map.values():
        st = str(row["status"])
        status_counts[st] = status_counts.get(st, 0) + 1
    pending_count = len(pred_map) - len(outcome_map)
    return {
        "total_predictions": len(pred_map),
        "settled_count": len(outcome_map),
        "pending_count": pending_count,
        "status_counts": status_counts,
        "denominator_preserved": (len(outcome_map) + pending_count) == len(pred_map),
    }


def process_pending(
    pending: dict[str, Pending],
    quotes_by_symbol: dict[str, list[Quote]],
    current_server_ms: int,
) -> None:
    for identity, item in list(
        pending.items()
    ):
        quotes = quotes_by_symbol.get(
            item.symbol, []
        )

        outcome_path = (
            item.directory / "outcomes.jsonl"
        )

        entry_path = (
            item.directory / "entries.jsonl"
        )

        if not quotes:
            if item.entry_timestamp is None and (
                current_server_ms > item.prediction_server_msc + ENTRY_TIMEOUT_MS
            ):
                _emit_terminal_outcome(
                    pending, identity, outcome_path, "MISSING_ENTRY_DATA"
                )
            elif item.entry_timestamp is not None and (
                current_server_ms > item.entry_timestamp + HORIZON_MS + MAX_EXIT_LAG_MS
            ):
                _emit_terminal_outcome(
                    pending, identity, outcome_path, "MISSING_EXIT_DATA"
                )
            continue

        # ----------------------------------------
        # Stage A: Forward hypothetical entry
        # ----------------------------------------

        if item.entry_timestamp is None:
            earliest = (
                item.prediction_server_msc
                + ENTRY_SAFETY_DELAY_MS
            )

            candidate = first_quote_after(
                quotes,
                earliest,
            )

            if (
                candidate is not None
                and candidate.timestamp
                <= item.prediction_server_msc
                + ENTRY_TIMEOUT_MS
            ):
                if (
                    not math.isfinite(candidate.bid)
                    or not math.isfinite(candidate.ask)
                    or candidate.bid <= 0.0
                    or candidate.ask < candidate.bid
                ):
                    _emit_terminal_outcome(
                        pending, identity, outcome_path, "INVALID_QUOTE"
                    )
                    continue

                append_jsonl(
                    entry_path,
                    {
                        "prediction_id": identity,
                        "symbol": item.symbol,
                        "recorded_at_utc": utc_now(),
                        "entry_timestamp_msc":
                            candidate.timestamp,
                        "entry_bid": candidate.bid,
                        "entry_ask": candidate.ask,
                        "status": "ENTRY_OBSERVED",
                    },
                )

                item.entry_timestamp = (
                    candidate.timestamp
                )
                item.entry_bid = (
                    candidate.bid
                )
                item.entry_ask = (
                    candidate.ask
                )

                print(
                    f"SHADOW_ENTRY "
                    f"ID={identity[:8]} "
                    f"TIME={candidate.timestamp} "
                    f"BID={candidate.bid:.5f} "
                    f"ASK={candidate.ask:.5f}",
                    flush=True,
                )

            elif (
                current_server_ms
                > item.prediction_server_msc
                + ENTRY_TIMEOUT_MS
            ):
                _emit_terminal_outcome(
                    pending, identity, outcome_path, "ENTRY_TIMEOUT"
                )

            continue

        # ----------------------------------------
        # Stage B: Future 60-second outcome
        # ----------------------------------------

        target = (
            item.entry_timestamp
            + HORIZON_MS
        )

        exit_quote = first_quote_after(
            quotes, target
        )

        if exit_quote is None:
            if current_server_ms > target + MAX_EXIT_LAG_MS:
                _emit_terminal_outcome(
                    pending, identity, outcome_path, "MISSING_EXIT_DATA"
                )
            continue

        if (
            exit_quote.timestamp
            > target + MAX_EXIT_LAG_MS
        ):
            _emit_terminal_outcome(
                pending, identity, outcome_path, "MISSING_EXIT_DATA"
            )
            continue

        if (
            not math.isfinite(exit_quote.bid)
            or not math.isfinite(exit_quote.ask)
            or exit_quote.bid <= 0.0
            or exit_quote.ask < exit_quote.bid
        ):
            _emit_terminal_outcome(
                pending, identity, outcome_path, "INVALID_QUOTE"
            )
            continue

        assert item.entry_bid is not None
        assert item.entry_ask is not None

        buy_net = (
            exit_quote.bid
            - item.entry_ask
            - item.extra_cost
        )

        sell_net = (
            item.entry_bid
            - exit_quote.ask
            - item.extra_cost
        )

        if item.action == "BUY":
            realized = buy_net
        elif item.action == "SELL":
            realized = sell_net
        else:
            realized = 0.0

        append_jsonl(
            outcome_path,
            {
                "prediction_id": identity,
                "recorded_at_utc": utc_now(),
                "status": "MATURED",
                "action": item.action,
                "entry_timestamp_msc":
                    item.entry_timestamp,
                "exit_timestamp_msc":
                    exit_quote.timestamp,
                "exit_bid": exit_quote.bid,
                "exit_ask": exit_quote.ask,
                "buy_net_price": buy_net,
                "sell_net_price": sell_net,
                "realized_net_price": realized,
                "trading_enabled": False,
            },
        )

        print(
            f"SHADOW_OUTCOME "
            f"ID={identity[:8]} "
            f"ACTION={item.action} "
            f"NET={realized:+.5f}",
            flush=True,
        )

        del pending[identity]


# ============================================================
# HISTORICAL MODEL TRAINING
# ============================================================

def authorize_training_dataset(
    registry: Any | None = None,
    dataset_id: str | None = None,
) -> Any:
    """
    Fail-closed P0.1 gate before any historical data loading or model fitting.

    Rejects V1 datasets, unregistered datasets, and collection-only datasets.
    """
    reg = _dataset_registry_mod.DatasetRegistry() if registry is None else registry
    target_id = (
        _dataset_registry_mod.V1_HISTORICAL_DATASET_ID
        if dataset_id is None
        else dataset_id
    )
    reg.authorize_dataset(target_id, "TRAINING")
    return reg.authorize_dataset(target_id, "CALIBRATION")


def load_verified_model_for_logger(
    artifact_dir: Path,
    *,
    registry: Any | None = None,
) -> tuple[Any, NDArray[np.float64], dict[str, Any]]:
    """Load and SHA256-verify an immutable model artifact for V10.2 logging (P0.6)."""
    model, meta = _dataset_registry_mod.load_and_verify_model_artifact(artifact_dir)
    dataset_id = str(meta.get("dataset_authorization_id", ""))
    authorize_training_dataset(registry=registry, dataset_id=dataset_id)
    cal_stats = meta.get("calibration_stats", {})
    errors = np.asarray(
        [float(cal_stats["buy_mae"]), float(cal_stats["sell_mae"])],
        dtype=np.float64,
    )
    return model, errors, meta


def train_frozen_model(
    names: list[str],
    *,
    registry: Any | None = None,
    dataset_id: str | None = None,
) -> tuple[
    RandomForestRegressor,
    NDArray[np.float64],
    dict[str, Any],
]:
    """
    Train once from authorized V2 outcomes (blocked for V1/unregistered datasets).

    The model is not refitted during forward logging.
    """
    authorize_training_dataset(registry=registry, dataset_id=dataset_id)
    with tempfile.TemporaryDirectory(
        prefix=".pv_v10_2_train_",
        dir=OUTPUT,
        ignore_cleanup_errors=True,
    ) as temporary:
        folder = Path(temporary)

        features, labels, recorder = (
            v7.stable_copies(folder)
        )

        samples, skipped = v7.prepare(
            features,
            labels,
            recorder,
            names,
        )

        samples.sort(
            key=lambda row: (
                row.time,
                row.symbol,
            )
        )

        if len(samples) < 150:
            raise RuntimeError(
                "Insufficient historical training data"
            )

        boundary = int(
            len(samples) * 0.80
        )

        calibration_start = (
            samples[boundary].time
        )

        train = [
            row
            for row in samples[:boundary]
            if (
                row.time + v7.PURGE_MS
                < calibration_start
            )
        ]

        calibration = (
            samples[boundary:]
        )

        if (
            len(train) < 80
            or len(calibration) < 30
        ):
            raise RuntimeError(
                "Insufficient training/calibration split"
            )

        model = RandomForestRegressor(
            n_estimators=200,
            max_depth=5,
            min_samples_leaf=8,
            random_state=42,
            n_jobs=1,
        )

        model.fit(
            v7.matrix(train),
            v7.targets(train),
        )

        predictions = np.asarray(
            model.predict(
                v7.matrix(calibration)
            ),
            dtype=np.float64,
        )

        errors = np.asarray(
            np.mean(
                np.abs(
                    predictions
                    - v7.targets(calibration)
                ),
                axis=0,
            ),
            dtype=np.float64,
        )

        metadata: dict[str, Any] = {
            "train_samples": len(train),
            "calibration_samples":
                len(calibration),
            "training_skipped": dict(skipped),
            "source_hashes": {
                "features": v7.file_hash(features),
                "labels": v7.file_hash(labels),
                "recorder": v7.file_hash(recorder),
            },
        }

        return model, errors, metadata


# ============================================================
# MAIN LOGGER
# ============================================================

def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--server-offset-hours",
        type=float,
        default=None,
        help="Optional fail-closed diagnostic check against auto-detected broker offset.",
    )

    parser.add_argument(
        "--symbol",
        type=str,
        default=DEFAULT_BROKER_SYMBOL,
    )

    parser.add_argument(
        "--dataset-id",
        type=str,
        default=None,
        help="Authorized V2 dataset ID required for startup training (V1 is rejected).",
    )

    parser.add_argument(
        "--model-artifact-dir",
        type=str,
        default=None,
        help="Path to an immutable verified model artifact directory (P0.6).",
    )

    parser.add_argument(
        "--extra-cost",
        type=float,
        default=0.0,
    )

    parser.add_argument(
        "--risk-multiplier",
        type=float,
        default=0.5,
    )

    parser.add_argument(
        "--poll-seconds",
        type=int,
        default=POLL_DEFAULT_SECONDS,
    )

    args = parser.parse_args()

    if (
        (
            args.server_offset_hours is not None
            and (
                not math.isfinite(args.server_offset_hours)
                or not -12 <= args.server_offset_hours <= 14
            )
        )
        or not math.isfinite(
            args.extra_cost
        )
        or args.extra_cost < 0
        or not math.isfinite(
            args.risk_multiplier
        )
        or args.risk_multiplier < 0
        or not 5 <= args.poll_seconds <= 300
    ):
        parser.error("Invalid settings")

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:
        global_lock = acquire_process_lock(OUTPUT / ".lock")
    except LoggerLockError as exc:
        print(f"LOCK_ERROR={exc}", flush=True)
        raise SystemExit(2) from exc
    run_lock: Path | None = None
    pending: dict[str, Pending] = {}
    directory: Path | None = None
    clean_shutdown = False

    try:
        detected_offset, basis_resolution = detect_broker_timestamp_offset(
            args.symbol
        )
        if (
            args.server_offset_hours is not None
            and abs(args.server_offset_hours - detected_offset) > 1e-6
        ):
            raise RuntimeError(
                "SERVER_OFFSET_DIAGNOSTIC_MISMATCH:"
                f"cli={args.server_offset_hours}:"
                f"detected={detected_offset}:"
                f"policy={basis_resolution.policy}"
            )

        # P0.1 / P0.6: Fail-closed dataset authorization & artifact verification gate
        # BEFORE any historical data loading, checkpoint use, or model fitting.
        registry = _dataset_registry_mod.DatasetRegistry()
        if args.model_artifact_dir is not None:
            model, errors, artifact_meta = load_verified_model_for_logger(
                Path(args.model_artifact_dir),
                registry=registry,
            )
            names = list(artifact_meta["feature_names"])
            checkpoint_id = str(artifact_meta.get("dataset_authorization_id", "ARTIFACT"))
            model_sha256 = str(artifact_meta["model_sha256"])
            training_info = dict(artifact_meta)
        else:
            authorized_record = authorize_training_dataset(
                registry=registry,
                dataset_id=args.dataset_id,
            )
            checkpoint_id, names = (
                v7.checkpoint_schema()
            )
            model, errors, training_info = (
                train_frozen_model(
                    names,
                    registry=registry,
                    dataset_id=authorized_record.dataset_id,
                )
            )
            model_sha256 = ""

        # Recover unfinished events from prior V10.2 runs.
        pending = recover_pending()

        print("PV_SHADOW_LOGGER=V10.2")
        print(
            f"TIMESTAMP_BASIS={basis_resolution.policy} "
            f"DETECTED_OFFSET_HOURS={detected_offset:+.2f}"
        )
        print(
            f"RECOVERED_PENDING={len(pending)}"
        )

        latest = latest_live_feature(
            names
        )

        if latest is None:
            print("STATUS=NO_LIVE_FEATURES")
            clean_shutdown = True
            return

        # High watermark prevents historical backfill.
        high_watermark = latest[1]

        run_id = (
            datetime.now(
                timezone.utc
            ).strftime("%Y%m%dT%H%M%SZ")
            + "_"
            + uuid.uuid4().hex[:8]
        )

        directory = OUTPUT / run_id

        directory.mkdir(
            parents=True,
            exist_ok=False,
        )

        run_lock = acquire_process_lock(directory / ".lock")

        if args.model_artifact_dir is None:
            artifact_dir = directory / "model_artifact"
            _dataset_registry_mod.save_immutable_model_artifact(
                artifact_dir=artifact_dir,
                model=model,
                feature_names=names,
                feature_schema_fingerprint=checkpoint_id,
                dataset_id=str(args.dataset_id),
                registry=registry,
                source_dataset_hashes=training_info.get("source_hashes", {}),
                train_boundary={"train_samples": training_info.get("train_samples", 0)},
                calibration_boundary={"calibration_samples": training_info.get("calibration_samples", 0)},
                hyperparameters={"model_type": type(model).__name__},
                calibration_stats={"buy_mae": float(errors[0]), "sell_mae": float(errors[1])},
            )
            model, errors, verified_meta = load_verified_model_for_logger(
                artifact_dir,
                registry=registry,
            )
            model_sha256 = str(verified_meta["model_sha256"])

        manifest: dict[str, Any] = {
            "schema": "PV_SHADOW_LOGGER_V10_2",
            "run_id": run_id,
            "created_at_utc": utc_now(),
            "checkpoint_id": checkpoint_id,
            "model_sha256": model_sha256,
            "feature_dimensions": len(names),
            "startup_high_watermark_msc":
                high_watermark,
            "timestamp_basis_policy":
                basis_resolution.policy,
            "server_offset_hours":
                detected_offset,
            "extra_cost": args.extra_cost,
            "risk_multiplier":
                args.risk_multiplier,
            "calibration_buy_mae":
                float(errors[0]),
            "calibration_sell_mae":
                float(errors[1]),
            "training": training_info,
            "model_refitted_during_run": False,
            "model_promoted": False,
            "trading_enabled": False,
        }

        (directory / "manifest.json").write_text(
            json.dumps(
                manifest,
                indent=2,
            ),
            encoding="utf-8",
        )

        prediction_path = (
            directory / "predictions.jsonl"
        )

        offset = detected_offset

        last_minute: dict[str, int] = {}
        last_warning = ""

        print(f"CHECKPOINT_ID={checkpoint_id}")
        print(
            f"TRAIN_SAMPLES="
            f"{training_info['train_samples']}"
        )
        print(
            f"CALIBRATION_SAMPLES="
            f"{training_info['calibration_samples']}"
        )
        print(
            f"CALIBRATION_BUY_MAE={errors[0]:.5f}"
        )
        print(
            f"CALIBRATION_SELL_MAE={errors[1]:.5f}"
        )
        print(f"RUN_ID={run_id}")
        print(f"OUTPUT={directory}")
        print("BACKFILL_ENABLED=NO")
        print("TRADING_ENABLED=NO")
        print("STATUS=RUNNING_PRESS_CTRL_C_TO_STOP")

        try:
            while True:
                try:
                    current_server = (
                        server_now_ms(offset)
                    )

                    quotes_by_symbol = (
                        read_quotes()
                    )

                    # Settle old events first.
                    process_pending(
                        pending,
                        quotes_by_symbol,
                        current_server,
                    )

                    latest = latest_live_feature(
                        names
                    )

                    if latest is None:
                        time.sleep(
                            args.poll_seconds
                        )
                        continue

                    symbol, timestamp, vector = (
                        latest
                    )

                    verify_symbol_consistency(args.symbol, symbol)

                    if timestamp <= high_watermark:
                        time.sleep(
                            args.poll_seconds
                        )
                        continue

                    series = quotes_by_symbol.get(
                        symbol, []
                    )

                    if not series:
                        time.sleep(
                            args.poll_seconds
                        )
                        continue

                    recorder_latest = (
                        series[-1].timestamp
                    )

                    feature_age = (
                        current_server - timestamp
                    )

                    recorder_age = (
                        current_server - recorder_latest
                    )

                    feature_gap = (
                        recorder_latest - timestamp
                    )

                    # Allow up to 3s apparent clock jitter,
                    # but never allow old/stale inputs.
                    valid = (
                        -3000 <= recorder_age
                        <= MAX_RECORDER_AGE_MS
                        and -3000 <= feature_age
                        <= MAX_FEATURE_AGE_MS
                        and 0 <= feature_gap
                        <= MAX_FEATURE_QUOTE_GAP_MS
                    )

                    if not valid:
                        status = (
                            "STALE_OR_MISALIGNED "
                            f"RECORDER_AGE_MS={recorder_age} "
                            f"FEATURE_AGE_MS={feature_age} "
                            f"FEATURE_GAP_MS={feature_gap}"
                        )

                        if status != last_warning:
                            print(
                                status,
                                flush=True,
                            )
                            last_warning = status

                        time.sleep(
                            args.poll_seconds
                        )
                        continue

                    minute_key = (
                        timestamp // 60_000
                    )

                    if (
                        last_minute.get(symbol)
                        == minute_key
                    ):
                        high_watermark = timestamp
                        time.sleep(
                            args.poll_seconds
                        )
                        continue

                    estimate = np.asarray(
                        model.predict(
                            vector.reshape(1, -1)
                        )[0],
                        dtype=np.float64,
                    )

                    buy = float(
                        estimate[0]
                    )
                    sell = float(
                        estimate[1]
                    )

                    action, reason = choose_action(
                        buy,
                        sell,
                        float(errors[0]),
                        float(errors[1]),
                        args.extra_cost,
                        args.risk_multiplier,
                    )

                    # Anchor prediction to the actual
                    # server-adjusted time at publication.
                    prediction_time = (
                        server_now_ms(offset)
                    )

                    identity = (
                        uuid.uuid4().hex
                    )

                    event: dict[str, Any] = {
                        "schema":
                            "PV_SHADOW_PREDICTION_V10_2",
                        "prediction_id":
                            identity,
                        "run_id": run_id,
                        "model_sha256": model_sha256,
                        "recorded_at_utc":
                            utc_now(),
                        "symbol": symbol,
                        "feature_timestamp_msc":
                            timestamp,
                        "prediction_server_msc":
                            prediction_time,
                        "estimated_buy_raw":
                            buy,
                        "estimated_sell_raw":
                            sell,
                        "calibration_buy_mae":
                            float(errors[0]),
                        "calibration_sell_mae":
                            float(errors[1]),
                        "action": action,
                        "reason": reason,
                        "extra_cost":
                            args.extra_cost,
                        "risk_multiplier":
                            args.risk_multiplier,
                        "feature_age_ms":
                            feature_age,
                        "recorder_age_ms":
                            recorder_age,
                        "outcome_known_at_decision":
                            False,
                        "trading_enabled":
                            False,
                    }

                    # Durable prediction BEFORE entry.
                    append_jsonl(
                        prediction_path,
                        event,
                    )

                    pending[identity] = Pending(
                        prediction_id=identity,
                        directory=directory,
                        symbol=symbol,
                        prediction_server_msc=
                            prediction_time,
                        action=action,
                        extra_cost=args.extra_cost,
                    )

                    high_watermark = timestamp
                    last_minute[symbol] = (
                        minute_key
                    )

                    print(
                        "SHADOW_PREDICTION "
                        f"ID={identity[:8]} "
                        f"FEATURE_TIME={timestamp} "
                        f"PREDICTION_TIME={prediction_time} "
                        f"ACTION={action} "
                        f"REASON={reason} "
                        f"BUY_EST={buy:+.5f} "
                        f"SELL_EST={sell:+.5f}",
                        flush=True,
                    )

                except (
                    OSError,
                    ValueError,
                    RuntimeError,
                    KeyError,
                    csv.Error,
                ) as exc:
                    print(
                        "SHADOW_WARNING="
                        f"{type(exc).__name__}: "
                        f"{exc}",
                        flush=True,
                    )

                time.sleep(
                    args.poll_seconds
                )

        except KeyboardInterrupt:
            clean_shutdown = True
            print("\nSHADOW_LOGGER_STOPPED=YES")
            print(
                f"UNSETTLED_PREDICTIONS={len(pending)}"
            )
            print(f"OUTPUT={directory}")
            print("TRADING_ENABLED=NO")
    finally:
        if clean_shutdown:
            if run_lock is not None:
                release_process_lock(run_lock)
            release_process_lock(global_lock)


if __name__ == "__main__":
    main()
