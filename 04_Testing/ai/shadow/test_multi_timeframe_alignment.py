
"""Synthetic multi-timeframe causal alignment tests."""

from __future__ import annotations

import importlib
import random
import sys

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[3]

if str(ROOT) not in sys.path:

    sys.path.insert(
        0,
        str(ROOT),
    )


mtf: Any = importlib.import_module(
    "02_AI.MarketIntelligence.multi_timeframe_alignment"
)

regime: Any = importlib.import_module(
    "02_AI.MarketIntelligence.causal_regime_intelligence"
)


BASE = (
    1_796_742_000_000
    // 14_400_000
    * 14_400_000
)

DECISION = BASE + 1000


def make_context() -> Any:

    return mtf.MultiTimeframeContext(
        broker_id="synthetic_broker",

        server_id="synthetic_server",

        symbol="XAUUSD",

        specification_id="synthetic_specification",

        timestamp_authority_id="synthetic_utc",

        feeds=tuple(
            mtf.TimeframeFeed(
                timeframe=name,

                feed_context_id=f"feed_{name}",
            )

            for name, _ in mtf.TIMEFRAMES
        ),
    )


def make_policy(
    *,
    minimum: int = 4,
    maximum: int = 8,
    max_age: int = 2,
) -> Any:

    return mtf.MultiTimeframeAlignmentPolicy(
        histories=tuple(
            mtf.TimeframeHistoryPolicy(
                timeframe=name,

                minimum_contiguous_bars=minimum,

                maximum_history_bars=maximum,

                maximum_bar_age_periods=max_age,
            )

            for name, _ in mtf.TIMEFRAMES
        )
    )


def make_engine() -> Any:

    return mtf.MultiTimeframeAlignmentEngine(
        make_context(),

        make_policy(),
    )


def make_bar(
    context: Any,
    timeframe: str,
    *,
    start: int,
    identifier: str,
    delay: int = 100,
    price: float = 2600.0,
) -> Any:

    width = (
        mtf.TIMEFRAME_SECONDS[timeframe]
        * 1000
    )

    return regime.CompletedBar(
        bar_id=identifier,

        context=context.regime_context(
            timeframe
        ),

        open_utc_msc=start,

        close_utc_msc=start + width,

        available_utc_msc=(
            start + width + delay
        ),

        open_price=price,

        high_price=price + 2.0,

        low_price=price - 1.0,

        close_price=price + 0.5,

        evidence_id=f"evidence_{identifier}",
    )


def make_histories(
    *,
    count: int = 10,
) -> dict[str, list[Any]]:

    context = make_context()

    histories: dict[
        str,
        list[Any],
    ] = {}

    for timeframe, seconds in mtf.TIMEFRAMES:

        width = seconds * 1000

        start = BASE - count * width

        histories[timeframe] = [
            make_bar(
                context,

                timeframe,

                start=start + index * width,

                identifier=(
                    f"{timeframe}_{index}"
                ),

                price=2600.0 + index,
            )

            for index in range(count)
        ]

    return histories


def align(
    histories: (
        dict[str, list[Any]] | None
    ) = None,
    *,
    decision: int = DECISION,
) -> Any:

    return make_engine().align(
        make_histories()
        if histories is None
        else histories,

        decision_utc_msc=decision,
    )


def test_all_five_timeframes_ready() -> None:

    snapshot = align()

    assert snapshot.all_timeframes_ready is True

    assert snapshot.ready_timeframe_count == 5

    assert snapshot.unavailable_timeframes == ()

    assert snapshot.status == (
        "ALL_TIMEFRAMES_READY"
    )

    assert snapshot.live_authorized is False

    assert len(snapshot.snapshot_sha256) == 64


def test_canonical_timeframe_order() -> None:

    snapshot = align()

    assert tuple(
        item.timeframe

        for item in snapshot.histories
    ) == (
        "M1",
        "M5",
        "M15",
        "H1",
        "H4",
    )


@pytest.mark.parametrize(
    "timeframe",
    ["M1", "M5", "M15", "H1", "H4"],
)
def test_history_truncation(
    timeframe: str,
) -> None:

    history = align().history(
        timeframe
    )

    assert history.eligible_bar_count == 10

    assert history.contiguous_bar_count == 10

    assert history.retained_bar_count == 8

    assert history.excluded_pre_gap_bar_count == 0

    assert len(history.bars) == 8

    assert history.latest_bar_close_utc_msc == BASE


def test_latest_available_input_precedes_decision() -> None:

    snapshot = align()

    assert (
        snapshot.latest_input_available_utc_msc
        == BASE + 100
    )

    assert (
        snapshot.latest_input_available_utc_msc
        < snapshot.decision_utc_msc
    )


def test_future_closed_bars_do_not_change_snapshot() -> None:

    histories = make_histories()

    original = align(histories)

    for timeframe, _ in mtf.TIMEFRAMES:

        histories[timeframe].append(
            make_bar(
                make_context(),

                timeframe,

                start=BASE,

                identifier=f"future_{timeframe}",
            )
        )

    extended = align(
        histories
    )

    assert extended == original


@pytest.mark.parametrize(
    "delay",
    [1000, 1001, 60_000],
)
def test_delayed_bar_unavailable_at_cutoff(
    delay: int,
) -> None:

    histories = make_histories()

    latest = histories["M1"][-1]

    histories["M1"][-1] = replace(
        latest,

        available_utc_msc=BASE + delay,
    )

    result = align(
        histories
    ).history("M1")

    assert result.eligible_bar_count == 9

    assert result.latest_bar_close_utc_msc == (
        BASE - 60_000
    )


def test_bar_available_exactly_at_decision_excluded() -> None:

    histories = make_histories()

    latest = histories["M5"][-1]

    histories["M5"][-1] = replace(
        latest,

        available_utc_msc=DECISION,
    )

    before = align(
        histories,

        decision=DECISION,
    )

    after = align(
        histories,

        decision=DECISION + 1,
    )

    assert before.history(
        "M5"
    ).eligible_bar_count == 9

    assert after.history(
        "M5"
    ).eligible_bar_count == 10


def test_future_payload_cannot_change_earlier_snapshot() -> None:

    histories = make_histories()

    future = make_bar(
        make_context(),

        "M1",

        start=BASE,

        identifier="future",
    )

    histories["M1"].append(
        future
    )

    first = align(
        histories
    )

    histories["M1"][-1] = replace(
        future,

        high_price=9999.0,
    )

    second = align(
        histories
    )

    assert first == second


def test_missing_timeframe_explicitly_preserved() -> None:

    histories = make_histories()

    del histories["H4"]

    snapshot = align(
        histories
    )

    missing = snapshot.history(
        "H4"
    )

    assert missing.status == (
        "NO_AVAILABLE_BARS"
    )

    assert missing.ready is False

    assert missing.bars == ()

    assert snapshot.ready_timeframe_count == 4

    assert snapshot.all_timeframes_ready is False

    assert snapshot.unavailable_timeframes == (
        "H4",
    )


def test_empty_history_mapping() -> None:

    snapshot = align({})

    assert snapshot.ready_timeframe_count == 0

    assert snapshot.all_timeframes_ready is False

    assert len(
        snapshot.unavailable_timeframes
    ) == 5

    assert (
        snapshot.latest_input_available_utc_msc
        is None
    )


def test_stale_history() -> None:

    histories = make_histories()

    histories["M1"] = (
        histories["M1"][:-2]
    )

    snapshot = align(
        histories
    )

    history = snapshot.history(
        "M1"
    )

    assert history.status == (
        "STALE_TIMEFRAME"
    )

    assert history.ready is False

    assert history.bar_age_msc == (
        121_000
    )


def test_exact_staleness_boundary_is_eligible() -> None:

    histories = make_histories()

    histories["M1"] = (
        histories["M1"][:-2]
    )

    result = align(
        histories,

        decision=BASE,
    ).history("M1")

    assert result.bar_age_msc == 120_000

    assert result.ready is True


def test_insufficient_warmup_history() -> None:

    histories = make_histories()

    histories["M15"] = (
        histories["M15"][-3:]
    )

    result = align(
        histories
    ).history("M15")

    assert result.status == (
        "INSUFFICIENT_CONTIGUOUS_HISTORY"
    )

    assert result.retained_bar_count == 3

    assert result.ready is False


def test_gap_discards_pre_gap_history() -> None:

    histories = make_histories()

    del histories["M5"][5]

    result = align(
        histories
    ).history("M5")

    assert result.eligible_bar_count == 9

    assert result.contiguous_bar_count == 4

    assert result.excluded_pre_gap_bar_count == 5

    assert result.retained_bar_count == 4

    assert result.ready is True


def test_recent_gap_requires_new_warmup() -> None:

    histories = make_histories()

    del histories["M5"][8]

    result = align(
        histories
    ).history("M5")

    assert result.contiguous_bar_count == 1

    assert result.ready is False

    assert result.status == (
        "INSUFFICIENT_CONTIGUOUS_HISTORY"
    )


def test_missing_middle_bar_is_not_fabricated() -> None:

    histories = make_histories()

    deleted = histories["M1"].pop(5)

    result = align(
        histories
    ).history("M1")

    assert all(
        bar.bar_id != deleted.bar_id

        for bar in result.bars
    )

    assert result.contiguous_bar_count == 4


def test_out_of_order_delivery_sorted_causally() -> None:

    histories = make_histories()

    original = align(
        histories
    )

    rng = random.Random(
        123
    )

    for bars in histories.values():

        rng.shuffle(
            bars
        )

    shuffled = align(
        histories
    )

    assert shuffled == original


def test_duplicate_bar_id_rejected() -> None:

    histories = make_histories()

    histories["M1"][1] = replace(
        histories["M1"][1],

        bar_id=histories["M1"][0].bar_id,
    )

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="DUPLICATE_BAR_ID",
    ):

        align(histories)


def test_duplicate_bar_start_rejected() -> None:

    histories = make_histories()

    histories["M1"].append(
        replace(
            histories["M1"][0],

            bar_id="duplicate_start",
        )
    )

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="DUPLICATE_BAR_START",
    ):

        align(histories)


def test_overlapping_bars_rejected() -> None:

    histories = make_histories()

    first = histories["M1"][0]

    histories["M1"].append(
        make_bar(
            make_context(),

            "M1",

            start=(
                first.open_utc_msc
                + 30_000
            ),

            identifier="overlapping_bar",
        )
    )

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="OVERLAPPING_COMPLETED_BARS",
    ):

        align(histories)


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
def test_mixed_feed_context_rejected(
    field: str,
) -> None:

    histories = make_histories()

    first = histories["M1"][0]

    modified_context = replace(
        first.context,

        **{field: "different"},
    )

    histories["M1"][0] = replace(
        first,

        context=modified_context,
    )

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="BAR_CONTEXT_MISMATCH",
    ):

        align(histories)


def test_wrong_timeframe_context_rejected() -> None:

    histories = make_histories()

    histories["M1"].append(
        histories["M5"][0]
    )

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="BAR_CONTEXT_MISMATCH",
    ):

        align(histories)


def test_unavailable_wrong_context_does_not_leak() -> None:

    histories = make_histories()

    original = align(
        histories
    )

    future = make_bar(
        make_context(),

        "M5",

        start=BASE,

        identifier="future_wrong_context",
    )

    histories["M1"].append(
        future
    )

    assert align(
        histories
    ) == original


def test_unknown_input_timeframe_rejected() -> None:

    histories = make_histories()

    histories["D1"] = []

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="UNDECLARED_INPUT_TIMEFRAME",
    ):

        align(histories)


def test_non_bar_input_rejected() -> None:

    histories = make_histories()

    histories["M1"].append(
        {"close": 2600.0}
    )

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="COMPLETED_BAR_REQUIRED",
    ):

        align(histories)


def test_missing_feed_definition_rejected() -> None:

    context = make_context()

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="INCOMPLETE_OR_UNORDERED_TIMEFRAME_FEEDS",
    ):

        replace(
            context,

            feeds=context.feeds[:-1],
        )


def test_reordered_feed_definition_rejected() -> None:

    context = make_context()

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="INCOMPLETE_OR_UNORDERED_TIMEFRAME_FEEDS",
    ):

        replace(
            context,

            feeds=tuple(
                reversed(context.feeds)
            ),
        )


def test_mutable_feed_list_rejected() -> None:

    context = make_context()

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="FEEDS_MUST_BE_IMMUTABLE_TUPLE",
    ):

        replace(
            context,

            feeds=list(
                context.feeds
            ),
        )


def test_missing_history_policy_rejected() -> None:

    policy = make_policy()

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="INCOMPLETE_OR_UNORDERED_HISTORY_POLICIES",
    ):

        replace(
            policy,

            histories=policy.histories[:-1],
        )


def test_invalid_history_limit_rejected() -> None:

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="MINIMUM_EXCEEDS_HISTORY_LIMIT",
    ):

        mtf.TimeframeHistoryPolicy(
            timeframe="M1",

            minimum_contiguous_bars=100,

            maximum_history_bars=10,

            maximum_bar_age_periods=2,
        )


@pytest.mark.parametrize(
    "value",
    [0, -1, True, 1.5, "1"],
)
def test_invalid_history_policy_integer(
    value: Any,
) -> None:

    with pytest.raises(
        mtf.MultiTimeframeContractError
    ):

        mtf.TimeframeHistoryPolicy(
            timeframe="M1",

            minimum_contiguous_bars=value,

            maximum_history_bars=10,

            maximum_bar_age_periods=2,
        )


@pytest.mark.parametrize(
    "value",
    [0, -1, True, 1.5, "123", 10**14],
)
def test_invalid_decision_timestamp(
    value: Any,
) -> None:

    with pytest.raises(
        mtf.MultiTimeframeContractError
    ):

        align(
            decision=value
        )


def test_retained_price_change_alters_snapshot_hash() -> None:

    histories = make_histories()

    original = align(
        histories
    )

    bar = histories["M1"][-1]

    histories["M1"][-1] = replace(
        bar,

        close_price=(
            bar.close_price + 0.25
        ),
    )

    changed = align(
        histories
    )

    assert (
        original.snapshot_sha256

        != changed.snapshot_sha256
    )


def test_policy_change_alters_identity() -> None:

    histories = make_histories()

    original = align(
        histories
    )

    changed = (
        mtf.MultiTimeframeAlignmentEngine(
            make_context(),

            make_policy(
                maximum=9
            ),
        ).align(
            histories,

            decision_utc_msc=DECISION,
        )
    )

    assert (
        original.policy_sha256

        != changed.policy_sha256
    )

    assert (
        original.snapshot_sha256

        != changed.snapshot_sha256
    )


def test_context_fingerprint_deterministic() -> None:

    assert (
        make_context().fingerprint_sha256

        == make_context().fingerprint_sha256
    )


def test_policy_fingerprint_deterministic() -> None:

    assert (
        make_policy().fingerprint_sha256

        == make_policy().fingerprint_sha256
    )


def test_batch_and_single_alignment_match() -> None:

    histories = make_histories()

    engine = make_engine()

    decisions = (
        BASE - 1000,

        BASE + 100,

        BASE + 101,

        DECISION,
    )

    batch = engine.align_many(
        histories,

        decision_times_utc_msc=decisions,
    )

    singles = tuple(
        engine.align(
            histories,

            decision_utc_msc=decision,
        )

        for decision in decisions
    )

    assert batch == singles


def test_batch_rejects_duplicate_decisions() -> None:

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="DECISIONS_NOT_STRICTLY_ORDERED",
    ):

        make_engine().align_many(
            make_histories(),

            decision_times_utc_msc=(
                DECISION,

                DECISION,
            ),
        )


def test_batch_rejects_backward_decisions() -> None:

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="DECISIONS_NOT_STRICTLY_ORDERED",
    ):

        make_engine().align_many(
            make_histories(),

            decision_times_utc_msc=(
                DECISION,

                DECISION - 1,
            ),
        )


def test_late_history_cannot_change_earlier_cutoff() -> None:

    histories = make_histories()

    delayed = histories["M1"].pop(7)

    first = align(
        histories
    )

    histories["M1"].append(
        replace(
            delayed,

            available_utc_msc=(
                DECISION + 100
            ),
        )
    )

    second = align(
        histories
    )

    assert second == first

    later = align(
        histories,

        decision=DECISION + 101,
    )

    assert later.history(
        "M1"
    ).contiguous_bar_count == 10


def test_unknown_snapshot_history_rejected() -> None:

    with pytest.raises(
        mtf.MultiTimeframeContractError,

        match="UNDECLARED_TIMEFRAME",
    ):

        align().history(
            "D1"
        )


def test_default_policies_cover_all_timeframes() -> None:

    engine = (
        mtf.MultiTimeframeAlignmentEngine(
            make_context()
        )
    )

    assert len(
        engine.policy.histories
    ) == 5

    for policy in engine.policy.histories:

        assert policy.minimum_contiguous_bars == 60

        assert policy.maximum_history_bars == 256

        assert policy.maximum_bar_age_periods == 2
