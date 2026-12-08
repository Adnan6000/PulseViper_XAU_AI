from __future__ import annotations

import importlib
import numpy as np
import pandas as pd

planner = importlib.import_module("02_AI.MarketIntelligence.r03_signal_planner")
mtf = importlib.import_module("02_AI.MarketIntelligence.r03_mtf_reasoning")


def sample_market() -> dict[str, pd.DataFrame]:
    decision = pd.Timestamp("2026-10-28T12:00:00Z")
    frames = {}
    for tf in mtf.TIMEFRAMES:
        interval = pd.Timedelta(minutes=mtf.MINUTES[tf])
        times = [decision - interval * (30 - i) for i in range(30)]
        closes = np.linspace(4000.0, 4003.0, 30)
        frames[tf] = pd.DataFrame({
            "time": times,
            "open": closes - 0.1,
            "high": closes + 0.4,
            "low": closes - 0.4,
            "close": closes,
        })
    return frames


def test_planner_never_trades() -> None:
    result = planner.plan(sample_market(), "2026-10-28T12:00:00Z")
    assert result["trade_authorized"] is False
    assert result["edge_established"] is False
    assert "BUY:" in planner.speak(result)
    assert "SELL:" in planner.speak(result)


def test_future_forming_candle_ignored() -> None:
    market = sample_market()
    before = planner.plan(market, "2026-10-28T12:00:00Z")
    future = market["M5"].iloc[[-1]].copy()
    future["time"] = pd.Timestamp("2026-10-28T12:00:00Z")
    future["open"] = 4100.0
    future["high"] = 4110.0
    future["low"] = 4090.0
    future["close"] = 4105.0
    market["M5"] = pd.concat([market["M5"], future], ignore_index=True)
    after = planner.plan(market, "2026-10-28T12:00:00Z")
    assert before == after


def test_invalid_price_rejected() -> None:
    market = sample_market()
    market["M5"].loc[0, "low"] = -1.0
    try:
        planner.plan(market, "2026-10-28T12:00:00Z")
    except mtf.MTFError:
        pass
    else:
        raise AssertionError("Negative prices must be blocked")
