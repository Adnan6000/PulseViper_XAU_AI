
"""Synthetic offline tests for time-series IC research."""

from __future__ import annotations

import importlib
import sys

from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from scipy.stats import pearsonr, spearmanr


REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(
        0,
        str(REPO_ROOT),
    )


ic: Any = importlib.import_module(
    "02_AI.MarketIntelligence.information_coefficient"
)


BASE = 1_796_742_000_000

AS_OF = BASE + 2_000_000


def make_context() -> Any:

    return ic.ICResearchContext(
        experiment_id="synthetic_experiment",
        dataset_id="synthetic_dataset",
        model_id="synthetic_model",
        broker_context_id="synthetic_broker",

        score_definition_id="signed_directional_score",
        outcome_definition_id="synthetic_forward_return",

        horizon_seconds=60,
    )


def make_policy() -> Any:

    return ic.ICPolicy(
        min_samples=3,
        window_seconds=300,
        min_valid_windows=2,
        window_anchor_utc_msc=BASE,
    )


def make_observation(
    index: int,
    score: float,
    outcome: float,
    *,
    decision: int | None = None,
    context: Any = None,
) -> Any:

    if context is None:
        context = make_context()

    timestamp = (
        BASE + index * 1000
        if decision is None
        else decision
    )

    entry = timestamp + 2000

    label_end = (
        entry
        + context.horizon_seconds * 1000
    )

    return ic.ICObservation(
        observation_id=f"observation_{index}",

        context=context,

        feature_available_utc_msc=(
            timestamp - 100
        ),

        prediction_available_utc_msc=timestamp,

        score=score,

        entry_utc_msc=entry,

        label_end_utc_msc=label_end,

        outcome_available_utc_msc=(
            label_end + 100
        ),

        outcome=outcome,

        status="MATURED",
    )


def make_observations() -> list[Any]:

    return [
        make_observation(
            i,
            float(i),
            float(i),
            decision=BASE + i * 70000,
        )
        for i in range(1, 6)
    ]


def evaluate(
    observations: list[Any] | None = None,
    *,
    as_of: int = AS_OF,
    context: Any = None,
    policy: Any = None,
) -> Any:

    engine = ic.InformationCoefficientEngine(
        make_context()
        if context is None
        else context,

        make_policy()
        if policy is None
        else policy,
    )

    return engine.evaluate(
        make_observations()
        if observations is None
        else observations,

        as_of_utc_msc=as_of,
    )


def test_perfect_positive_pearson() -> None:

    assert ic.pearson_ic(
        [1, 2, 3, 4],
        [2, 4, 6, 8],
    ) == pytest.approx(1.0)


def test_perfect_negative_pearson() -> None:

    assert ic.pearson_ic(
        [1, 2, 3, 4],
        [8, 6, 4, 2],
    ) == pytest.approx(-1.0)


def test_zero_pearson_correlation() -> None:

    assert ic.pearson_ic(
        [-1, 0, 1],
        [1, 0, 1],
    ) == pytest.approx(
        0.0,
        abs=1e-12,
    )


def test_pearson_matches_scipy() -> None:

    x = [1.0, 3.0, -2.0, 8.0, 4.0]

    y = [2.0, -1.0, 0.5, 5.0, 7.0]

    statistic: object = pearsonr(x, y)[0]
    assert isinstance(statistic, (float, int, np.floating, np.integer))
    expected = float(statistic)

    assert ic.pearson_ic(
        x,
        y,
    ) == pytest.approx(
        expected,
        abs=1e-12,
    )


def test_rank_ic_matches_scipy_with_ties() -> None:

    x = [1.0, 1.0, 3.0, 5.0, 5.0]

    y = [4.0, 2.0, 2.0, 7.0, 8.0]

    statistic: object = spearmanr(x, y)[0]
    assert isinstance(statistic, (float, int, np.floating, np.integer))
    expected = float(statistic)

    assert ic.rank_ic(
        x,
        y,
    ) == pytest.approx(
        expected,
        abs=1e-12,
    )


def test_average_rank_ties() -> None:

    assert ic.average_ranks(
        [20, 10, 10, 30]
    ) == [
        3.0,
        1.5,
        1.5,
        4.0,
    ]


def test_monotonic_nonlinear_rank_ic() -> None:

    x = [1, 2, 3, 4, 5]

    y = [1, 4, 9, 16, 25]

    assert ic.rank_ic(
        x,
        y,
    ) == pytest.approx(1.0)

    assert ic.pearson_ic(
        x,
        y,
    ) < 1.0


def test_insufficient_samples_rejected() -> None:

    with pytest.raises(
        ic.ICInsufficientEvidenceError,
        match="INSUFFICIENT_IC_SAMPLES",
    ):
        ic.pearson_ic(
            [1, 2],
            [3, 4],
        )


@pytest.mark.parametrize(
    "x,y",
    [
        ([1, 1, 1], [1, 2, 3]),
        ([1, 2, 3], [1, 1, 1]),
        ([0, 0, 0], [1, 2, 3]),
    ],
)
def test_constant_input_rejected(
    x: list[float],
    y: list[float],
) -> None:

    with pytest.raises(
        ic.ICInsufficientEvidenceError,
        match="CONSTANT_IC_INPUT",
    ):
        ic.pearson_ic(x, y)


def test_unequal_input_lengths_rejected() -> None:

    with pytest.raises(
        ic.ICContractError,
        match="UNEQUAL_SAMPLE_LENGTHS",
    ):
        ic.pearson_ic(
            [1, 2, 3],
            [1, 2, 3, 4],
        )


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        True,
    ],
)
def test_invalid_numeric_input_rejected(
    value: Any,
) -> None:

    with pytest.raises(
        ic.ICContractError,
    ):
        ic.pearson_ic(
            [1, 2, value],
            [1, 2, 3],
        )


def test_large_values_remain_numerically_stable() -> None:

    assert ic.pearson_ic(
        [1e200, 2e200, 3e200],
        [1e200, 2e200, 3e200],
    ) == pytest.approx(1.0)


def test_complete_research_report() -> None:

    report = evaluate()

    assert report.total_observations == 5

    assert report.matured_observations == 5

    assert report.outcome_coverage == 1.0

    assert report.full_sample.pearson == pytest.approx(
        1.0
    )

    assert report.full_sample.spearman == pytest.approx(
        1.0
    )

    assert report.live_authorized is False


@pytest.mark.parametrize(
    "horizon",
    [60, 300, 900],
)
def test_supported_horizon_context(
    horizon: int,
) -> None:

    context = replace(
        make_context(),
        horizon_seconds=horizon,
    )

    observations = [
        make_observation(
            i,
            float(i),
            float(i),
            context=context,
        )
        for i in range(1, 4)
    ]

    report = evaluate(
        observations,
        context=context,
    )

    assert (
        report.context.horizon_seconds
        == horizon
    )

    assert report.full_sample.status == "OK"


def test_invalid_horizon_rejected() -> None:

    with pytest.raises(
        ic.ICContractError,
        match="UNSUPPORTED_HORIZON",
    ):
        replace(
            make_context(),
            horizon_seconds=120,
        )


def test_mixed_horizons_rejected() -> None:

    observations = make_observations()

    other = replace(
        make_context(),
        horizon_seconds=300,
    )

    observations.append(
        make_observation(
            20,
            1.0,
            1.0,
            context=other,
        )
    )

    with pytest.raises(
        ic.ICContractError,
        match="RESEARCH_CONTEXT_MISMATCH",
    ):
        evaluate(observations)


@pytest.mark.parametrize(
    "field",
    [
        "experiment_id",
        "dataset_id",
        "model_id",
        "broker_context_id",
        "score_definition_id",
        "outcome_definition_id",
    ],
)
def test_research_context_mismatch_rejected(
    field: str,
) -> None:

    observations = make_observations()

    other_context = replace(
        make_context(),
        **{field: "different_context"},
    )

    observations[0] = replace(
        observations[0],
        context=other_context,
    )

    with pytest.raises(
        ic.ICContractError,
        match="RESEARCH_CONTEXT_MISMATCH",
    ):
        evaluate(observations)


def test_duplicate_observation_rejected() -> None:

    observations = make_observations()

    with pytest.raises(
        ic.ICContractError,
        match="DUPLICATE_OBSERVATION_ID",
    ):
        evaluate(
            observations + [observations[0]]
        )


def test_duplicate_prediction_timestamp_rejected() -> None:

    observations = make_observations()

    duplicate = replace(
        observations[0],
        observation_id="different_id",
    )

    with pytest.raises(
        ic.ICContractError,
        match="DUPLICATE_PREDICTION_TIMESTAMP",
    ):
        evaluate(
            observations + [duplicate]
        )


def test_future_prediction_excluded() -> None:

    observations = make_observations()

    original = evaluate(observations)

    future = make_observation(
        100,
        999.0,
        -999.0,
        decision=AS_OF + 1000,
    )

    updated = evaluate(
        observations + [future]
    )

    assert original == updated


def test_future_outcome_remains_pending() -> None:

    observations = make_observations()

    observations[0] = replace(
        observations[0],
        outcome_available_utc_msc=AS_OF + 1,
    )

    report = evaluate(observations)

    assert report.pending_count == 1

    assert report.matured_observations == 4

    assert report.outcome_coverage == pytest.approx(
        0.8
    )


def test_future_outcome_value_cannot_change_report() -> None:

    observations = make_observations()

    observations[0] = replace(
        observations[0],
        outcome_available_utc_msc=AS_OF + 1,
    )

    original = evaluate(observations)

    modified = list(observations)

    modified[0] = replace(
        modified[0],
        outcome=1000000.0,
    )

    assert original == evaluate(modified)


def test_equal_cutoff_outcome_is_not_available() -> None:

    observations = make_observations()

    observations[0] = replace(
        observations[0],
        outcome_available_utc_msc=AS_OF,
    )

    report = evaluate(observations)

    assert report.pending_count == 1


def test_missing_outcome_preserved() -> None:

    observations = make_observations()

    observation = observations[0]

    observations[0] = replace(
        observation,
        status="MISSING_ENTRY",
        entry_utc_msc=None,
        label_end_utc_msc=None,
        outcome=None,
        outcome_available_utc_msc=(
            observation.prediction_available_utc_msc
            + 5000
        ),
    )

    report = evaluate(observations)

    assert report.missing_entry_count == 1

    assert report.matured_observations == 4

    assert report.outcome_coverage == pytest.approx(
        0.8
    )


def test_missing_outcome_cannot_have_numeric_value() -> None:

    observation = make_observations()[0]

    with pytest.raises(
        ic.ICContractError,
        match="NON_MATURED_OUTCOME_PRESENT",
    ):
        replace(
            observation,
            status="MISSING_EXIT",
        )


def test_noncausal_prediction_rejected() -> None:

    observation = make_observations()[0]

    with pytest.raises(
        ic.ICContractError,
        match="PREDICTION_PRECEDES_FEATURE",
    ):
        replace(
            observation,
            feature_available_utc_msc=(
                observation.prediction_available_utc_msc
                + 100
            ),
        )


def test_noncausal_entry_rejected() -> None:

    observation = make_observations()[0]

    with pytest.raises(
        ic.ICContractError,
        match="NON_CAUSAL_OUTCOME_INTERVAL",
    ):
        replace(
            observation,
            entry_utc_msc=(
                observation.prediction_available_utc_msc
                - 100
            ),
        )


def test_short_outcome_horizon_rejected() -> None:

    observation = make_observations()[0]

    with pytest.raises(
        ic.ICContractError,
        match="OUTCOME_HORIZON_TOO_SHORT",
    ):
        replace(
            observation,
            label_end_utc_msc=(
                observation.entry_utc_msc
                + 1000
            ),
        )


def test_noncausal_outcome_availability_rejected() -> None:

    observation = make_observations()[0]

    with pytest.raises(
        ic.ICContractError,
        match="NON_CAUSAL_OUTCOME_INTERVAL",
    ):
        replace(
            observation,
            outcome_available_utc_msc=(
                observation.label_end_utc_msc
                - 1
            ),
        )


def test_overlapping_observations_are_not_all_selected() -> None:

    observations = [
        make_observation(
            i,
            float(i),
            float(i),
            decision=BASE + i * 1000,
        )
        for i in range(10)
    ]

    report = evaluate(observations)

    assert report.full_sample.sample_count == 10

    assert (
        report.non_overlapping_sample.sample_count
        == 1
    )

    assert (
        report.non_overlapping_sample.status
        == "INSUFFICIENT_IC_SAMPLES"
    )


def test_non_overlapping_selection_ignores_score_values() -> None:

    observations = [
        make_observation(
            i,
            float(i),
            float(i),
            decision=BASE + i * 30000,
        )
        for i in range(10)
    ]

    original = ic.select_non_overlapping(
        observations
    )

    updated = ic.select_non_overlapping([
        replace(
            item,
            score=-item.score,
            outcome=-item.outcome,
        )
        for item in observations
    ])

    assert [
        item.observation_id
        for item in original
    ] == [
        item.observation_id
        for item in updated
    ]


def test_pending_selection_does_not_use_future_resolution() -> None:

    observations = make_observations()

    observations[0] = replace(
        observations[0],
        outcome_available_utc_msc=AS_OF + 1,
    )

    report = evaluate(observations)

    assert (
        report.non_overlapping_selected_count
        == 1
    )

    assert (
        report.non_overlapping_unresolved_count
        == 1
    )


def test_missing_observation_still_reserves_selection_slot() -> None:

    observations = [
        make_observation(
            i,
            float(i),
            float(i),
            decision=BASE + i * 1000,
        )
        for i in range(5)
    ]

    first = observations[0]

    observations[0] = replace(
        first,
        status="MISSING_ENTRY",
        outcome=None,
        entry_utc_msc=None,
        label_end_utc_msc=None,
        outcome_available_utc_msc=(
            first.prediction_available_utc_msc
            + 5000
        ),
    )

    report = evaluate(observations)

    assert (
        report.non_overlapping_selected_count
        == 1
    )

    assert (
        report.non_overlapping_sample.sample_count
        == 0
    )


def test_chronological_windows() -> None:

    observations = []

    for group in range(3):

        for i in range(3):

            index = group * 10 + i

            observations.append(
                make_observation(
                    index,
                    float(i),
                    float(i),
                    decision=(
                        BASE
                        + group * 300000
                        + i * 1000
                    ),
                )
            )

    report = evaluate(observations)

    assert len(report.windows) == 3

    assert (
        report.rank_stability.valid_window_count
        == 3
    )

    assert (
        report.rank_stability.mean_ic
        == pytest.approx(1.0)
    )


def test_open_window_excluded_from_stability() -> None:

    report = evaluate(
        make_observations(),
        as_of=BASE + 250000,
    )

    assert len(report.windows) == 1

    assert (
        report.windows[0].metrics.status
        == "WINDOW_NOT_CLOSED"
    )

    assert (
        report.rank_stability.valid_window_count
        == 0
    )


def test_pending_closed_window_excluded() -> None:

    observations = make_observations()[:3]

    observations[0] = replace(
        observations[0],
        outcome_available_utc_msc=AS_OF + 1,
    )

    report = evaluate(observations)

    assert (
        report.windows[0].metrics.status
        == "WINDOW_OUTCOMES_PENDING"
    )


def test_icir_calculation() -> None:

    values = [0.1, 0.2, 0.3]

    result = ic.summarize_ic_series(
        values,
        min_windows=2,
    )

    expected = (
        float(np.mean(values))
        / float(np.std(values, ddof=1))
    )

    assert result.mean_ic == pytest.approx(
        0.2
    )

    assert result.icir == pytest.approx(
        expected
    )

    assert result.positive_ic_ratio == 1.0


def test_zero_ic_variance_is_not_infinite_ir() -> None:

    result = ic.summarize_ic_series(
        [0.2, 0.2, 0.2],
        min_windows=2,
    )

    assert result.icir is None

    assert result.status == (
        "ZERO_IC_VARIANCE"
    )


def test_insufficient_windows_reported() -> None:

    result = ic.summarize_ic_series(
        [0.2],
        min_windows=2,
    )

    assert result.icir is None

    assert result.status == (
        "INSUFFICIENT_WINDOWS"
    )


def test_positive_ic_ratio() -> None:

    result = ic.summarize_ic_series(
        [-0.1, 0.0, 0.2, 0.3],
        min_windows=2,
    )

    assert result.positive_ic_ratio == pytest.approx(
        0.5
    )


def test_invalid_ic_series_rejected() -> None:

    with pytest.raises(
        ic.ICContractError,
        match="IC_OUTSIDE_VALID_RANGE",
    ):
        ic.summarize_ic_series(
            [0.2, 1.5],
            min_windows=2,
        )


def test_empty_research_report() -> None:

    report = evaluate([])

    assert report.total_observations == 0

    assert report.outcome_coverage == 0.0

    assert report.full_sample.status == (
        "INSUFFICIENT_IC_SAMPLES"
    )


def test_input_reordering_is_deterministic() -> None:

    observations = make_observations()

    assert evaluate(
        observations
    ) == evaluate(
        list(reversed(observations))
    )


def test_constant_score_reported_without_fake_ic() -> None:

    observations = [
        replace(
            item,
            score=1.0,
        )
        for item in make_observations()
    ]

    report = evaluate(observations)

    assert report.full_sample.pearson is None

    assert report.full_sample.spearman is None

    assert report.full_sample.status == (
        "CONSTANT_IC_INPUT"
    )


def test_invalid_policy_rejected() -> None:

    with pytest.raises(
        ic.ICContractError,
        match="INVALID_INTEGER",
    ):
        replace(
            make_policy(),
            min_samples=2,
        )
