
"""Synthetic Quantum Brain multi-timeframe feature tests."""

from __future__ import annotations

import importlib
import math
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


features: Any = importlib.import_module(
    "02_AI.MarketIntelligence.multi_timeframe_features"
)

alignment: Any = importlib.import_module(
    "02_AI.MarketIntelligence.multi_timeframe_alignment"
)

protocol: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

alignment_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_multi_timeframe_alignment"
)


BASE = alignment_tests.BASE

DECISION = alignment_tests.DECISION


def make_histories(
    *,
    count: int = 150,
    direction: int = 1,
) -> dict[str, list[Any]]:

    context = alignment_tests.make_context()

    histories: dict[
        str,
        list[Any],
    ] = {}

    for timeframe, seconds in (
        alignment.TIMEFRAMES
    ):

        width = seconds * 1000

        start = BASE - count * width

        histories[timeframe] = [
            alignment_tests.make_bar(
                context,

                timeframe,

                start=start + index * width,

                identifier=(
                    f"{timeframe}_{index}"
                ),

                price=(
                    2600.0
                    + direction * index
                ),
            )

            for index in range(count)
        ]

    return histories


def make_engine(
    *,
    feature_policy: Any = None,

    alignment_policy: Any = None,
) -> Any:

    return features.MultiTimeframeFeatureEngine(
        alignment_tests.make_context(),

        alignment_policy=alignment_policy,

        feature_policy=feature_policy,
    )


def generate(
    histories: (
        dict[str, list[Any]] | None
    ) = None,
    *,
    decision: int = DECISION,
) -> Any:

    return make_engine().generate(
        make_histories()

        if histories is None

        else histories,

        decision_utc_msc=decision,
    )


@pytest.fixture(scope="module")
def complete_snapshot() -> Any:

    return generate()


def test_feature_count() -> None:

    assert (
        features.FEATURE_COUNT_PER_TIMEFRAME
        == 28
    )

    assert features.TOTAL_FEATURE_COUNT == 140

    assert len(
        set(
            features.ORDERED_FEATURE_NAMES
        )
    ) == 140


def test_complete_snapshot(
    complete_snapshot: Any,
) -> None:

    result = complete_snapshot

    assert result.all_timeframes_ready is True

    assert result.ready_timeframe_count == 5

    assert result.available_feature_count == 140

    assert result.missing_feature_count == 0

    assert result.unavailable_timeframes == ()

    assert result.live_authorized is False

    assert len(
        result.snapshot_sha256
    ) == 64

    assert (
        result.status
        == "COMPLETE_FEATURE_VECTOR"
    )


def test_ordered_feature_contract(
    complete_snapshot: Any,
) -> None:

    expected = tuple(
        f"{timeframe.lower()}_{name}"

        for timeframe in (
            "M1",
            "M5",
            "M15",
            "H1",
            "H4",
        )

        for name in features.FEATURE_NAMES
    )

    assert (
        complete_snapshot.feature_names

        == expected
    )

    assert (
        complete_snapshot.feature_names_sha256

        == protocol.ordered_feature_sha256(
            list(expected)
        )
    )


def test_all_features_finite(
    complete_snapshot: Any,
) -> None:

    vector = (
        complete_snapshot
        .require_complete_vector()
    )

    assert len(vector) == 140

    assert all(
        math.isfinite(value)

        for value in vector
    )


@pytest.mark.parametrize(
    "timeframe",
    ["M1", "M5", "M15", "H1", "H4"],
)
def test_individual_timeframe_vectors(
    complete_snapshot: Any,

    timeframe: str,
) -> None:

    vector = (
        complete_snapshot.timeframe(
            timeframe
        )
    )

    assert vector.ready is True

    assert len(vector.values) == 28

    assert (
        vector.feature_names
        == features.FEATURE_NAMES
    )

    assert vector.retained_bar_count == 150

    assert (
        vector.latest_bar_close_utc_msc
        == BASE
    )

    assert (
        vector.latest_input_available_utc_msc
        < DECISION
    )


def test_return_formula(
    complete_snapshot: Any,
) -> None:

    data = (
        complete_snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    close = 2600.0 + 149 + 0.5

    assert data["return_1"] == pytest.approx(
        1.0 / (close - 1.0)
    )

    assert data["return_5"] == pytest.approx(
        5.0 / (close - 5.0)
    )

    assert data["return_10"] == pytest.approx(
        10.0 / (close - 10.0)
    )

    assert data["return_20"] == pytest.approx(
        20.0 / (close - 20.0)
    )


def test_momentum_acceleration(
    complete_snapshot: Any,
) -> None:

    data = (
        complete_snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    close = 2749.5

    expected = (
        5.0 / (close - 5.0)

        - 5.0 / (close - 10.0)
    )

    assert data[
        "momentum_acceleration"
    ] == pytest.approx(expected)


def test_candle_geometry(
    complete_snapshot: Any,
) -> None:

    data = (
        complete_snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    assert data[
        "signed_body_ratio"
    ] == pytest.approx(0.5 / 3.0)

    assert data[
        "upper_wick_ratio"
    ] == pytest.approx(1.5 / 3.0)

    assert data[
        "lower_wick_ratio"
    ] == pytest.approx(1.0 / 3.0)

    assert data[
        "close_location"
    ] == pytest.approx(0.5)


def test_candle_parts_sum_to_one(
    complete_snapshot: Any,
) -> None:

    data = (
        complete_snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    total = (
        abs(
            data["signed_body_ratio"]
        )

        + data["upper_wick_ratio"]

        + data["lower_wick_ratio"]
    )

    assert total == pytest.approx(1.0)


def test_relative_atr(
    complete_snapshot: Any,
) -> None:

    data = (
        complete_snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    assert data[
        "atr_relative"
    ] == pytest.approx(
        3.0 / 2749.5
    )

    assert data[
        "range_atr"
    ] == pytest.approx(1.0)


def test_market_structure_features(
    complete_snapshot: Any,
) -> None:

    data = (
        complete_snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    assert (
        0.0
        <= data["range_position20"]
        <= 1.0
    )

    assert data[
        "distance_high20"
    ] >= 0.0

    assert data[
        "distance_low20"
    ] >= 0.0

    assert data[
        "range_width20"
    ] > 0.0


def test_bullish_trend_encoding(
    complete_snapshot: Any,
) -> None:

    data = (
        complete_snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    assert data[
        "regime_trend_direction"
    ] == 1.0

    assert data[
        "trend_efficiency"
    ] == pytest.approx(1.0)

    assert data[
        "directional_move_atr"
    ] > 0.0

    assert data[
        "regime_ready"
    ] == 1.0


def test_bearish_trend_encoding() -> None:

    snapshot = generate(
        make_histories(direction=-1)
    )

    data = (
        snapshot
        .timeframe("M1")
        .to_feature_dict()
    )

    assert data[
        "regime_trend_direction"
    ] == -1.0

    assert data[
        "return_20"
    ] < 0.0

    assert data[
        "directional_move_atr"
    ] < 0.0


def test_regime_feature_bounds(
    complete_snapshot: Any,
) -> None:

    for vector in (
        complete_snapshot.timeframe_vectors
    ):

        data = vector.to_feature_dict()

        assert (
            0.0
            <= data["atr_percentile"]
            <= 1.0
        )

        assert (
            0.0
            <= data["trend_efficiency"]
            <= 1.0
        )

        assert (
            0.0
            <= data["trend_strength"]
            <= 1.0
        )

        assert data[
            "regime_volatility_level"
        ] in (
            -1.0,

            0.0,

            1.0,
        )


def test_feature_scale_invariance() -> None:

    histories = make_histories()

    original = generate(
        histories
    )

    for timeframe, bars in (
        histories.items()
    ):

        histories[timeframe] = [
            replace(
                bar,

                open_price=(
                    bar.open_price * 2.0
                ),

                high_price=(
                    bar.high_price * 2.0
                ),

                low_price=(
                    bar.low_price * 2.0
                ),

                close_price=(
                    bar.close_price * 2.0
                ),
            )

            for bar in bars
        ]

    scaled = generate(
        histories
    )

    assert (
        scaled.require_complete_vector()

        == pytest.approx(
            original.require_complete_vector(),

            rel=1e-10,

            abs=1e-12,
        )
    )

    assert (
        scaled.snapshot_sha256
        != original.snapshot_sha256
    )


def test_future_bar_does_not_change_features() -> None:

    histories = make_histories()

    original = generate(
        histories
    )

    for timeframe, _ in (
        alignment.TIMEFRAMES
    ):

        histories[timeframe].append(
            alignment_tests.make_bar(
                alignment_tests.make_context(),

                timeframe,

                start=BASE,

                identifier=(
                    f"future_{timeframe}"
                ),

                price=9000.0,
            )
        )

    extended = generate(
        histories
    )

    assert extended == original


def test_exact_availability_boundary() -> None:

    histories = make_histories()

    latest = histories["M1"][-1]

    histories["M1"][-1] = replace(
        latest,

        available_utc_msc=DECISION,
    )

    result = generate(
        histories
    )

    vector = result.timeframe(
        "M1"
    )

    assert (
        vector.latest_bar_close_utc_msc
        == BASE - 60_000
    )


def test_delayed_bar_exclusion() -> None:

    histories = make_histories()

    bar = histories["M1"][-1]

    histories["M1"][-1] = replace(
        bar,

        available_utc_msc=(
            DECISION + 10_000
        ),
    )

    first = generate(
        histories
    )

    histories["M1"][-1] = replace(
        histories["M1"][-1],

        high_price=10_000.0,
    )

    second = generate(
        histories
    )

    assert first == second


def test_missing_timeframe_preserved() -> None:

    histories = make_histories()

    del histories["H4"]

    result = generate(
        histories
    )

    assert result.ready_timeframe_count == 4

    assert result.available_feature_count == 112

    assert result.missing_feature_count == 28

    assert result.unavailable_timeframes == (
        "H4",
    )

    assert result.timeframe(
        "H4"
    ).values == (None,) * 28

    assert (
        result.status
        == "INCOMPLETE_FEATURE_VECTOR"
    )


def test_incomplete_vector_cannot_be_used() -> None:

    histories = make_histories()

    del histories["H4"]

    result = generate(
        histories
    )

    with pytest.raises(
        features.FeatureUnavailableError,

        match="INCOMPLETE_TIMEFRAME_FEATURES",
    ):

        result.require_complete_vector()


def test_empty_histories() -> None:

    result = generate({})

    assert result.ready_timeframe_count == 0

    assert result.available_feature_count == 0

    assert result.missing_feature_count == 140

    assert result.values == (None,) * 140


def test_stale_timeframe_features_unavailable() -> None:

    histories = make_histories()

    histories["M5"] = (
        histories["M5"][:-2]
    )

    result = generate(
        histories
    )

    vector = result.timeframe(
        "M5"
    )

    assert vector.ready is False

    assert vector.status == "STALE_TIMEFRAME"

    assert vector.values == (None,) * 28


def test_feature_warmup_is_stricter_than_alignment() -> None:

    histories = make_histories()

    histories["H1"] = (
        histories["H1"][-80:]
    )

    result = generate(
        histories
    )

    vector = result.timeframe(
        "H1"
    )

    assert vector.ready is False

    assert vector.status == (
        "INSUFFICIENT_FEATURE_WARMUP"
    )


def test_exact_feature_warmup() -> None:

    histories = make_histories(
        count=100
    )

    result = generate(
        histories
    )

    assert result.all_timeframes_ready is True


def test_feature_warmup_one_bar_short() -> None:

    result = generate(
        make_histories(
            count=99
        )
    )

    assert result.ready_timeframe_count == 0

    assert result.missing_feature_count == 140

    assert all(
        vector.status
        == "INSUFFICIENT_FEATURE_WARMUP"

        for vector
        in result.timeframe_vectors
    )


def test_recent_gap_prevents_feature_generation() -> None:

    histories = make_histories()

    del histories["M1"][-81]

    result = generate(
        histories
    )

    vector = result.timeframe(
        "M1"
    )

    assert vector.retained_bar_count == 80

    assert vector.ready is False

    assert vector.status == (
        "INSUFFICIENT_FEATURE_WARMUP"
    )


def test_zero_range_candle_is_not_imputed() -> None:

    histories = make_histories()

    latest = histories["M1"][-1]

    price = latest.close_price

    histories["M1"][-1] = replace(
        latest,

        open_price=price,

        high_price=price,

        low_price=price,

        close_price=price,
    )

    result = generate(
        histories
    )

    vector = result.timeframe(
        "M1"
    )

    assert vector.ready is False

    assert vector.values == (None,) * 28

    assert (
        "ZERO_CANDLE_RANGE"
        in vector.status
    )


def test_completely_flat_market_unavailable() -> None:

    histories = make_histories()

    histories["H4"] = [
        replace(
            bar,

            open_price=2600.0,

            high_price=2600.0,

            low_price=2600.0,

            close_price=2600.0,
        )

        for bar in histories["H4"]
    ]

    result = generate(
        histories
    )

    vector = result.timeframe(
        "H4"
    )

    assert vector.ready is False

    assert vector.regime_state == "UNKNOWN"

    assert vector.values == (None,) * 28


def test_mixed_broker_rejected() -> None:

    histories = make_histories()

    first = histories["M1"][0]

    histories["M1"][0] = replace(
        first,

        context=replace(
            first.context,

            broker_id="another_broker",
        ),
    )

    with pytest.raises(
        alignment.MultiTimeframeContractError,

        match="BAR_CONTEXT_MISMATCH",
    ):

        generate(histories)


def test_deterministic_features() -> None:

    histories = make_histories()

    assert (
        generate(histories)

        == generate(histories)
    )


def test_input_order_does_not_change_features() -> None:

    histories = make_histories()

    first = generate(
        histories
    )

    for bars in histories.values():

        bars.reverse()

    second = generate(
        histories
    )

    assert first == second


def test_feature_dictionary_order(
    complete_snapshot: Any,
) -> None:

    dictionary = (
        complete_snapshot.to_feature_dict()
    )

    assert tuple(dictionary) == (
        features.ORDERED_FEATURE_NAMES
    )

    assert len(dictionary) == 140


def test_detached_feature_dictionary(
    complete_snapshot: Any,
) -> None:

    first = (
        complete_snapshot
        .to_feature_dict()
    )

    original = first["m1_return_1"]

    first["m1_return_1"] = 999.0

    second = (
        complete_snapshot
        .to_feature_dict()
    )

    assert second[
        "m1_return_1"
    ] == original


def test_feature_policy_identity() -> None:

    original = generate()

    changed = make_engine(
        feature_policy=(
            features.MultiTimeframeFeaturePolicy(
                minimum_feature_bars=110
            )
        )
    ).generate(
        make_histories(),

        decision_utc_msc=DECISION,
    )

    assert (
        original.feature_policy_sha256

        != changed.feature_policy_sha256
    )

    assert (
        original.snapshot_sha256

        != changed.snapshot_sha256
    )


def test_price_change_changes_feature_identity() -> None:

    histories = make_histories()

    original = generate(
        histories
    )

    latest = histories["M1"][-1]

    histories["M1"][-1] = replace(
        latest,

        close_price=(
            latest.close_price + 0.2
        ),
    )

    changed = generate(
        histories
    )

    assert (
        changed.snapshot_sha256

        != original.snapshot_sha256
    )

    assert (
        changed.timeframe("M1").values

        != original.timeframe("M1").values
    )

    assert (
        changed.timeframe("H4").values

        == original.timeframe("H4").values
    )


@pytest.mark.parametrize(
    "value",
    [0, -1, True, 99, 100.0],
)
def test_invalid_feature_warmup(
    value: Any,
) -> None:

    with pytest.raises(
        features.MultiTimeframeFeatureError
    ):

        features.MultiTimeframeFeaturePolicy(
            minimum_feature_bars=value
        )


def test_invalid_regime_percentile_policy() -> None:

    with pytest.raises(
        features.MultiTimeframeFeatureError,

        match="INVALID_VOLATILITY_PERCENTILES",
    ):

        features.MultiTimeframeFeaturePolicy(
            low_volatility_percentile=80.0,

            high_volatility_percentile=20.0,
        )


def test_invalid_volatility_lookback() -> None:

    with pytest.raises(
        features.MultiTimeframeFeatureError,

        match="INVALID_VOLATILITY_LOOKBACK",
    ):

        features.MultiTimeframeFeaturePolicy(
            volatility_lookback=20,

            volatility_min_periods=30,
        )


def test_nonfinite_policy_rejected() -> None:

    with pytest.raises(
        features.MultiTimeframeFeatureError,

        match="INVALID_POLICY_NUMBER",
    ):

        features.MultiTimeframeFeaturePolicy(
            min_trend_efficiency=float("nan")
        )


def test_alignment_history_limit_must_support_features() -> None:

    with pytest.raises(
        features.MultiTimeframeFeatureError,

        match="ALIGNMENT_HISTORY_LIMIT_TOO_SMALL",
    ):

        make_engine(
            alignment_policy=(
                alignment_tests.make_policy(
                    minimum=4,

                    maximum=80,
                )
            )
        )


def test_unknown_timeframe_rejected(
    complete_snapshot: Any,
) -> None:

    with pytest.raises(
        features.MultiTimeframeFeatureError,

        match="UNDECLARED_TIMEFRAME",
    ):

        complete_snapshot.timeframe(
            "D1"
        )
