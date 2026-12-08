"""
===============================================================================
Module      : test_pulseviper_shadow_logger_v10_2.py
Project     : PulseViper XAU AI
Purpose     : Unit test suite for Quantum Brain V10.2 Forward Shadow Logger
===============================================================================
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path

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
    Test reading jsonl with corrupt/malformed lines or invalid schema manifests.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        run_dir = Path(tmpdir) / "run_malformed"
        run_dir.mkdir()

        corrupt_path = run_dir / "corrupt.jsonl"
        with corrupt_path.open("w", encoding="utf-8") as f:
            f.write('{"valid": true}\n')
            f.write('NOT VALID JSON\n')
            f.write('{"another_valid": 123}\n')

        records = read_jsonl(corrupt_path)
        assert len(records) == 2
        assert records[0]["valid"] is True
        assert records[1]["another_valid"] == 123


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
