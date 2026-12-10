
"""Synthetic offline causal market-regime verification."""

from __future__ import annotations

import importlib
import sys

from dataclasses import replace
from pathlib import Path
from typing import Any

import pandas as pd
import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:

    sys.path.insert(
        0,
        str(REPO_ROOT),
    )


regime: Any = importlib.import_module(
    "02_AI.MarketIntelligence.causal_regime_intelligence"
)


core: Any = importlib.import_module(
    "02_AI.Core.market_regime"
)


BASE = 1_796_742_000_000

WIDTH = 60_000

BAR_COUNT = 80

AS_OF = (
    BASE + BAR_COUNT * WIDTH + 2000
)


def make_context() -> Any:

    return regime.RegimeContext(
        broker_id="synthetic_broker",

        server_id="synthetic_server",

        symbol="XAUUSD",

        specification_id="synthetic_spec",

        feed_context_id="synthetic_feed",

        timestamp_authority_id="synthetic_utc",

        timeframe_seconds=60,
    )


def make_policy() -> Any:

    return regime.RegimePolicy(
        atr_period=5,

        volatility_lookback=20,

        volatility_min_periods=10,

        trend_lookback=5,

        transition_confirmation_bars=3,

        max_bar_age_periods=2,

        spread_lookback_seconds=3600,

        min_spread_reference_samples=5,

        max_quote_age_seconds=5,
    )


def make_bars(
    mode: str = "BULLISH",
    context: Any = None,
) -> list[Any]:

    if context is None:

        context = make_context()

    bars = []

    width = (
        context.timeframe_seconds
        * 1000
    )

    for i in range(BAR_COUNT):

        if mode == "BULLISH":

            open_price = (
                2000.0 + i * 0.5
            )

            close_price = open_price + 0.4

        elif mode == "BEARISH":

            open_price = (
                2000.0 - i * 0.5
            )

            close_price = open_price - 0.4

        elif mode == "RANGE":

            open_price = 2000.0

            close_price = (
                2000.1 if i % 2 == 0
                else 1999.9
            )

        elif mode == "FLAT":

            open_price = 2000.0

            close_price = 2000.0

        else:

            raise ValueError(
                "Unknown synthetic mode."
            )

        start = BASE + i * width

        end = start + width

        bars.append(
            regime.CompletedBar(
                bar_id=f"bar_{i}",

                context=context,

                open_utc_msc=start,

                close_utc_msc=end,

                available_utc_msc=end + 100,

                open_price=open_price,

                high_price=(
                    max(open_price, close_price)
                    + 0.1
                ),

                low_price=(
                    min(open_price, close_price)
                    - 0.1
                ),

                close_price=close_price,

                evidence_id=f"bar_evidence_{i}",
            )
        )

    return bars


def make_quotes(
    current_spread: float = 0.2,
    reference_spread: float = 0.2,
    context: Any = None,
    as_of: int = AS_OF,
) -> list[Any]:

    if context is None:

        context = make_context()

    quotes = []

    for i in range(10):

        timestamp = (
            as_of
            - 20_000
            + i * 1000
        )

        quotes.append(
            regime.RegimeQuote(
                quote_id=f"quote_{i}",

                context=context,

                event_utc_msc=timestamp,

                available_utc_msc=timestamp + 10,

                bid=2000.0,

                ask=2000.0 + reference_spread,

                evidence_id=f"quote_evidence_{i}",
            )
        )

    latest = as_of - 1000

    quotes.append(
        regime.RegimeQuote(
            quote_id="latest_quote",

            context=context,

            event_utc_msc=latest,

            available_utc_msc=latest + 10,

            bid=2000.0,

            ask=2000.0 + current_spread,

            evidence_id="latest_quote_evidence",
        )
    )

    return quotes


def evaluate(
    bars: list[Any] | None = None,
    quotes: list[Any] | None = None,
    *,
    context: Any = None,
    policy: Any = None,
    as_of: int = AS_OF,
) -> Any:

    if context is None:

        context = make_context()

    engine = regime.CausalRegimeIntelligence(
        context,

        make_policy()
        if policy is None
        else policy,
    )

    return engine.evaluate(
        make_bars(context=context)
        if bars is None
        else bars,

        make_quotes(context=context, as_of=as_of)
        if quotes is None
        else quotes,

        as_of_utc_msc=as_of,
    )


def test_bullish_regime() -> None:

    report = evaluate()

    assert report.ready is True

    assert report.trend == "BULLISH"

    assert report.live_authorized is False

    assert report.atr_price > 0.0

    assert report.atr_relative > 0.0

    assert report.efficiency == pytest.approx(
        1.0
    )


def test_bearish_regime() -> None:

    report = evaluate(
        bars=make_bars("BEARISH")
    )

    assert report.ready is True

    assert report.trend == "BEARISH"

    assert report.directional_move_atr < 0.0


def test_ranging_regime() -> None:

    report = evaluate(
        bars=make_bars("RANGE")
    )

    assert report.ready is True

    assert report.trend == "RANGE"


def test_flat_path_remains_unknown() -> None:

    report = evaluate(
        bars=make_bars("FLAT")
    )

    assert report.ready is False

    assert report.trend == "UNKNOWN"

    assert report.atr_price is None


def test_existing_core_engine_parity() -> None:

    bars = make_bars()

    policy = make_policy()

    frame = pd.DataFrame({
        "open": [
            bar.open_price
            for bar in bars
        ],

        "high": [
            bar.high_price
            for bar in bars
        ],

        "low": [
            bar.low_price
            for bar in bars
        ],

        "close": [
            bar.close_price
            for bar in bars
        ],

        "time": pd.to_datetime(
            [
                bar.close_utc_msc
                for bar in bars
            ],

            unit="ms",

            utc=True,
        ),
    })

    expected_engine = core.MarketRegimeEngine(
        atr_period=policy.atr_period,

        volatility_lookback=(
            policy.volatility_lookback
        ),

        volatility_min_periods=(
            policy.volatility_min_periods
        ),

        low_volatility_percentile=(
            policy.low_volatility_percentile
        ),

        high_volatility_percentile=(
            policy.high_volatility_percentile
        ),

        trend_lookback=policy.trend_lookback,

        min_trend_efficiency=(
            policy.min_trend_efficiency
        ),

        min_trend_move_atr=(
            policy.min_trend_move_atr
        ),

        strength_move_atr_cap=(
            policy.strength_move_atr_cap
        ),
    )

    expected = expected_engine.generate(
        frame
    ).iloc[-1]

    actual = evaluate(
        bars=bars,
        policy=policy,
    )

    assert actual.trend == (
        expected["regime_trend"]
    )

    assert actual.volatility == (
        expected["regime_volatility"]
    )

    assert actual.raw_state == (
        expected["regime_state"]
    )

    assert actual.atr_price == pytest.approx(
        expected["regime_atr"]
    )

    assert actual.efficiency == pytest.approx(
        expected["regime_efficiency"]
    )

    assert actual.trend_strength == pytest.approx(
        expected["regime_trend_strength"]
    )

    assert actual.utc_time_bucket == (
        expected["regime_time_bucket_utc"]
    )


def test_relative_atr_calculation() -> None:

    bars = make_bars()

    report = evaluate(
        bars=bars
    )

    assert report.atr_relative == pytest.approx(
        report.atr_price / bars[-1].close_price
    )


def test_missing_bars_produces_unknown_state() -> None:

    report = evaluate(
        bars=[]
    )

    assert report.ready is False

    assert report.status == (
        "BAR_EVIDENCE_UNAVAILABLE"
    )

    assert report.raw_state == "UNKNOWN"


def test_insufficient_history() -> None:

    report = evaluate(
        bars=make_bars()[-4:]
    )

    assert report.ready is False

    assert report.status == (
        "INSUFFICIENT_REGIME_HISTORY"
        "_OR_UNDEFINED_FEATURES"
    )


def test_stale_bar_history() -> None:

    report = evaluate(
        bars=make_bars()[:-4]
    )

    assert report.ready is False

    assert report.status == (
        "STALE_BAR_EVIDENCE"
    )


def test_gap_resets_regime_history() -> None:

    bars = make_bars()

    del bars[-5]

    report = evaluate(
        bars=bars
    )

    assert report.contiguous_bar_count == 4

    assert (
        report.excluded_pre_gap_bar_count
        == len(bars) - 4
    )

    assert report.ready is False


def test_sufficient_history_after_gap() -> None:

    bars = make_bars()

    del bars[20]

    report = evaluate(
        bars=bars
    )

    assert report.contiguous_bar_count == 59

    assert report.ready is True


def test_future_bar_excluded() -> None:

    bars = make_bars()

    latest = bars[-1]

    future = replace(
        latest,

        bar_id="future_bar",

        open_utc_msc=(
            latest.close_utc_msc
        ),

        close_utc_msc=(
            latest.close_utc_msc + WIDTH
        ),

        available_utc_msc=(
            latest.close_utc_msc + WIDTH + 100
        ),
    )

    assert evaluate(
        bars=bars
    ) == evaluate(
        bars=bars + [future]
    )


def test_delayed_bar_not_used_before_availability() -> None:

    bars = make_bars()

    bars[-1] = replace(
        bars[-1],

        available_utc_msc=AS_OF + 1,
    )

    assert evaluate(
        bars=bars
    ) == evaluate(
        bars=bars[:-1]
    )


def test_equal_cutoff_bar_excluded() -> None:

    bars = make_bars()

    bars[-1] = replace(
        bars[-1],

        available_utc_msc=AS_OF,
    )

    report = evaluate(
        bars=bars
    )

    assert (
        report.eligible_bar_count
        == BAR_COUNT - 1
    )


def test_unavailable_bar_price_cannot_change_report() -> None:

    bars = make_bars()

    bars[-1] = replace(
        bars[-1],

        available_utc_msc=AS_OF + 1,
    )

    original = evaluate(
        bars=bars
    )

    changed = list(bars)

    changed[-1] = replace(
        changed[-1],

        high_price=5000.0,

        close_price=4900.0,
    )

    assert original == evaluate(
        bars=changed
    )


def test_noncausal_bar_rejected() -> None:

    bar = make_bars()[0]

    with pytest.raises(
        regime.RegimeContractError,

        match="BAR_AVAILABLE_BEFORE_CLOSE",
    ):

        replace(
            bar,

            available_utc_msc=(
                bar.close_utc_msc - 1
            ),
        )


def test_invalid_bar_duration_rejected() -> None:

    bar = make_bars()[0]

    with pytest.raises(
        regime.RegimeContractError,

        match="INVALID_BAR_DURATION",
    ):

        replace(
            bar,

            close_utc_msc=(
                bar.close_utc_msc - 1000
            ),
        )


def test_invalid_ohlc_geometry_rejected() -> None:

    bar = make_bars()[0]

    with pytest.raises(
        regime.RegimeContractError,

        match="INVALID_OHLC_GEOMETRY",
    ):

        replace(
            bar,

            high_price=1000.0,
        )


@pytest.mark.parametrize(
    "invalid",
    [
        float("nan"),

        float("inf"),

        True,

        0.0,

        -1.0,
    ],
)
def test_invalid_bar_price_rejected(
    invalid: Any,
) -> None:

    bar = make_bars()[0]

    with pytest.raises(
        regime.RegimeContractError
    ):

        replace(
            bar,

            close_price=invalid,
        )


def test_duplicate_bar_id_rejected() -> None:

    bars = make_bars()

    with pytest.raises(
        regime.RegimeContractError,

        match="DUPLICATE_BAR_ID",
    ):

        evaluate(
            bars=bars + [bars[0]]
        )


def test_duplicate_bar_start_rejected() -> None:

    bars = make_bars()

    duplicate = replace(
        bars[0],

        bar_id="different_id",
    )

    with pytest.raises(
        regime.RegimeContractError,

        match="DUPLICATE_BAR_START",
    ):

        evaluate(
            bars=bars + [duplicate]
        )


def test_overlapping_bars_rejected() -> None:

    bars = make_bars()

    bar = bars[10]

    bars[10] = replace(
        bar,

        open_utc_msc=(
            bar.open_utc_msc + 1000
        ),

        close_utc_msc=(
            bar.close_utc_msc + 1000
        ),

        available_utc_msc=(
            bar.available_utc_msc + 1000
        ),
    )

    with pytest.raises(
        regime.RegimeContractError,

        match="OVERLAPPING_BARS",
    ):

        evaluate(
            bars=bars
        )


@pytest.mark.parametrize(
    "field",
    [
        "broker_id",

        "server_id",

        "symbol",

        "specification_id",

        "feed_context_id",

        "timestamp_authority_id",
    ],
)
def test_bar_context_mismatch(
    field: str,
) -> None:

    bars = make_bars()

    different = replace(
        make_context(),

        **{field: "different"},
    )

    bars[0] = replace(
        bars[0],

        context=different,
    )

    with pytest.raises(
        regime.RegimeContractError,

        match="BAR_CONTEXT_MISMATCH",
    ):

        evaluate(
            bars=bars
        )


@pytest.mark.parametrize(
    "timeframe",
    [
        60,

        180,

        300,

        900,

        1800,

        3600,

        14400,
    ],
)
def test_supported_timeframes(
    timeframe: int,
) -> None:

    context = replace(
        make_context(),

        timeframe_seconds=timeframe,
    )

    bars = make_bars(
        context=context
    )

    as_of = (
        bars[-1].close_utc_msc + 2000
    )

    report = evaluate(
        context=context,

        bars=bars,

        as_of=as_of,
    )

    assert report.ready is True

    assert report.context.timeframe_seconds == (
        timeframe
    )


def test_invalid_timeframe() -> None:

    with pytest.raises(
        regime.RegimeContractError,

        match="UNSUPPORTED_TIMEFRAME",
    ):

        replace(
            make_context(),

            timeframe_seconds=17,
        )


def test_normal_liquidity_proxy() -> None:

    report = evaluate(
        quotes=make_quotes(
            current_spread=0.2
        )
    )

    assert report.liquidity.state == "NORMAL"

    assert report.liquidity.spread_ratio == (
        pytest.approx(1.0)
    )


def test_tight_liquidity_proxy() -> None:

    report = evaluate(
        quotes=make_quotes(
            current_spread=0.1
        )
    )

    assert report.liquidity.state == "TIGHT"

    assert report.liquidity.spread_ratio == (
        pytest.approx(0.5)
    )


def test_wide_liquidity_proxy() -> None:

    report = evaluate(
        quotes=make_quotes(
            current_spread=0.4
        )
    )

    assert report.liquidity.state == "WIDE"

    assert report.liquidity.spread_ratio == (
        pytest.approx(2.0)
    )


def test_current_quote_excluded_from_reference() -> None:

    report = evaluate(
        quotes=make_quotes(
            current_spread=10.0
        )
    )

    assert (
        report.liquidity.reference_sample_count
        == 10
    )

    assert (
        report.liquidity.reference_median_spread
        == pytest.approx(0.2)
    )


def test_late_reference_quote_excluded() -> None:

    quotes = make_quotes()

    latest = quotes[-1]

    quotes[0] = replace(
        quotes[0],

        available_utc_msc=(
            latest.event_utc_msc + 100
        ),
    )

    report = evaluate(
        quotes=quotes
    )

    assert (
        report.liquidity.reference_sample_count
        == 9
    )


def test_missing_quotes_remain_unknown() -> None:

    report = evaluate(
        quotes=[]
    )

    assert report.ready is True

    assert report.liquidity.state == "UNKNOWN"

    assert report.liquidity.spread_ratio is None


def test_insufficient_reference_quotes() -> None:

    report = evaluate(
        quotes=make_quotes()[-4:]
    )

    assert report.liquidity.state == "UNKNOWN"

    assert report.liquidity.status == (
        "INSUFFICIENT_SPREAD_REFERENCE"
    )


def test_zero_reference_spread_not_divided() -> None:

    report = evaluate(
        quotes=make_quotes(
            reference_spread=0.0
        )
    )

    assert report.liquidity.state == "UNKNOWN"

    assert report.liquidity.status == (
        "ZERO_REFERENCE_SPREAD"
    )

    assert report.liquidity.spread_ratio is None


def test_stale_quote_evidence() -> None:

    quotes = make_quotes()[:-1]

    report = evaluate(
        quotes=quotes
    )

    assert report.liquidity.state == "UNKNOWN"

    assert report.liquidity.status == (
        "STALE_QUOTE_EVIDENCE"
    )


def test_spread_atr_ratio() -> None:

    report = evaluate()

    assert (
        report.liquidity.spread_to_atr_ratio

        == pytest.approx(
            report.liquidity.current_spread_price
            / report.atr_price
        )
    )


def test_future_quote_excluded() -> None:

    quotes = make_quotes()

    future = replace(
        quotes[-1],

        quote_id="future_quote",

        event_utc_msc=AS_OF + 1000,

        available_utc_msc=AS_OF + 1100,

        ask=5000.0,
    )

    assert evaluate(
        quotes=quotes
    ) == evaluate(
        quotes=quotes + [future]
    )


def test_unavailable_quote_excluded() -> None:

    quotes = make_quotes()

    quotes[-1] = replace(
        quotes[-1],

        available_utc_msc=AS_OF + 100,
    )

    assert evaluate(
        quotes=quotes
    ) == evaluate(
        quotes=quotes[:-1]
    )


def test_old_quote_outside_window_excluded() -> None:

    quotes = make_quotes()

    old = replace(
        quotes[0],

        quote_id="old_quote",

        event_utc_msc=AS_OF - 4_000_000,

        available_utc_msc=AS_OF - 3_999_900,

        ask=5000.0,
    )

    assert evaluate(
        quotes=quotes
    ) == evaluate(
        quotes=quotes + [old]
    )


def test_duplicate_quote_rejected() -> None:

    quotes = make_quotes()

    with pytest.raises(
        regime.RegimeContractError,

        match="DUPLICATE_QUOTE_ID",
    ):

        evaluate(
            quotes=quotes + [quotes[0]]
        )


def test_duplicate_quote_timestamp_rejected() -> None:

    quotes = make_quotes()

    duplicate = replace(
        quotes[0],

        quote_id="duplicate_timestamp",
    )

    with pytest.raises(
        regime.RegimeContractError,

        match="DUPLICATE_QUOTE_TIMESTAMP",
    ):

        evaluate(
            quotes=quotes + [duplicate]
        )


def test_quote_context_mismatch_rejected() -> None:

    quotes = make_quotes()

    quotes[0] = replace(
        quotes[0],

        context=replace(
            make_context(),

            feed_context_id="different_feed",
        ),
    )

    with pytest.raises(
        regime.RegimeContractError,

        match="QUOTE_CONTEXT_MISMATCH",
    ):

        evaluate(
            quotes=quotes
        )


def test_invalid_quote_geometry() -> None:

    with pytest.raises(
        regime.RegimeContractError,

        match="INVALID_BID_ASK_GEOMETRY",
    ):

        replace(
            make_quotes()[0],

            ask=1999.0,
        )


def test_noncausal_quote_rejected() -> None:

    quote = make_quotes()[0]

    with pytest.raises(
        regime.RegimeContractError,

        match="NON_CAUSAL_QUOTE_AVAILABILITY",
    ):

        replace(
            quote,

            available_utc_msc=(
                quote.event_utc_msc - 1
            ),
        )


def test_initial_regime_requires_confirmation() -> None:

    result = regime.summarize_transitions(
        [
            "BULLISH_NORMAL_VOL",

            "BULLISH_NORMAL_VOL",
        ],

        confirmation_bars=3,
    )

    assert result.confirmed_state == "UNKNOWN"

    assert result.transition_pending is True

    assert result.candidate_run_length == 2


def test_initial_regime_confirmation() -> None:

    result = regime.summarize_transitions(
        ["BULLISH_NORMAL_VOL"] * 3,

        confirmation_bars=3,
    )

    assert result.confirmed_state == (
        "BULLISH_NORMAL_VOL"
    )

    assert result.transition_count == 0

    assert result.transition_pending is False


def test_single_bar_transition_not_confirmed() -> None:

    result = regime.summarize_transitions(
        ["BULLISH_NORMAL_VOL"] * 5
        + ["BEARISH_HIGH_VOL"],

        confirmation_bars=3,
    )

    assert result.confirmed_state == (
        "BULLISH_NORMAL_VOL"
    )

    assert result.candidate_state == (
        "BEARISH_HIGH_VOL"
    )

    assert result.transition_pending is True


def test_confirmed_regime_transition() -> None:

    result = regime.summarize_transitions(
        ["BULLISH_NORMAL_VOL"] * 5
        + ["BEARISH_HIGH_VOL"] * 3,

        confirmation_bars=3,
    )

    assert result.confirmed_state == (
        "BEARISH_HIGH_VOL"
    )

    assert result.transition_count == 1

    assert result.confirmed_age_bars == 1


def test_interrupted_transition_resets_candidate() -> None:

    result = regime.summarize_transitions(
        ["BULLISH_NORMAL_VOL"] * 5

        + ["BEARISH_HIGH_VOL"] * 2

        + ["BULLISH_NORMAL_VOL"]

        + ["BEARISH_HIGH_VOL"],

        confirmation_bars=3,
    )

    assert result.confirmed_state == (
        "BULLISH_NORMAL_VOL"
    )

    assert result.candidate_run_length == 1

    assert result.transition_count == 0


def test_unknown_resets_confirmed_state() -> None:

    result = regime.summarize_transitions(
        ["BULLISH_NORMAL_VOL"] * 5
        + ["UNKNOWN"],

        confirmation_bars=3,
    )

    assert result.confirmed_state == "UNKNOWN"

    assert result.confirmed_age_bars == 0


def test_regime_age_counts_confirmed_bars() -> None:

    result = regime.summarize_transitions(
        ["RANGE_NORMAL_VOL"] * 8,

        confirmation_bars=3,
    )

    assert result.confirmed_age_bars == 6


def test_transition_count_tracks_multiple_changes() -> None:

    result = regime.summarize_transitions(
        ["BULLISH_NORMAL_VOL"] * 3

        + ["BEARISH_HIGH_VOL"] * 3

        + ["RANGE_LOW_VOL"] * 3,

        confirmation_bars=3,
    )

    assert result.transition_count == 2

    assert result.confirmed_state == (
        "RANGE_LOW_VOL"
    )


def test_input_order_does_not_change_report() -> None:

    bars = make_bars()

    quotes = make_quotes()

    assert evaluate(
        bars=bars,

        quotes=quotes,
    ) == evaluate(
        bars=list(reversed(bars)),

        quotes=list(reversed(quotes)),
    )


def test_invalid_transition_policy() -> None:

    with pytest.raises(
        regime.RegimeContractError,

        match="INVALID_INTEGER",
    ):

        replace(
            make_policy(),

            transition_confirmation_bars=0,
        )


def test_invalid_spread_thresholds() -> None:

    with pytest.raises(
        regime.RegimeContractError,

        match="INVALID_SPREAD_THRESHOLDS",
    ):

        replace(
            make_policy(),

            low_spread_ratio=1.2,
        )


def test_invalid_volatility_thresholds() -> None:

    with pytest.raises(
        regime.RegimeContractError,

        match="INVALID_VOLATILITY_THRESHOLDS",
    ):

        replace(
            make_policy(),

            low_volatility_percentile=80.0,
        )


def test_trend_and_liquidity_are_independent_dimensions() -> None:

    tight = evaluate(
        quotes=make_quotes(
            current_spread=0.1
        )
    )

    wide = evaluate(
        quotes=make_quotes(
            current_spread=0.5
        )
    )

    assert tight.trend == wide.trend

    assert tight.raw_state == wide.raw_state

    assert tight.liquidity.state == "TIGHT"

    assert wide.liquidity.state == "WIDE"


def test_repeated_evaluation_does_not_advance_confirmation() -> None:

    context = make_context()

    engine = regime.CausalRegimeIntelligence(
        context,

        make_policy(),
    )

    bars = make_bars()

    quotes = make_quotes()

    original = engine.evaluate(
        bars,

        quotes,

        as_of_utc_msc=AS_OF,
    )

    repeated = engine.evaluate(
        bars,

        quotes,

        as_of_utc_msc=AS_OF,
    )

    assert original == repeated
