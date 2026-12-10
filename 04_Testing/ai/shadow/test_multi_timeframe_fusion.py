
"""Synthetic causal cross-timeframe fusion tests."""

from __future__ import annotations

import hashlib
import importlib
import math
import sys

from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[3]

if str(ROOT) not in sys.path:

    sys.path.insert(
        0,
        str(ROOT),
    )


fusion: Any = importlib.import_module(
    "02_AI.MarketIntelligence.multi_timeframe_fusion"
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

feature_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_multi_timeframe_features"
)

alignment_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_multi_timeframe_alignment"
)


BASE = feature_tests.BASE

DECISION = feature_tests.DECISION


def make_engine(
    *,
    alignment_policy: Any = None,
    feature_policy: Any = None,
) -> Any:

    return fusion.MultiTimeframeFusionEngine(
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
        feature_tests.make_histories()

        if histories is None

        else histories,

        decision_utc_msc=decision,
    )


def make_mixed_histories() -> dict[
    str,
    list[Any],
]:

    bullish = (
        feature_tests.make_histories(
            direction=1
        )
    )

    bearish = (
        feature_tests.make_histories(
            direction=-1
        )
    )

    # A non-flat oscillating path produces a
    # ranging regime without undefined efficiency.

    ranging = [
        replace(
            bar,

            open_price=(
                2600.0
                + index % 2
            ),

            high_price=(
                2602.0
                + index % 2
            ),

            low_price=(
                2599.0
                + index % 2
            ),

            close_price=(
                2600.5
                + index % 2
            ),
        )

        for index, bar in enumerate(
            bullish["M15"]
        )
    ]

    return {
        "M1": bearish["M1"],

        "M5": bearish["M5"],

        "M15": ranging,

        "H1": bullish["H1"],

        "H4": bullish["H4"],
    }


@pytest.fixture(scope="module")
def bullish_snapshot() -> Any:

    return generate()


@pytest.fixture(scope="module")
def bearish_snapshot() -> Any:

    return generate(
        feature_tests.make_histories(
            direction=-1
        )
    )


@pytest.fixture(scope="module")
def mixed_snapshot() -> Any:

    return generate(
        make_mixed_histories()
    )


def test_pair_count() -> None:

    assert len(
        fusion.TIMEFRAME_PAIRS
    ) == 10

    assert len(
        set(fusion.TIMEFRAME_PAIRS)
    ) == 10


def test_pair_feature_count() -> None:

    assert len(
        fusion.PAIR_FEATURE_NAMES
    ) == 6

    assert len(
        fusion.PAIRWISE_FEATURE_NAMES
    ) == 60


def test_global_feature_count() -> None:

    assert len(
        fusion.GLOBAL_FEATURE_NAMES
    ) == 12


def test_hierarchy_feature_count() -> None:

    assert len(
        fusion.HIERARCHY_FEATURE_NAMES
    ) == 8


def test_total_feature_contract() -> None:

    assert fusion.BASE_FEATURE_COUNT == 140

    assert fusion.FUSION_FEATURE_COUNT == 80

    assert fusion.TOTAL_FEATURE_COUNT == 220

    assert len(
        set(
            fusion.ORDERED_FEATURE_NAMES
        )
    ) == 220


def test_complete_snapshot(
    bullish_snapshot: Any,
) -> None:

    result = bullish_snapshot

    assert result.complete is True

    assert result.all_timeframes_ready is True

    assert result.ready_timeframe_count == 5

    assert result.available_base_feature_count == 140

    assert result.available_fusion_feature_count == 80

    assert result.available_feature_count == 220

    assert result.missing_feature_count == 0

    assert result.unavailable_timeframes == ()

    assert result.live_authorized is False

    assert result.status == (
        "COMPLETE_FUSED_FEATURE_VECTOR"
    )


def test_complete_vector_is_finite(
    bullish_snapshot: Any,
) -> None:

    values = (
        bullish_snapshot
        .require_complete_vector()
    )

    assert len(values) == 220

    assert all(
        math.isfinite(value)

        for value in values
    )


def test_ordered_feature_names(
    bullish_snapshot: Any,
) -> None:

    expected = (
        tuple(
            features.ORDERED_FEATURE_NAMES
        )

        + fusion.FUSION_FEATURE_NAMES
    )

    assert (
        bullish_snapshot.feature_names
        == expected
    )

    assert (
        bullish_snapshot.feature_names_sha256

        == protocol.ordered_feature_sha256(
            list(expected)
        )
    )


def test_base_feature_parity() -> None:

    histories = (
        feature_tests.make_histories()
    )

    base = feature_tests.generate(
        histories
    )

    result = generate(
        histories
    )

    assert (
        result.base_values
        == base.values
    )

    assert (
        result.base_feature_names
        == base.feature_names
    )

    assert (
        result.base_feature_snapshot_sha256
        == base.snapshot_sha256
    )

    assert (
        result.alignment_snapshot_sha256
        == base.alignment_snapshot_sha256
    )


def test_bullish_global_relationships(
    bullish_snapshot: Any,
) -> None:

    data = (
        bullish_snapshot.to_fusion_dict()
    )

    assert data[
        "global_direction_balance"
    ] == 1.0

    assert data[
        "global_bullish_fraction"
    ] == 1.0

    assert data[
        "global_bearish_fraction"
    ] == 0.0

    assert data[
        "global_range_fraction"
    ] == 0.0

    assert data[
        "global_directional_unanimity"
    ] == 1.0

    assert data[
        "global_directional_conflict"
    ] == 0.0

    assert data[
        "global_direction_agreement_fraction"
    ] == 1.0

    assert data[
        "global_direction_conflict_fraction"
    ] == 0.0


def test_bearish_global_relationships(
    bearish_snapshot: Any,
) -> None:

    data = (
        bearish_snapshot.to_fusion_dict()
    )

    assert data[
        "global_direction_balance"
    ] == -1.0

    assert data[
        "global_bullish_fraction"
    ] == 0.0

    assert data[
        "global_bearish_fraction"
    ] == 1.0

    assert data[
        "global_directional_unanimity"
    ] == 1.0

    assert data[
        "global_direction_agreement_fraction"
    ] == 1.0


def test_mixed_timeframe_directions(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_feature_dict()
    )

    assert data[
        "m1_regime_trend_direction"
    ] == -1.0

    assert data[
        "m5_regime_trend_direction"
    ] == -1.0

    assert data[
        "m15_regime_trend_direction"
    ] == 0.0

    assert data[
        "h1_regime_trend_direction"
    ] == 1.0

    assert data[
        "h4_regime_trend_direction"
    ] == 1.0


def test_mixed_global_relationships(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_fusion_dict()
    )

    assert data[
        "global_direction_balance"
    ] == 0.0

    assert data[
        "global_bullish_fraction"
    ] == pytest.approx(0.4)

    assert data[
        "global_bearish_fraction"
    ] == pytest.approx(0.4)

    assert data[
        "global_range_fraction"
    ] == pytest.approx(0.2)

    assert data[
        "global_directional_unanimity"
    ] == 0.0

    assert data[
        "global_directional_conflict"
    ] == 1.0

    assert data[
        "global_direction_agreement_fraction"
    ] == pytest.approx(0.2)

    assert data[
        "global_direction_conflict_fraction"
    ] == pytest.approx(0.4)


def test_direction_fractions_sum_to_one(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_fusion_dict()
    )

    total = (
        data["global_bullish_fraction"]

        + data["global_bearish_fraction"]

        + data["global_range_fraction"]
    )

    assert total == pytest.approx(1.0)


def test_pairwise_bearish_agreement(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_fusion_dict()
    )

    assert data[
        "pair_m1_m5_direction_agreement"
    ] == 1.0

    assert data[
        "pair_m1_m5_direction_conflict"
    ] == 0.0


def test_pairwise_opposite_directions(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_fusion_dict()
    )

    assert data[
        "pair_m1_h4_direction_agreement"
    ] == -1.0

    assert data[
        "pair_m1_h4_direction_conflict"
    ] == 1.0


def test_range_is_not_directional_agreement(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_fusion_dict()
    )

    assert data[
        "pair_m1_m15_direction_agreement"
    ] == 0.0

    assert data[
        "pair_m1_m15_direction_conflict"
    ] == 0.0


@pytest.mark.parametrize(
    "left,right",
    [
        ("M1", "M5"),
        ("M1", "M15"),
        ("M1", "H1"),
        ("M1", "H4"),
        ("M5", "M15"),
        ("M5", "H1"),
        ("M5", "H4"),
        ("M15", "H1"),
        ("M15", "H4"),
        ("H1", "H4"),
    ],
)
def test_pairwise_formula_parity(
    mixed_snapshot: Any,

    left: str,

    right: str,
) -> None:

    data = (
        mixed_snapshot.to_feature_dict()
    )

    a = left.lower()

    b = right.lower()

    prefix = f"pair_{a}_{b}_"

    definitions = {
        "ema_gap_difference": (
            "ema20_50_gap"
        ),

        "efficiency_difference": (
            "trend_efficiency"
        ),

        "atr_percentile_difference": (
            "atr_percentile"
        ),

        "range_position_difference": (
            "range_position20"
        ),
    }

    for output, source in (
        definitions.items()
    ):

        expected = (
            data[f"{a}_{source}"]

            - data[f"{b}_{source}"]
        )

        assert data[
            prefix + output
        ] == pytest.approx(expected)


def test_higher_lower_direction_conflict(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_fusion_dict()
    )

    assert data[
        "lower_direction_balance"
    ] == -1.0

    assert data[
        "higher_direction_balance"
    ] == 1.0

    assert data[
        "hierarchy_direction_balance_gap"
    ] == -2.0

    assert data[
        "hierarchy_direction_conflict"
    ] == 1.0


def test_higher_lower_direction_agreement(
    bullish_snapshot: Any,
) -> None:

    data = (
        bullish_snapshot.to_fusion_dict()
    )

    assert data[
        "lower_direction_balance"
    ] == 1.0

    assert data[
        "higher_direction_balance"
    ] == 1.0

    assert data[
        "hierarchy_direction_balance_gap"
    ] == 0.0

    assert data[
        "hierarchy_direction_conflict"
    ] == 0.0


@pytest.mark.parametrize(
    "output,source",
    [
        (
            "hierarchy_trend_strength_gap",
            "trend_strength",
        ),

        (
            "hierarchy_trend_efficiency_gap",
            "trend_efficiency",
        ),

        (
            "hierarchy_atr_percentile_gap",
            "atr_percentile",
        ),

        (
            "hierarchy_range_position_gap",
            "range_position20",
        ),
    ],
)
def test_hierarchy_numeric_formula(
    mixed_snapshot: Any,

    output: str,

    source: str,
) -> None:

    data = (
        mixed_snapshot.to_feature_dict()
    )

    lower = (
        data[f"m1_{source}"]

        + data[f"m5_{source}"]
    ) / 2.0

    higher = (
        data[f"h1_{source}"]

        + data[f"h4_{source}"]
    ) / 2.0

    assert data[output] == pytest.approx(
        lower - higher
    )


def test_global_mean_formula(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_feature_dict()
    )

    definitions = {
        "global_mean_trend_efficiency": (
            "trend_efficiency"
        ),

        "global_mean_trend_strength": (
            "trend_strength"
        ),

        "global_mean_atr_percentile": (
            "atr_percentile"
        ),
    }

    for output, source in (
        definitions.items()
    ):

        values = [
            data[
                f"{timeframe.lower()}_{source}"
            ]

            for timeframe in fusion.TIMEFRAMES
        ]

        assert data[
            output
        ] == pytest.approx(
            math.fsum(values) / 5.0
        )


def test_global_volatility_dispersion(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_feature_dict()
    )

    values = [
        data[
            f"{timeframe.lower()}_atr_percentile"
        ]

        for timeframe in fusion.TIMEFRAMES
    ]

    mean = (
        math.fsum(values) / 5.0
    )

    expected = math.sqrt(
        math.fsum(
            (value - mean) ** 2

            for value in values
        ) / 5.0
    )

    assert data[
        "global_atr_percentile_dispersion"
    ] == pytest.approx(expected)


def test_missing_h4_preserves_available_pairs() -> None:

    histories = (
        feature_tests.make_histories()
    )

    del histories["H4"]

    result = generate(
        histories
    )

    data = result.to_fusion_dict()

    assert result.complete is False

    assert result.available_base_feature_count == 112

    # Four available timeframes create six
    # pairs: 6 × 6 = 36 available pair features.
    #
    # Lower direction balance also remains
    # available, but global and hierarchy
    # comparisons are unavailable.

    assert (
        result.available_fusion_feature_count
        == 37
    )

    assert result.available_feature_count == 149

    assert result.missing_feature_count == 71

    assert result.unavailable_timeframes == (
        "H4",
    )

    assert data[
        "pair_m1_m5_direction_agreement"
    ] == 1.0

    assert data[
        "pair_m1_h4_direction_agreement"
    ] is None

    assert data[
        "lower_direction_balance"
    ] == 1.0

    assert data[
        "higher_direction_balance"
    ] is None

    assert data[
        "hierarchy_direction_conflict"
    ] is None


def test_missing_m15_preserves_hierarchy() -> None:

    histories = (
        feature_tests.make_histories()
    )

    del histories["M15"]

    result = generate(
        histories
    )

    data = result.to_fusion_dict()

    assert result.available_base_feature_count == 112

    assert result.available_fusion_feature_count == 44

    assert result.available_feature_count == 156

    assert result.missing_feature_count == 64

    assert data[
        "global_direction_balance"
    ] is None

    assert data[
        "lower_direction_balance"
    ] == 1.0

    assert data[
        "higher_direction_balance"
    ] == 1.0

    assert data[
        "hierarchy_direction_conflict"
    ] == 0.0


def test_missing_lower_context_preserves_higher() -> None:

    histories = (
        feature_tests.make_histories()
    )

    del histories["M1"]

    result = generate(
        histories
    )

    data = result.to_fusion_dict()

    assert data[
        "lower_direction_balance"
    ] is None

    assert data[
        "higher_direction_balance"
    ] == 1.0

    assert data[
        "hierarchy_direction_balance_gap"
    ] is None


def test_missing_timeframe_does_not_change_global_denominator() -> None:

    histories = (
        feature_tests.make_histories()
    )

    del histories["M5"]

    data = generate(
        histories
    ).to_fusion_dict()

    assert all(
        data[name] is None

        for name in fusion.GLOBAL_FEATURE_NAMES
    )


def test_empty_histories() -> None:

    result = generate({})

    assert result.complete is False

    assert result.ready_timeframe_count == 0

    assert result.available_feature_count == 0

    assert result.missing_feature_count == 220

    assert result.values == (
        (None,) * 220
    )


def test_incomplete_vector_rejected() -> None:

    histories = (
        feature_tests.make_histories()
    )

    del histories["H4"]

    result = generate(
        histories
    )

    with pytest.raises(
        fusion.FusionUnavailableError,

        match="INCOMPLETE_FUSED_FEATURE_VECTOR",
    ):

        result.require_complete_vector()


def test_stale_timeframe_preserves_missing_features() -> None:

    histories = (
        feature_tests.make_histories()
    )

    histories["M5"] = (
        histories["M5"][:-2]
    )

    result = generate(
        histories
    )

    assert result.complete is False

    assert result.unavailable_timeframes == (
        "M5",
    )

    assert result.to_fusion_dict()[
        "pair_m5_h4_direction_agreement"
    ] is None


def test_insufficient_warmup_preserved() -> None:

    histories = (
        feature_tests.make_histories()
    )

    histories["H4"] = (
        histories["H4"][-90:]
    )

    result = generate(
        histories
    )

    assert result.complete is False

    assert result.unavailable_timeframes == (
        "H4",
    )

    assert result.available_fusion_feature_count == 37


def test_future_bars_do_not_change_fusion() -> None:

    histories = (
        make_mixed_histories()
    )

    original = generate(
        histories
    )

    for timeframe in fusion.TIMEFRAMES:

        histories[timeframe].append(
            alignment_tests.make_bar(
                alignment_tests.make_context(),

                timeframe,

                start=BASE,

                identifier=(
                    f"future_{timeframe}"
                ),

                price=8000.0,
            )
        )

    assert generate(
        histories
    ) == original


def test_delayed_bar_payload_cannot_leak() -> None:

    histories = (
        feature_tests.make_histories()
    )

    latest = histories["M1"][-1]

    histories["M1"][-1] = replace(
        latest,

        available_utc_msc=(
            DECISION + 1000
        ),
    )

    original = generate(
        histories
    )

    histories["M1"][-1] = replace(
        histories["M1"][-1],

        high_price=10_000.0,
    )

    assert generate(
        histories
    ) == original


def test_exact_decision_boundary_excluded() -> None:

    histories = (
        feature_tests.make_histories()
    )

    latest = histories["M1"][-1]

    histories["M1"][-1] = replace(
        latest,

        available_utc_msc=DECISION,
    )

    before = generate(
        histories
    )

    histories["M1"].pop()

    without = generate(
        histories
    )

    assert before == without


def test_price_scale_invariance() -> None:

    histories = (
        make_mixed_histories()
    )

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


def test_timeframe_order_independence() -> None:

    histories = (
        make_mixed_histories()
    )

    original = generate(
        histories
    )

    reordered = dict(
        reversed(
            list(histories.items())
        )
    )

    for bars in reordered.values():

        bars.reverse()

    assert generate(
        reordered
    ) == original


def test_cross_broker_input_rejected() -> None:

    histories = (
        feature_tests.make_histories()
    )

    first = histories["M1"][0]

    histories["M1"][0] = replace(
        first,

        context=replace(
            first.context,

            broker_id="different_broker",
        ),
    )

    with pytest.raises(
        alignment.MultiTimeframeContractError,

        match="BAR_CONTEXT_MISMATCH",
    ):

        generate(histories)


def test_snapshot_fingerprint(
    mixed_snapshot: Any,
) -> None:

    identity = asdict(
        mixed_snapshot
    )

    del identity[
        "snapshot_sha256"
    ]

    expected = hashlib.sha256(
        protocol.canonical_json_bytes(
            identity
        )
    ).hexdigest()

    assert (
        mixed_snapshot.snapshot_sha256
        == expected
    )


def test_deterministic_snapshot() -> None:

    histories = (
        make_mixed_histories()
    )

    assert (
        generate(histories)

        == generate(histories)
    )


def test_input_change_updates_identity() -> None:

    histories = (
        make_mixed_histories()
    )

    original = generate(
        histories
    )

    latest = histories["M1"][-1]

    histories["M1"][-1] = replace(
        latest,

        close_price=(
            latest.close_price + 0.25
        ),
    )

    changed = generate(
        histories
    )

    assert (
        original.snapshot_sha256

        != changed.snapshot_sha256
    )

    assert (
        original.base_feature_snapshot_sha256

        != changed.base_feature_snapshot_sha256
    )

    assert (
        original.fusion_values

        != changed.fusion_values
    )


def test_unrelated_pair_features_remain_unchanged() -> None:

    histories = (
        make_mixed_histories()
    )

    original = generate(
        histories
    ).to_fusion_dict()

    latest = histories["M1"][-1]

    histories["M1"][-1] = replace(
        latest,

        close_price=(
            latest.close_price + 0.25
        ),
    )

    changed = generate(
        histories
    ).to_fusion_dict()

    for name in fusion.PAIR_FEATURE_NAMES:

        key = (
            f"pair_h1_h4_{name}"
        )

        assert changed[key] == original[key]


def test_feature_policy_changes_identity() -> None:

    histories = (
        feature_tests.make_histories()
    )

    original = generate(
        histories
    )

    changed = make_engine(
        feature_policy=(
            features.MultiTimeframeFeaturePolicy(
                minimum_feature_bars=110
            )
        )
    ).generate(
        histories,

        decision_utc_msc=DECISION,
    )

    assert (
        original.base_feature_policy_sha256

        != changed.base_feature_policy_sha256
    )

    assert (
        original.snapshot_sha256

        != changed.snapshot_sha256
    )


def test_detached_feature_dictionary(
    mixed_snapshot: Any,
) -> None:

    data = (
        mixed_snapshot.to_feature_dict()
    )

    data[
        "global_direction_balance"
    ] = 999.0

    assert (
        mixed_snapshot.to_feature_dict()[
            "global_direction_balance"
        ]
        == 0.0
    )


@pytest.mark.parametrize(
    "direction",
    [
        -2.0,
        2.0,
        True,
        float("nan"),
        float("inf"),
        None,
    ],
)
def test_invalid_direction_encoding(
    direction: Any,
) -> None:

    with pytest.raises(
        fusion.MultiTimeframeFusionError
    ):

        fusion._direction(
            direction
        )


@pytest.mark.parametrize(
    "value",
    [
        -0.1,
        1.1,
        True,
        float("nan"),
        float("inf"),
        None,
    ],
)
def test_invalid_bounded_input(
    value: Any,
) -> None:

    with pytest.raises(
        fusion.MultiTimeframeFusionError
    ):

        fusion._unit_interval(
            value,

            "synthetic_bound",
        )


def test_base_feature_order_tampering_rejected() -> None:

    base = feature_tests.generate()

    modified = replace(
        base,

        feature_names=tuple(
            reversed(
                base.feature_names
            )
        ),
    )

    with pytest.raises(
        fusion.MultiTimeframeFusionError,

        match="BASE_FEATURE_ORDER_MISMATCH",
    ):

        fusion._validate_base_snapshot(
            modified
        )


def test_base_readiness_tampering_rejected() -> None:

    base = feature_tests.generate()

    modified = replace(
        base,

        ready_timeframe_count=4,
    )

    with pytest.raises(
        fusion.MultiTimeframeFusionError,

        match="BASE_READINESS_ACCOUNTING_MISMATCH",
    ):

        fusion._validate_base_snapshot(
            modified
        )


def test_base_feature_hash_tampering_rejected() -> None:

    base = feature_tests.generate()

    modified = replace(
        base,

        feature_names_sha256="f" * 64,
    )

    with pytest.raises(
        fusion.MultiTimeframeFusionError,

        match="BASE_FEATURE_NAMES_HASH_MISMATCH",
    ):

        fusion._validate_base_snapshot(
            modified
        )


def test_future_base_availability_rejected() -> None:

    base = feature_tests.generate()

    vector = replace(
        base.timeframe_vectors[0],

        latest_input_available_utc_msc=(
            DECISION
        ),
    )

    modified = replace(
        base,

        timeframe_vectors=(
            (vector,)

            + base.timeframe_vectors[1:]
        ),
    )

    with pytest.raises(
        fusion.MultiTimeframeFusionError,

        match="FUTURE_FEATURE_INPUT",
    ):

        fusion._validate_base_snapshot(
            modified
        )


def test_live_authorization_is_disabled(
    mixed_snapshot: Any,
) -> None:

    assert mixed_snapshot.live_authorized is False

    assert (
        mixed_snapshot.latest_input_available_utc_msc

        < mixed_snapshot.decision_utc_msc
    )
