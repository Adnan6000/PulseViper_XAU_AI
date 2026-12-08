from __future__ import annotations

import importlib
import json

bridge = importlib.import_module('02_AI.MarketIntelligence.r03_chart_bridge')


def test_html_render_is_offline() -> None:
    report = {
        'broker_symbol':'XAUUSD', 'decision_time_utc':'2026-10-28T10:00:00Z',
        'decision':'WAIT','reason':'Test', 'h1_structure':'UPWARD',
        'h4_structure':'UPWARD','last_closed_m5_price':4000.0,
        'buy_setup':{'trigger_above':4002.0,'eligible':True,'stop_loss':3998.0,'target_1':4006.0,'target_2':4010.0},
        'sell_setup':{'trigger_below':3995.0,'eligible':False,'stop_loss':4004.0,'target_1':3991.0,'target_2':3986.0},
    }
    bars=[{'time':'2026-10-28T09:55:00Z','open':3999.0,'high':4001.0,'low':3998.0,'close':4000.0}]
    rendered=bridge.make_html(report,bars)
    assert 'Canvas' not in rendered or '<canvas' in rendered
    assert '4002.0' in rendered and 'SELL' in rendered
    assert 'https://' not in rendered and 'fetch(' not in rendered
    assert 'NO LIVE TRADING' in rendered


def test_empty_candles_blocked() -> None:
    try:
        bridge.make_html({},[])
    except ValueError as exc:
        assert str(exc)=='NO_COMPLETED_CANDLES'
    else:
        raise AssertionError('must block')
