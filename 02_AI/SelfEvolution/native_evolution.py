from __future__ import annotations

import argparse
import importlib
import json
from typing import Any

import numpy as np
import pandas as pd

VERSION = "PULSEVIPER_NATIVE_EVOLUTION_V1"
HORIZON = 12
LOOKBACK = 35
MIN_TRAIN_EVENTS = 20
MIN_TEST_EVENTS = 10


def prepare(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"time", "open", "high", "low", "close"}
    if not isinstance(frame, pd.DataFrame) or not required.issubset(frame.columns):
        raise ValueError("M5_OHLC_REQUIRED")
    data = frame.copy()
    data["time"] = pd.to_datetime(data["time"], utc=True, errors="raise")
    if bool(data["time"].isna().any()) or bool(data["time"].duplicated().any()):
        raise ValueError("INVALID_OR_DUPLICATE_M5_TIMES")
    data = data.sort_values("time").reset_index(drop=True)
    for col in ("open", "high", "low", "close"):
        data[col] = pd.to_numeric(data[col], errors="raise")
    p = data[["open", "high", "low", "close"]].to_numpy(dtype=np.float64)
    if not bool(np.isfinite(p).all()) or not bool((p > 0).all()):
        raise ValueError("INVALID_PRICES")
    if not bool(np.all(p[:, 1] >= np.maximum.reduce([p[:, 0], p[:, 2], p[:, 3]])) and np.all(p[:, 2] <= np.minimum.reduce([p[:, 0], p[:, 1], p[:, 3]]))):
        raise ValueError("INVALID_OHLC_GEOMETRY")
    return data


def features(data: pd.DataFrame) -> dict[str, np.ndarray]:
    o = data["open"].to_numpy(dtype=np.float64)
    h = data["high"].to_numpy(dtype=np.float64)
    l = data["low"].to_numpy(dtype=np.float64)
    c = data["close"].to_numpy(dtype=np.float64)
    span = np.maximum(h - l, 1e-8)
    upper = (h - np.maximum(o, c)) / span
    lower = (np.minimum(o, c) - l) / span
    body = (c - o) / span
    span_series = pd.Series(span)
    rolling_median = (
        span_series.rolling(window=60, min_periods=1)
        .median()
        .to_numpy(dtype=np.float64)
    )
    momentum = np.zeros(len(c), dtype=np.float64)
    momentum[3:] = (c[3:] - c[:-3]) / np.maximum(rolling_median[3:], 1e-8)
    position = (c - l) / span
    return {"upper_wick": upper, "lower_wick": lower, "body": body, "momentum3": momentum, "close_position": position}


def evaluate(data: pd.DataFrame) -> dict[str, Any]:
    n = len(data)
    if n < LOOKBACK + HORIZON + 1:
        raise ValueError("INSUFFICIENT_M5_HISTORY")
    t = data["time"]
    # Only decisions with a fully observed future horizon enter research.
    # Weekend/session gaps are excluded, not treated as price outcomes.
    consecutive = (t.diff().dt.total_seconds().fillna(300) == 300).to_numpy(dtype=bool)
    eligible = np.zeros(n, dtype=bool)
    for i in range(LOOKBACK - 1, n - HORIZON):
        eligible[i] = bool(consecutive[i - LOOKBACK + 2:i + HORIZON + 1].all())
    x = features(data)
    close = data["close"].to_numpy(dtype=np.float64)
    high = data["high"].to_numpy(dtype=np.float64)
    low = data["low"].to_numpy(dtype=np.float64)
    bar_range = high - low
    atr = np.asarray(pd.Series(bar_range).rolling(14, min_periods=14).mean(), dtype=np.float64)
    # Score event -> next 12 completed bars; no intra-horizon execution claims.
    future = np.full(n, np.nan, dtype=np.float64)
    for i in range(n - HORIZON):
        if np.isfinite(atr[i]) and atr[i] > 0:
            future[i] = (close[i + HORIZON] - close[i]) / atr[i]

    # Purge boundaries so an event's forward horizon stays within its split.
    split = int(n * 0.65)
    train_allowed = eligible.copy()
    train_allowed[max(0, split - HORIZON):] = False
    test_allowed = eligible.copy()
    test_allowed[:split] = False

    def select_events(signal: np.ndarray, allowed: np.ndarray) -> list[int]:
        selected: list[int] = []
        next_index = 0
        for i in np.flatnonzero(signal & allowed):
            idx = int(i)
            if idx >= next_index and np.isfinite(future[idx]):
                selected.append(idx)
                next_index = idx + HORIZON
        return selected

    proposals: list[dict[str, Any]] = []
    candidate_specs: list[tuple[dict[str, Any], np.ndarray, int]] = []
    for feature_name in sorted(x):
        for direction in (-1, 1):
            for threshold in (0.25, 0.5, 0.75):
                values = x[feature_name]
                # Candidate grammar: thresholded normalized candle feature.
                signal = values >= threshold if direction == 1 else values <= -threshold
                train = select_events(signal, train_allowed)
                if len(train) < MIN_TRAIN_EVENTS:
                    continue
                train_scores = np.array([future[i] for i in train], dtype=np.float64)
                polarity = 1 if float(train_scores.mean()) >= 0 else -1
                record = {
                    "feature": feature_name,
                    "condition": ">=" if direction == 1 else "<=",
                    "threshold": threshold if direction == 1 else -threshold,
                    "learned_direction": "UP" if polarity == 1 else "DOWN",
                    "train_events": len(train),
                    "train_mean_atr": round(float(train_scores.mean() * polarity), 6),
                }
                proposals.append(record)
                candidate_specs.append((record, signal, polarity))

    # Select candidates strictly on TRAIN only; never use holdout for ranking or filtering.
    ranked_specs = sorted(
        candidate_specs,
        key=lambda item: (
            -item[0]["train_mean_atr"],
            item[0]["feature"],
            item[0]["condition"],
            item[0]["threshold"],
        ),
    )
    proposals = [item[0] for item in ranked_specs]

    unstable_selection = False
    train_top2_relative_gap_pct: float | None = None
    if len(proposals) >= 2:
        top1_train = float(proposals[0]["train_mean_atr"])
        top2_train = float(proposals[1]["train_mean_atr"])
        if top1_train <= 0.0:
            unstable_selection = True
            train_top2_relative_gap_pct = 0.0
        else:
            rel_gap = (top1_train - top2_train) / top1_train
            train_top2_relative_gap_pct = round(rel_gap * 100.0, 4)
            unstable_selection = rel_gap <= 0.10

    # Evaluate ONLY the single TRAIN winner on HOLDOUT once; no re-selection.
    holdout_evaluation: dict[str, Any] | None = None
    if ranked_specs:
        winner_record, winner_signal, winner_polarity = ranked_specs[0]
        holdout = select_events(winner_signal, test_allowed)
        if len(holdout) > 0:
            holdout_scores = np.array([future[i] for i in holdout], dtype=np.float64) * winner_polarity
            holdout_mean_atr: float | None = round(float(holdout_scores.mean()), 6)
            holdout_positive_share: float | None = round(float(np.mean(holdout_scores > 0)), 6)
        else:
            holdout_mean_atr = None
            holdout_positive_share = None
        holdout_evaluation = {
            "feature": winner_record["feature"],
            "condition": winner_record["condition"],
            "threshold": winner_record["threshold"],
            "learned_direction": winner_record["learned_direction"],
            "train_events": winner_record["train_events"],
            "train_mean_atr": winner_record["train_mean_atr"],
            "holdout_events": len(holdout),
            "holdout_sufficient_events": len(holdout) >= MIN_TEST_EVENTS,
            "holdout_mean_atr": holdout_mean_atr,
            "holdout_positive_share": holdout_positive_share,
        }
        winner_record["holdout_events"] = len(holdout)
        winner_record["holdout_mean_atr"] = holdout_mean_atr
        winner_record["holdout_positive_share"] = holdout_positive_share

    return {
        "version": VERSION,
        "status": "EXPLORATORY_RESEARCH_ONLY",
        "bars": n,
        "eligible_decisions": int(eligible.sum()),
        "candidate_grammar_size": len(x) * 2 * 3,
        "candidates_with_minimum_events": len(proposals),
        "unstable_selection": unstable_selection,
        "selection_flag": "unstable selection" if unstable_selection else "stable selection",
        "train_top2_relative_gap_pct": train_top2_relative_gap_pct,
        "holdout_evaluation": holdout_evaluation,
        "top_candidates": proposals[:5],
        "selection_warning": "Candidates ranked strictly on TRAIN; single winner evaluated once on holdout (exploratory research, not confirmation).",
        "edge_established": False,
        "trading_authorized": False,
        "production_modified": False,
    }


def sample_data() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    n = 1200
    changes = rng.normal(0, 0.7, n)
    c = 4000 + np.cumsum(changes)
    o = c - rng.normal(0, 0.3, n)
    h = np.maximum(o, c) + rng.uniform(0.1, 0.6, n)
    l = np.minimum(o, c) - rng.uniform(0.1, 0.6, n)
    return pd.DataFrame({"time": pd.date_range("2026-01-01", periods=n, freq="5min", tz="UTC"), "open": o, "high": h, "low": l, "close": c})


def roman_urdu_report(result: dict[str, Any]) -> str:
    bars = int(result.get("bars", 0))
    eligible = int(result.get("eligible_decisions", 0))
    count = int(result.get("candidates_with_minimum_events", 0))
    proposals = result.get("top_candidates", [])
    lines = [
        "=== PULSEVIPER RESEARCH REPORT (Roman Urdu) ===",
        f"Maine {bars} M5 candles dekhi hain; {eligible} decisions research ke liye eligible thay.",
        f"30 experimental feature conditions mein se {count} minimum-event filter se guzreen.",
    ]
    holdout_eval = result.get("holdout_evaluation")
    if holdout_eval:
        lines.append(
            "Research mein sab se upar TRAIN candidate: "
            f"{holdout_eval['feature']} {holdout_eval['condition']} {holdout_eval['threshold']}; "
            f"direction {holdout_eval['learned_direction']}; "
            f"training events {holdout_eval['train_events']}, holdout events {holdout_eval['holdout_events']}."
        )
        lines.append(
            f"Holdout average normalized return {holdout_eval['holdout_mean_atr']} ATR hai. "
            "Yeh exploratory ranking hai, proven edge nahi."
        )
    else:
        lines.append(
            "Abhi reliable comparison ke liye events kam hain. "
            "Zyada contiguous historical M5 data aur untouched validation chahiye."
        )
    lines.append(
        "Natija: koi live trade authorized nahi. "
        "Next: longer history, costs aur independent forward evidence validate karo."
    )
    return "\n".join(lines)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--live-read-only", action="store_true")
    args = parser.parse_args()
    if not args.self_test and not args.live_read_only:
        parser.error("Specify --self-test or --live-read-only")
    try:
        if args.self_test:
            data = sample_data()
            result = evaluate(prepare(data))
            assert result["trading_authorized"] is False
            assert result["edge_established"] is False
            try:
                broken = data.copy()
                broken.loc[5, "time"] = broken.loc[4, "time"]
                prepare(broken)
            except ValueError:
                pass
            else:
                raise AssertionError("DUPLICATE_TIME_TEST_FAILED")
            print("NATIVE_EVOLUTION_SELF_TEST=PASS")
        else:
            orchestrator: Any = importlib.import_module(
                "04_Testing.production_portability.run_xauusd_r03_v2_orchestrator"
            )
            snapshot = orchestrator.acquire_genuine_snapshot()
            orchestrator.verify_snapshot_authority(snapshot)
            if snapshot.is_synthetic is not False or snapshot.canonical_instrument != "XAUUSD":
                raise ValueError("UNTRUSTED_SNAPSHOT")
            result = evaluate(prepare(snapshot.market_data["M5"]))
            result["source"] = "VERIFIED_MT5_M5_SNAPSHOT"
        print(json.dumps(result, indent=2))
        print(roman_urdu_report(result))
        return 0
    except (ValueError, AssertionError, KeyError) as exc:
        print("NATIVE_EVOLUTION_STATUS=BLOCKED", str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())