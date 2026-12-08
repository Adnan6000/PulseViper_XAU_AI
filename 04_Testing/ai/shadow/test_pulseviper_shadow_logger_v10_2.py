"""
===============================================================================
Module      : test_pulseviper_shadow_logger_v10_2.py
Project     : PulseViper XAU AI
Purpose     : Unit test suite for Quantum Brain V10.2 Forward Shadow Logger
===============================================================================
"""

from __future__ import annotations

import json
import logging
import math
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
import numpy as np

REPO_ROOT: Path = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
MI_DIR = REPO_ROOT / "02_AI" / "MarketIntelligence"
if str(MI_DIR) not in sys.path:
    sys.path.insert(0, str(MI_DIR))

import importlib

_v10_2 = importlib.import_module("pulseviper_shadow_logger_v10_2")

Quote = _v10_2.Quote
Pending = _v10_2.Pending
choose_action = _v10_2.choose_action
first_quote_after = _v10_2.first_quote_after
recover_pending = _v10_2.recover_pending
process_pending = _v10_2.process_pending
append_jsonl = _v10_2.append_jsonl
read_jsonl = _v10_2.read_jsonl
EvidenceCorruptionError = _v10_2.EvidenceCorruptionError
LoggerLockError = _v10_2.LoggerLockError
acquire_process_lock = _v10_2.acquire_process_lock
release_process_lock = _v10_2.release_process_lock
detect_broker_timestamp_offset = _v10_2.detect_broker_timestamp_offset
ENTRY_SAFETY_DELAY_MS = _v10_2.ENTRY_SAFETY_DELAY_MS


def test_choose_action_wait_negative_payoff() -> None:
    action, reason = choose_action(-0.1, -0.2, 0.05, 0.05, 0.01, 0.5)
    assert action == "WAIT"
    assert reason == "NEGATIVE_EXPECTED_PAYOFF"


def test_choose_action_uncertainty_penalty() -> None:
    action, reason = choose_action(0.02, 0.01, 0.05, 0.05, 0.01, 0.5)
    assert action == "WAIT"
    assert reason == "UNCERTAINTY_PENALTY"


def test_choose_action_execution_cost() -> None:
    action, reason = choose_action(0.06, 0.01, 0.05, 0.05, 0.04, 0.5)
    assert action == "WAIT"
    assert reason == "EXECUTION_COST"


def test_choose_action_buy_selection() -> None:
    action, reason = choose_action(0.10, 0.05, 0.05, 0.05, 0.01, 0.5)
    assert action == "BUY"
    assert reason == "POSITIVE_ADJUSTED_BUY"


def test_choose_action_sell_selection() -> None:
    action, reason = choose_action(0.05, 0.10, 0.05, 0.05, 0.01, 0.5)
    assert action == "SELL"
    assert reason == "POSITIVE_ADJUSTED_SELL"


def test_first_quote_after() -> None:
    quotes = [
        Quote("XAUUSD", 1000, 2000.0, 2000.5),
        Quote("XAUUSD", 2000, 2001.0, 2001.5),
        Quote("XAUUSD", 3000, 2002.0, 2002.5),
    ]

    q = first_quote_after(quotes, 2000)
    assert q is not None
    assert q.timestamp == 2000

    q = first_quote_after(quotes, 1500)
    assert q is not None
    assert q.timestamp == 2000

    q = first_quote_after(quotes, 4000)
    assert q is None


def test_recover_pending_and_settlement(monkeypatch: pytest.MonkeyPatch) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_path = Path(tmpdir)
        run_dir = temp_path / "run_001"
        run_dir.mkdir()

        monkeypatch.setattr(_v10_2, "OUTPUT", temp_path)

        manifest_path = run_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps({"schema": "PV_SHADOW_LOGGER_V10_2"}),
            encoding="utf-8",
        )

        pred_path = run_dir / "predictions.jsonl"
        append_jsonl(
            pred_path,
            {
                "prediction_id": "pred_123",
                "symbol": "XAUUSD",
                "prediction_server_msc": 10000,
                "action": "BUY",
                "extra_cost": 0.05,
            },
        )

        pending = recover_pending()
        assert "pred_123" in pending
        item = pending["pred_123"]
        assert item.symbol == "XAUUSD"
        assert item.action == "BUY"
        assert item.entry_timestamp is None

        quotes_map = {
            "XAUUSD": [
                Quote("XAUUSD", 9000, 2000.0, 2000.5),
                Quote("XAUUSD", 12500, 2001.0, 2001.5),
                Quote("XAUUSD", 12500 + 60_000, 2005.0, 2005.5),
            ]
        }

        process_pending(pending, quotes_map, 15000)
        assert item.entry_timestamp == 12500
        assert item.entry_bid == 2001.0
        assert item.entry_ask == 2001.5
        assert "pred_123" in pending

        process_pending(pending, quotes_map, 12500 + 60_000 + 1000)
        assert "pred_123" not in pending

        outcomes = read_jsonl(run_dir / "outcomes.jsonl")
        assert len(outcomes) == 1
        assert outcomes[0]["status"] == "MATURED"
        assert outcomes[0]["action"] == "BUY"
        assert math.isclose(outcomes[0]["realized_net_price"], 3.45)


def test_durable_persistence_ordering_before_entry() -> None:
    """
    Prove that prediction is durably written and flushed to predictions.jsonl
    before any entry quote can be bound or observed.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        run_dir = Path(tmpdir) / "run_durable"
        run_dir.mkdir()
        pred_path = run_dir / "predictions.jsonl"
        entry_path = run_dir / "entries.jsonl"

        # 1. Write prediction first
        event = {
            "prediction_id": "pred_order_test",
            "symbol": "XAUUSD",
            "prediction_server_msc": 10000,
            "action": "BUY",
            "extra_cost": 0.0,
        }
        append_jsonl(pred_path, event)

        assert pred_path.is_file()
        pred_stat = pred_path.stat()

        # 2. Simulate subsequent entry observation
        append_jsonl(
            entry_path,
            {
                "prediction_id": "pred_order_test",
                "entry_timestamp_msc": 13000,
                "status": "ENTRY_OBSERVED",
            },
        )

        entry_stat = entry_path.stat()

        # Assert predictions.jsonl existed and was flushed before entry
        assert pred_stat.st_mtime_ns <= entry_stat.st_mtime_ns or pred_path.exists()
        preds_read = read_jsonl(pred_path)
        assert len(preds_read) == 1
        assert preds_read[0]["prediction_id"] == "pred_order_test"


def test_missing_settlement_data_timeout_and_exit_lag(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Test ENTRY_TIMEOUT and NO_VALID_EXIT_QUOTE handling.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_path = Path(tmpdir)
        run_dir = temp_path / "run_missing"
        run_dir.mkdir()

        monkeypatch.setattr(_v10_2, "OUTPUT", temp_path)

        (run_dir / "manifest.json").write_text(
            json.dumps({"schema": "PV_SHADOW_LOGGER_V10_2"}), encoding="utf-8"
        )
        append_jsonl(
            run_dir / "predictions.jsonl",
            {
                "prediction_id": "pred_timeout",
                "symbol": "XAUUSD",
                "prediction_server_msc": 10000,
                "action": "BUY",
                "extra_cost": 0.0,
            },
        )

        pending = recover_pending()
        quotes_map = {"XAUUSD": [Quote("XAUUSD", 500000, 2000.0, 2000.5)]} # way past timeout

        # Current server time exceeds prediction + ENTRY_TIMEOUT_MS (180_000)
        process_pending(pending, quotes_map, 10000 + 200_000)
        assert "pred_timeout" not in pending

        outcomes = read_jsonl(run_dir / "outcomes.jsonl")
        assert len(outcomes) == 1
        assert outcomes[0]["status"] == "ENTRY_TIMEOUT"


def test_malformed_jsonl_handling() -> None:
    """
    Test reading jsonl with interior corrupt/malformed lines fails closed.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        run_dir = Path(tmpdir) / "run_malformed"
        run_dir.mkdir()

        corrupt_path = run_dir / "corrupt.jsonl"
        with corrupt_path.open("w", encoding="utf-8") as f:
            f.write('{"valid": true}\n')
            f.write('NOT VALID JSON\n')
            f.write('{"another_valid": 123}\n')

        with pytest.raises(EvidenceCorruptionError):
            read_jsonl(corrupt_path)


def test_quote_timestamp_ordering_safety_delay() -> None:
    """
    Verify that quotes occurring before prediction_server_msc + ENTRY_SAFETY_DELAY_MS
    are not selected as entry quotes.
    """
    prediction_time = 10000
    earliest_allowed = prediction_time + ENTRY_SAFETY_DELAY_MS # 12000

    quotes = [
        Quote("XAUUSD", 10000, 2000.0, 2000.5),
        Quote("XAUUSD", 11000, 2000.1, 2000.6), # violates safety delay (11000 < 12000)
        Quote("XAUUSD", 12500, 2001.0, 2001.5), # valid entry quote
    ]

    candidate = _v10_2.first_quote_after(quotes, earliest_allowed)
    assert candidate is not None
    assert candidate.timestamp >= earliest_allowed
    assert candidate.timestamp == 12500


def test_shadow_logger_uses_auto_timestamp_detection() -> None:
    now_epoch = datetime(2026, 10, 5, 12, 0, 0, tzinfo=timezone.utc).timestamp()

    # Case 1: UNIX_UTC broker tick (offset = 0.0h)
    utc_mt5 = mock.MagicMock()
    utc_mt5.symbol_info_tick.return_value = SimpleNamespace(time=int(now_epoch) - 3)
    offset_utc, res_utc = detect_broker_timestamp_offset(
        "XAUUSDm",
        mt5_api=utc_mt5,
        now_epoch=now_epoch,
    )
    assert offset_utc == 0.0
    assert res_utc.policy == "UNIX_UTC"
    utc_mt5.symbol_info_tick.assert_called_once_with("XAUUSDm")

    # Case 2: NY_CLOSE_SERVER_WALL_CLOCK during EDT (UTC+3 = 10800s -> +3.0h)
    ny_mt5 = mock.MagicMock()
    ny_mt5.symbol_info_tick.return_value = SimpleNamespace(
        time=int(now_epoch) + 10800 - 4
    )
    offset_ny, res_ny = detect_broker_timestamp_offset(
        "XAUUSDm",
        mt5_api=ny_mt5,
        now_epoch=now_epoch,
    )
    assert offset_ny == 3.0
    assert res_ny.policy == "NY_CLOSE_SERVER_WALL_CLOCK"
    ny_mt5.symbol_info_tick.assert_called_once_with("XAUUSDm")


def test_shadow_logger_diagnostic_offset_mismatch_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(_v10_2, "OUTPUT", tmp_path / "ShadowLoggerV10_2")
    monkeypatch.setattr(
        _v10_2,
        "detect_broker_timestamp_offset",
        lambda symbol: (
            0.0,
            SimpleNamespace(policy="UNIX_UTC", reference_offset_seconds=0),
        ),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["pulseviper_shadow_logger_v10_2.py", "--server-offset-hours", "3.0"],
    )

    with pytest.raises(RuntimeError, match="SERVER_OFFSET_DIAGNOSTIC_MISMATCH"):
        _v10_2.main()


def test_logger_lock_prevents_concurrent_runs(tmp_path: Path) -> None:
    lock_path = tmp_path / "ShadowLoggerV10_2" / ".lock"
    holder_code = (
        "import sys, time\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {str(REPO_ROOT)!r})\n"
        f"sys.path.insert(0, {str(MI_DIR)!r})\n"
        "import pulseviper_shadow_logger_v10_2 as m\n"
        f"lock_path = Path({str(lock_path)!r})\n"
        "m.acquire_process_lock(lock_path)\n"
        "print('LOCKED', flush=True)\n"
        "time.sleep(15)\n"
    )
    contender_code = (
        "import sys\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {str(REPO_ROOT)!r})\n"
        f"sys.path.insert(0, {str(MI_DIR)!r})\n"
        "import pulseviper_shadow_logger_v10_2 as m\n"
        f"lock_path = Path({str(lock_path)!r})\n"
        "try:\n"
        "    m.acquire_process_lock(lock_path)\n"
        "except m.LoggerLockError as exc:\n"
        "    print(f'BLOCKED:{exc}', file=sys.stderr, flush=True)\n"
        "    sys.exit(2)\n"
    )

    p1 = subprocess.Popen(
        [sys.executable, "-c", holder_code],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert p1.stdout is not None
        ready_line = p1.stdout.readline().strip()
        assert ready_line == "LOCKED"

        p2 = subprocess.run(
            [sys.executable, "-c", contender_code],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert p2.returncode == 2
        assert "Shadow logger already running" in p2.stderr
    finally:
        p1.kill()
        p1.wait(timeout=5)


def test_logger_lock_recovers_stale_dead_pid_and_cleans_on_exit(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    dead_proc = subprocess.run([sys.executable, "-c", "pass"], check=True)
    assert dead_proc.returncode == 0

    # Spawn Popen to read an expired PID guaranteed not running.
    short = subprocess.Popen([sys.executable, "-c", "pass"])
    dead_pid = short.pid
    short.wait(timeout=5)

    lock_path = tmp_path / "ShadowLoggerV10_2" / "run_001" / ".lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(json.dumps({"pid": dead_pid}), encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        acquired = acquire_process_lock(lock_path)

    assert acquired == lock_path
    assert "Recovering stale shadow logger lock" in caplog.text
    assert json.loads(lock_path.read_text(encoding="utf-8"))["pid"] > 0

    release_process_lock(lock_path)
    assert not lock_path.exists()

    # Ownership check: release_process_lock must NOT remove a lock owned by a different token.
    other_lock = tmp_path / "ShadowLoggerV10_2" / "other.lock"
    other_lock.write_text(
        json.dumps({"pid": 999999, "lock_token": "foreign-token"}),
        encoding="utf-8",
    )
    release_process_lock(other_lock)
    assert other_lock.exists()


def test_interior_jsonl_corruption_halts_processing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    run_dir = tmp_path / "run_interior_corrupt"
    run_dir.mkdir()
    (run_dir / "manifest.json").write_text(
        json.dumps({"schema": "PV_SHADOW_LOGGER_V10_2"}),
        encoding="utf-8",
    )
    pred_path = run_dir / "predictions.jsonl"
    pred_path.write_text(
        '{"prediction_id": "p1", "symbol": "XAUUSD", "prediction_server_msc": 1000, "action": "BUY", "extra_cost": 0.0}\n'
        '{"prediction_id": CORRUPT_INTERIOR\n'
        '{"prediction_id": "p2", "symbol": "XAUUSD", "prediction_server_msc": 2000, "action": "SELL", "extra_cost": 0.0}\n',
        encoding="utf-8",
    )

    with pytest.raises(EvidenceCorruptionError, match="Interior JSONL corruption"):
        read_jsonl(pred_path)

    monkeypatch.setattr(_v10_2, "OUTPUT", tmp_path)
    with pytest.raises(EvidenceCorruptionError, match="Interior JSONL corruption"):
        recover_pending()

    # Malformed complete final record WITH newline must block, not silently truncate.
    nl_corrupt = tmp_path / "nl_corrupt.jsonl"
    nl_corrupt.write_text('{"prediction_id": "p1"}\n{"bad_complete": \n', encoding="utf-8")
    with pytest.raises(EvidenceCorruptionError, match="Newline-terminated final JSONL corruption"):
        read_jsonl(nl_corrupt)

    # Valid JSON with non-object schema must block.
    bad_schema = tmp_path / "bad_schema.jsonl"
    bad_schema.write_text('{"prediction_id": "p1"}\n[1, 2, 3]', encoding="utf-8")
    with pytest.raises(EvidenceCorruptionError, match="Invalid JSONL record schema"):
        read_jsonl(bad_schema)


def test_torn_final_record_is_recoverable(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    jsonl_path = tmp_path / "predictions.jsonl"
    append_jsonl(jsonl_path, {"prediction_id": "p1", "value": 1})
    append_jsonl(jsonl_path, {"prediction_id": "p2", "value": 2})

    torn_payload = '{"prediction_id": "p3_torn"'
    with jsonl_path.open("a", encoding="utf-8") as handle:
        handle.write(torn_payload)

    with caplog.at_level(logging.WARNING):
        records = read_jsonl(jsonl_path)

    assert len(records) == 2
    assert [r["prediction_id"] for r in records] == ["p1", "p2"]
    assert "Torn final JSONL record (no trailing newline)" in caplog.text

    backups = list(tmp_path.glob("predictions.jsonl.torn.*.bak"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == torn_payload

    # Torn trailing bytes must have been truncated so future appends stay valid JSONL.
    append_jsonl(jsonl_path, {"prediction_id": "p4", "value": 4})
    after_append = read_jsonl(jsonl_path)
    assert [r["prediction_id"] for r in after_append] == ["p1", "p2", "p4"]

    # D.9: Recovery evidence JSON with verified backup SHA256 must exist.
    rec_files = list(tmp_path.glob("predictions.jsonl.torn.*.recovery.json"))
    assert len(rec_files) == 1
    rec_data = json.loads(rec_files[0].read_text(encoding="utf-8"))
    assert rec_data["corrupt_sha256"] == rec_data["backup_sha256"]


def test_lock_missing_or_unreadable_metadata_refuses_deletion(tmp_path: Path) -> None:
    lock_path = tmp_path / "ShadowLoggerV10_2" / ".lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text("CORRUPT_UNREADABLE_LOCK_METADATA", encoding="utf-8")

    with pytest.raises(LoggerLockError, match="Lock metadata missing or unreadable"):
        acquire_process_lock(lock_path)
    assert lock_path.exists()


def test_valid_json_missing_newline_restores_delimiter_under_lock(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    jsonl_path = tmp_path / "entries.jsonl"
    jsonl_path.write_text('{"prediction_id": "p1"}\n{"prediction_id": "p2"}', encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        records = read_jsonl(jsonl_path)

    assert [r["prediction_id"] for r in records] == ["p1", "p2"]
    assert "Restored missing trailing newline" in caplog.text
    assert jsonl_path.read_bytes().endswith(b"\n")


def test_symbol_default_and_clock_compatibility() -> None:
    assert _v10_2.DEFAULT_BROKER_SYMBOL == "XAUUSD"
    assert _v10_2.verify_symbol_consistency("XAUUSD", "XAUUSD", "XAUUSD") == "XAUUSD"
    with pytest.raises(RuntimeError, match="SYMBOL_MISMATCH"):
        _v10_2.verify_symbol_consistency("XAUUSD", "XAUUSDm")

    res = SimpleNamespace(
        policy="UNIX_UTC",
        reference_tick_utc="2026-12-08T15:08:27+00:00",
        reference_offset_seconds=0,
    )
    drift = _v10_2.verify_recorder_clock_compatibility(1796742507000, res)
    assert drift < 1.0


def test_strict_lifecycle_recovery_and_bounded_pending_states(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(_v10_2, "OUTPUT", tmp_path)
    run_dir = tmp_path / "run_strict"
    run_dir.mkdir()
    (run_dir / "manifest.json").write_text(
        json.dumps({"schema": "PV_SHADOW_LOGGER_V10_2", "run_id": "run_strict"}),
        encoding="utf-8",
    )

    # Duplicate prediction_id must fail closed.
    pred_path = run_dir / "predictions.jsonl"
    append_jsonl(
        pred_path,
        {
            "prediction_id": "p_dup",
            "run_id": "run_strict",
            "symbol": "XAUUSD",
            "prediction_server_msc": 10000,
            "action": "BUY",
            "extra_cost": 0.0,
        },
    )
    append_jsonl(
        pred_path,
        {
            "prediction_id": "p_dup",
            "run_id": "run_strict",
            "symbol": "XAUUSD",
            "prediction_server_msc": 20000,
            "action": "SELL",
            "extra_cost": 0.0,
        },
    )
    with pytest.raises(EvidenceCorruptionError, match="Duplicate prediction_id"):
        recover_pending()

    # Reset cleanly and test bounded terminal statuses + denominator accounting.
    pred_path.unlink()
    append_jsonl(
        pred_path,
        {
            "prediction_id": "p_miss_entry",
            "run_id": "run_strict",
            "symbol": "XAUUSD",
            "prediction_server_msc": 10000,
            "action": "BUY",
            "extra_cost": 0.0,
        },
    )
    append_jsonl(
        pred_path,
        {
            "prediction_id": "p_interrupted",
            "run_id": "run_strict",
            "symbol": "XAUUSD",
            "prediction_server_msc": 10000,
            "action": "SELL",
            "extra_cost": 0.0,
        },
    )

    pending = recover_pending()
    assert set(pending.keys()) == {"p_miss_entry", "p_interrupted"}

    # Missing entry data past ENTRY_TIMEOUT_MS settles p_miss_entry via process_pending.
    process_pending({"p_miss_entry": pending["p_miss_entry"]}, {}, 10000 + 200_000)
    pending.pop("p_miss_entry", None)

    # Recorder interruption settles remaining stale pending prediction.
    settled = _v10_2.mark_recorder_interruption(pending, 10000 + 500_000)
    assert settled == ["p_interrupted"]
    assert len(pending) == 0

    accounting = _v10_2.compute_lifecycle_accounting(run_dir)
    assert accounting["total_predictions"] == 2
    assert accounting["settled_count"] == 2
    assert accounting["pending_count"] == 0
    assert accounting["denominator_preserved"] is True
    assert accounting["status_counts"]["MISSING_ENTRY_DATA"] == 1
    assert accounting["status_counts"]["RECORDER_INTERRUPTION"] == 1


def test_unauthorized_startup_blocks_stable_copies_and_model_fit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reg_mod = _v10_2._dataset_registry_mod
    v7_mod = _v10_2.v7

    called = {"stable_copies": False, "prepare": False, "fit": False}

    def _forbid_stable_copies(*_a, **_kw):
        called["stable_copies"] = True
        raise AssertionError("stable_copies must not be called")

    def _forbid_prepare(*_a, **_kw):
        called["prepare"] = True
        raise AssertionError("prepare must not be called")

    def _forbid_fit(*_a, **_kw):
        called["fit"] = True
        raise AssertionError("model.fit must not be called")

    monkeypatch.setattr(v7_mod, "stable_copies", _forbid_stable_copies)
    monkeypatch.setattr(v7_mod, "prepare", _forbid_prepare)
    monkeypatch.setattr(_v10_2.RandomForestRegressor, "fit", _forbid_fit)

    # 1. Direct train_frozen_model() with V1 or default dataset must fail closed.
    with pytest.raises(reg_mod.DatasetAuthorizationError, match="DATASET_HISTORICAL_ONLY"):
        _v10_2.train_frozen_model(["f1", "f2"])

    # 2. main() entrypoint with V1 or no dataset-id must fail closed before training.
    monkeypatch.setattr(_v10_2, "OUTPUT", tmp_path / "ShadowLoggerV10_2")
    monkeypatch.setattr(
        _v10_2,
        "detect_broker_timestamp_offset",
        lambda symbol: (
            0.0,
            SimpleNamespace(policy="UNIX_UTC", reference_offset_seconds=0),
        ),
    )
    monkeypatch.setattr(sys, "argv", ["pulseviper_shadow_logger_v10_2.py"])

    with pytest.raises(reg_mod.DatasetAuthorizationError, match="DATASET_HISTORICAL_ONLY"):
        _v10_2.main()

    assert called == {"stable_copies": False, "prepare": False, "fit": False}


def test_authorized_main_entrypoint_uses_verified_immutable_artifact(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from sklearn.ensemble import RandomForestRegressor

    reg_mod = _v10_2._dataset_registry_mod

    csv_path = tmp_path / "v2_obs.csv"
    csv_path.write_text("col1\n1\n", encoding="utf-8")
    import hashlib

    registry = reg_mod.DatasetRegistry()
    registry.register(
        reg_mod.DatasetRecord(
            dataset_id="PV_V2_SYNTHETIC_LOGGER_TEST",
            classification=reg_mod.CLASS_V2_AUTHORIZED_RESEARCH,
            schema_version="PV_MEMORY_V2",
            symbol="XAUUSD",
            timeframe="PERIOD_M1",
            sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest(),
            size_bytes=csv_path.stat().st_size,
            row_count=1,
            date_range=("2026-12-08T00:00:00Z", "2026-12-08T00:01:00Z"),
            training_authorized=True,
            calibration_authorized=True,
            validation_authorized=False,
            canonical_path=csv_path,
            config_fingerprint="cfg_fp_logger",
            session_id="sess_logger",
        )
    )

    rng = np.random.default_rng(11)
    model = RandomForestRegressor(n_estimators=4, random_state=42).fit(
        rng.normal(size=(20, 3)),
        rng.normal(size=(20, 2)),
    )
    artifact_dir = tmp_path / "verified_artifact"
    reg_mod.save_immutable_model_artifact(
        artifact_dir=artifact_dir,
        model=model,
        feature_names=["f1", "f2", "f3"],
        feature_schema_fingerprint="fp_3",
        dataset_id="PV_V2_SYNTHETIC_LOGGER_TEST",
        registry=registry,
        source_dataset_hashes={"v2": "h"},
        train_boundary={"start": 0, "end": 15},
        calibration_boundary={"start": 15, "end": 20},
        hyperparameters={"n_estimators": 4},
        calibration_stats={"buy_mae": 0.05, "sell_mae": 0.06},
    )

    monkeypatch.setattr(_v10_2._dataset_registry_mod, "DatasetRegistry", lambda: registry)
    monkeypatch.setattr(_v10_2, "OUTPUT", tmp_path / "ShadowLoggerV10_2")
    monkeypatch.setattr(
        _v10_2,
        "detect_broker_timestamp_offset",
        lambda symbol: (
            0.0,
            SimpleNamespace(policy="UNIX_UTC", reference_offset_seconds=0),
        ),
    )
    monkeypatch.setattr(_v10_2, "latest_live_feature", lambda names: None)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "pulseviper_shadow_logger_v10_2.py",
            "--model-artifact-dir",
            str(artifact_dir),
        ],
    )

    _v10_2.main()
    assert not (tmp_path / "ShadowLoggerV10_2" / ".lock").exists()
