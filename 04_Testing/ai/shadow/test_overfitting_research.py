
"""Synthetic offline CSCV, PBO and purged validation tests."""

from __future__ import annotations

import importlib
import math
import sys

from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(
        0,
        str(REPO_ROOT),
    )


research: Any = importlib.import_module(
    "02_AI.MarketIntelligence.overfitting_research"
)


BASE = 1_796_742_000_000

WIDTH = 60_000

COUNT = 32

AS_OF = BASE + COUNT * WIDTH + 100_000


def make_context() -> Any:

    return research.PBOResearchContext(
        experiment_id="synthetic_experiment",

        dataset_id="synthetic_dataset",

        broker_context_id="synthetic_broker",

        return_definition_id="fixed_period_excess_returns",

        cost_scenario_id="synthetic_cost_adjusted",

        sampling_period_seconds=60,
    )


def make_policy() -> Any:

    return research.CSCVPolicy(
        block_count=4,

        min_samples_per_block=4,

        max_combinations=100,

        performance_metric="MEAN_EXCESS_RETURN",
    )


def make_candidate(
    candidate_id: str,
    values: list[float],
    context: Any = None,
) -> Any:

    starts = tuple(
        BASE + i * WIDTH
        for i in range(len(values))
    )

    return research.CandidateReturnSeries(
        candidate_id=candidate_id,

        context=(
            make_context()
            if context is None
            else context
        ),

        period_starts_utc_msc=starts,

        excess_returns=tuple(values),

        available_utc_msc=tuple(
            start + WIDTH + 100
            for start in starts
        ),

        evidence_id=f"evidence_{candidate_id}",
    )


def make_universe(
    candidates: tuple[Any, ...] | None = None,
) -> Any:

    if candidates is None:

        candidates = (
            make_candidate(
                "strategy_a",
                [0.03] * COUNT,
            ),

            make_candidate(
                "strategy_b",
                [0.02] * COUNT,
            ),

            make_candidate(
                "strategy_c",
                [0.01] * COUNT,
            ),
        )

    return research.CandidateUniverse(
        universe_id="synthetic_universe",

        context=make_context(),

        expected_candidate_ids=tuple(
            candidate.candidate_id
            for candidate in candidates
        ),

        candidates=candidates,

        complete_search_declared=True,

        search_evidence_id="synthetic_search_evidence",
    )


def evaluate(
    universe: Any = None,
    policy: Any = None,
    as_of: int = AS_OF,
) -> Any:

    engine = research.CSCVOverfittingEngine(
        make_policy()
        if policy is None
        else policy
    )

    return engine.evaluate(
        make_universe()
        if universe is None
        else universe,

        as_of_utc_msc=as_of,
    )


# ========================================================
# CSCV / PBO mathematical verification
# ========================================================


def test_ascending_average_rank() -> None:

    values = [
        0.1,
        0.4,
        0.2,
    ]

    assert research.ascending_average_rank(
        values,
        0,
    ) == 1.0

    assert research.ascending_average_rank(
        values,
        1,
    ) == 3.0


def test_average_rank_ties() -> None:

    assert research.ascending_average_rank(
        [
            0.1,
            0.2,
            0.2,
            0.3,
        ],
        1,
    ) == 2.5


def test_best_rank_logit() -> None:

    assert research.rank_logit(
        5.0,
        5,
    ) == pytest.approx(
        math.log(5.0)
    )


def test_worst_rank_logit() -> None:

    assert research.rank_logit(
        1.0,
        5,
    ) == pytest.approx(
        -math.log(5.0)
    )


def test_median_rank_logit_zero() -> None:

    assert research.rank_logit(
        3.0,
        5,
    ) == 0.0


def test_invalid_rank_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="RANK_OUTSIDE_VALID_RANGE",
    ):
        research.rank_logit(
            6.0,
            5,
        )


def test_invalid_rank_index_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="SELECTED_INDEX_OUTSIDE_RANGE",
    ):
        research.ascending_average_rank(
            [1.0, 2.0],
            5,
        )


def test_permanent_winner_has_zero_pbo() -> None:

    result = evaluate()

    assert result.pbo == 0.0

    assert result.candidate_count == 3

    assert result.combination_count == 6

    assert result.live_authorized is False

    assert all(
        split.selected_candidate_id
        == "strategy_a"
        for split in result.splits
    )


def test_permanent_winner_oos_logit() -> None:

    result = evaluate()

    assert all(
        split.logit
        == pytest.approx(math.log(3.0))
        for split in result.splits
    )


def test_constructed_rank_reversal_has_full_pbo() -> None:

    # Exactly representable binary fractions.
    # The four block values sum to zero.
    # Every two-block combination has a nonzero sum.
    # Each complementary combination has the opposite sign.

    pattern = [
        4.0 / 1024.0,
        2.0 / 1024.0,
        1.0 / 1024.0,
        -7.0 / 1024.0,
    ]

    values_a = [
        value
        for value in pattern
        for _ in range(8)
    ]

    values_b = [
        -value
        for value in values_a
    ]

    universe = make_universe((
        make_candidate(
            "strategy_a",
            values_a,
        ),

        make_candidate(
            "strategy_b",
            values_b,
        ),
    ))

    result = evaluate(universe)

    assert result.combination_count == 6

    assert result.pbo == 1.0

    assert result.strictly_negative_logit_ratio == 1.0

    assert result.zero_logit_ratio == 0.0

    assert result.is_winner_tie_ratio == 0.0

    for split in result.splits:

        assert split.selected_is_performance > 0.0

        assert split.selected_oos_performance < 0.0

        assert split.selected_oos_rank == 1.0

        assert split.overfitting_event is True


def test_all_equal_oos_scores_use_average_rank() -> None:

    candidates = tuple(
        make_candidate(
            f"strategy_{name}",
            [0.01] * COUNT,
        )
        for name in ("a", "b", "c")
    )

    result = evaluate(
        make_universe(candidates)
    )

    assert result.zero_logit_ratio == 1.0

    assert result.pbo == 1.0

    assert result.strictly_negative_logit_ratio == 0.0


def test_is_tie_policy_is_deterministic() -> None:

    candidates = tuple(
        make_candidate(
            f"strategy_{name}",
            [0.01] * COUNT,
        )
        for name in ("c", "b", "a")
    )

    result = evaluate(
        make_universe(candidates)
    )

    assert result.is_winner_tie_ratio == 1.0

    assert all(
        split.selected_candidate_id
        == "strategy_a"
        for split in result.splits
    )


def test_exhaustive_symmetric_combinations() -> None:

    result = evaluate(
        policy=replace(
            make_policy(),
            block_count=8,
        )
    )

    assert result.combination_count == 70

    partitions = {
        split.in_sample_blocks
        for split in result.splits
    }

    assert len(partitions) == 70

    for split in result.splits:

        assert not (
            set(split.in_sample_blocks)
            & set(split.out_of_sample_blocks)
        )

        assert (
            set(split.in_sample_blocks)
            | set(split.out_of_sample_blocks)
        ) == set(range(8))

        assert (
            split.out_of_sample_blocks
            in partitions
        )


def test_pbo_logit_accounting() -> None:

    result = evaluate()

    assert result.pbo == pytest.approx(
        result.strictly_negative_logit_ratio
        + result.zero_logit_ratio
    )


def test_negative_oos_ratio() -> None:

    candidates = (
        make_candidate(
            "strategy_a",
            [-0.01] * COUNT,
        ),

        make_candidate(
            "strategy_b",
            [-0.02] * COUNT,
        ),
    )

    result = evaluate(
        make_universe(candidates)
    )

    assert result.pbo == 0.0

    assert (
        result.negative_oos_performance_ratio
        == 1.0
    )


def test_sharpe_reference_parity() -> None:

    values = [
        -0.01,
        0.02,
        0.03,
        0.01,
        -0.005,
    ]

    expected = (
        float(np.mean(values))
        / float(np.std(values, ddof=1))
    )

    actual = research.calculate_performance(
        values,
        "SHARPE",
    )

    assert actual == pytest.approx(
        expected,
        abs=1e-12,
    )


def test_sharpe_scoring_cscv() -> None:

    variation = [
        -0.001,
        0.002,
        -0.002,
        0.001,
    ] * 8

    candidates = (
        make_candidate(
            "strategy_a",
            [
                0.03 + value
                for value in variation
            ],
        ),

        make_candidate(
            "strategy_b",
            [
                0.01 + value
                for value in variation
            ],
        ),
    )

    result = evaluate(
        make_universe(candidates),

        policy=replace(
            make_policy(),

            performance_metric="SHARPE",
        ),
    )

    assert result.pbo == 0.0


def test_zero_variance_sharpe_rejected() -> None:

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="ZERO_RETURN_VARIANCE",
    ):
        evaluate(
            policy=replace(
                make_policy(),

                performance_metric="SHARPE",
            )
        )


def test_zero_mean_return_supported() -> None:

    assert research.calculate_performance(
        [0.0, 0.0, 0.0],
        "MEAN_EXCESS_RETURN",
    ) == 0.0


def test_incomplete_search_rejected() -> None:

    universe = replace(
        make_universe(),

        complete_search_declared=False,
    )

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="INCOMPLETE_SEARCH_DECLARATION",
    ):
        evaluate(universe)


def test_missing_candidate_rejected() -> None:

    universe = make_universe()

    incomplete = replace(
        universe,

        candidates=universe.candidates[:-1],
    )

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="INCOMPLETE_CANDIDATE_UNIVERSE",
    ):
        evaluate(incomplete)


def test_duplicate_candidate_rejected() -> None:

    universe = make_universe()

    with pytest.raises(
        research.OverfittingContractError,

        match="DUPLICATE_CANDIDATE_ID",
    ):
        replace(
            universe,

            candidates=(
                universe.candidates
                + (universe.candidates[0],)
            ),
        )


def test_duplicate_expected_candidate_rejected() -> None:

    universe = make_universe()

    with pytest.raises(
        research.OverfittingContractError,

        match="DUPLICATE_EXPECTED_CANDIDATE",
    ):
        replace(
            universe,

            expected_candidate_ids=(
                universe.expected_candidate_ids
                + (universe.expected_candidate_ids[0],)
            ),
        )


def test_undeclared_candidate_rejected() -> None:

    universe = make_universe()

    new_candidate = make_candidate(
        "undeclared",
        [0.01] * COUNT,
    )

    with pytest.raises(
        research.OverfittingContractError,

        match="UNDECLARED_CANDIDATE",
    ):
        replace(
            universe,

            candidates=(
                universe.candidates
                + (new_candidate,)
            ),
        )


def test_single_candidate_rejected() -> None:

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="INSUFFICIENT_CANDIDATES",
    ):
        make_universe((
            make_candidate(
                "strategy_a",

                [0.01] * COUNT,
            ),
        ))


@pytest.mark.parametrize(
    "field",
    [
        "experiment_id",
        "dataset_id",
        "broker_context_id",
        "return_definition_id",
        "cost_scenario_id",
    ],
)
def test_candidate_context_mismatch(
    field: str,
) -> None:

    universe = make_universe()

    candidate = replace(
        universe.candidates[0],

        context=replace(
            make_context(),

            **{field: "different"},
        ),
    )

    with pytest.raises(
        research.OverfittingContractError,

        match="CANDIDATE_CONTEXT_MISMATCH",
    ):
        replace(
            universe,

            candidates=(
                (candidate,)
                + universe.candidates[1:]
            ),
        )


def test_candidate_period_mismatch_rejected() -> None:

    universe = make_universe()

    original = universe.candidates[0]

    shifted = replace(
        original,

        period_starts_utc_msc=tuple(
            value + WIDTH
            for value
            in original.period_starts_utc_msc
        ),

        available_utc_msc=tuple(
            value + WIDTH
            for value
            in original.available_utc_msc
        ),
    )

    changed = replace(
        universe,

        candidates=(
            (shifted,)
            + universe.candidates[1:]
        ),
    )

    with pytest.raises(
        research.OverfittingContractError,

        match="CANDIDATE_PERIOD_BASIS_MISMATCH",
    ):
        evaluate(changed)


def test_future_returns_block_pbo() -> None:

    universe = make_universe()

    original = universe.candidates[0]

    unavailable = replace(
        original,

        available_utc_msc=(
            original.available_utc_msc[:-1]
            + (AS_OF + 1000,)
        ),
    )

    changed = replace(
        universe,

        candidates=(
            (unavailable,)
            + universe.candidates[1:]
        ),
    )

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="CANDIDATE_RETURN_NOT_YET_AVAILABLE",
    ):
        evaluate(changed)


def test_equal_cutoff_blocks_pbo() -> None:

    universe = make_universe()

    latest = max(
        value
        for candidate in universe.candidates
        for value in candidate.available_utc_msc
    )

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="CANDIDATE_RETURN_NOT_YET_AVAILABLE",
    ):
        evaluate(
            universe,

            as_of=latest,
        )


def test_noncausal_return_rejected() -> None:

    candidate = make_universe().candidates[0]

    with pytest.raises(
        research.OverfittingContractError,

        match="NON_CAUSAL_RETURN_AVAILABILITY",
    ):
        replace(
            candidate,

            available_utc_msc=(
                (BASE,)
                + candidate.available_utc_msc[1:]
            ),
        )


def test_missing_return_period_rejected() -> None:

    candidate = make_universe().candidates[0]

    with pytest.raises(
        research.OverfittingContractError,

        match="RETURN_GAP_OR_OVERLAP",
    ):
        replace(
            candidate,

            period_starts_utc_msc=(
                candidate.period_starts_utc_msc[:1]
                + candidate.period_starts_utc_msc[2:]
            ),

            available_utc_msc=(
                candidate.available_utc_msc[:1]
                + candidate.available_utc_msc[2:]
            ),

            excess_returns=(
                candidate.excess_returns[:1]
                + candidate.excess_returns[2:]
            ),
        )


@pytest.mark.parametrize(
    "invalid",
    [
        float("nan"),
        float("inf"),
        True,
    ],
)
def test_invalid_candidate_return(
    invalid: Any,
) -> None:

    candidate = make_universe().candidates[0]

    with pytest.raises(
        research.OverfittingContractError,
    ):
        replace(
            candidate,

            excess_returns=(
                (invalid,)
                + candidate.excess_returns[1:]
            ),
        )


def test_odd_block_count_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="BLOCK_COUNT_MUST_BE_EVEN",
    ):
        replace(
            make_policy(),

            block_count=5,
        )


def test_combination_budget_enforced() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="COMBINATION_BUDGET_EXCEEDED",
    ):
        replace(
            make_policy(),

            block_count=8,

            max_combinations=10,
        )


def test_non_divisible_period_count_rejected() -> None:

    universe = make_universe((
        make_candidate(
            "a",
            [0.02] * 31,
        ),

        make_candidate(
            "b",
            [0.01] * 31,
        ),
    ))

    with pytest.raises(
        research.OverfittingContractError,

        match="RETURN_PERIOD_COUNT_NOT_DIVISIBLE",
    ):
        evaluate(universe)


def test_insufficient_block_samples_rejected() -> None:

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="INSUFFICIENT_SAMPLES_PER_BLOCK",
    ):
        evaluate(
            policy=replace(
                make_policy(),

                min_samples_per_block=20,
            )
        )


def test_candidate_reordering_is_deterministic() -> None:

    universe = make_universe()

    changed = replace(
        universe,

        candidates=tuple(
            reversed(universe.candidates)
        ),

        expected_candidate_ids=tuple(
            reversed(
                universe.expected_candidate_ids
            )
        ),
    )

    assert evaluate(
        universe
    ) == evaluate(
        changed
    )


def test_invalid_metric_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="UNSUPPORTED_PERFORMANCE_METRIC",
    ):
        replace(
            make_policy(),

            performance_metric="INVALID",
        )


# ========================================================
# Purged validation verification
# ========================================================


SPLIT_BASE = BASE

SPLIT_START = SPLIT_BASE + 100_000

SPLIT_END = SPLIT_BASE + 150_000

SPLIT_AS_OF = SPLIT_BASE + 500_000


def sample(
    name: str,
    information_start: int,
    prediction: int,
    label_end: int,
    available: int,
) -> Any:

    return research.ValidationSample(
        sample_id=name,

        dataset_id="synthetic_dataset",

        information_start_utc_msc=(
            SPLIT_BASE
            + information_start * 1000
        ),

        prediction_available_utc_msc=(
            SPLIT_BASE
            + prediction * 1000
        ),

        label_end_utc_msc=(
            SPLIT_BASE
            + label_end * 1000
        ),

        outcome_available_utc_msc=(
            SPLIT_BASE
            + available * 1000
        ),
    )


def make_samples() -> list[Any]:

    return [
        sample(
            "train_old",
            10,
            20,
            30,
            31,
        ),

        sample(
            "train_safe",
            30,
            40,
            50,
            51,
        ),

        sample(
            "pre_gap",
            60,
            65,
            69,
            70,
        ),

        sample(
            "touch_left",
            70,
            75,
            79,
            80,
        ),

        sample(
            "overlap_left",
            75,
            85,
            105,
            106,
        ),

        sample(
            "test_a",
            80,
            100,
            130,
            131,
        ),

        sample(
            "test_b",
            110,
            140,
            170,
            171,
        ),

        sample(
            "overlap_right",
            160,
            180,
            190,
            191,
        ),

        sample(
            "touch_right",
            171,
            200,
            210,
            211,
        ),

        sample(
            "embargoed",
            175,
            220,
            230,
            231,
        ),

        sample(
            "future_safe",
            250,
            260,
            270,
            271,
        ),
    ]


def make_split_policy(
    mode: str = "FORWARD_ONLY",
) -> Any:

    return research.PurgedValidationPolicy(
        mode=mode,

        pre_test_gap_seconds=10,

        post_test_embargo_seconds=10,

        min_train_samples=2,

        min_test_samples=2,
    )


def plan(
    samples: list[Any] | None = None,
    policy: Any = None,
    as_of: int = SPLIT_AS_OF,
) -> Any:

    planner = research.PurgedValidationPlanner(
        "synthetic_dataset",

        make_split_policy()
        if policy is None
        else policy,
    )

    return planner.plan(
        make_samples()
        if samples is None
        else samples,

        test_start_utc_msc=SPLIT_START,

        test_end_utc_msc=SPLIT_END,

        as_of_utc_msc=as_of,
    )


def test_forward_only_split() -> None:

    result = plan()

    assert result.train_ids == (
        "train_old",
        "train_safe",
    )

    assert result.test_ids == (
        "test_a",
        "test_b",
    )

    assert result.live_authorized is False

    assert result.status == (
        "FORWARD_ONLY_SPLIT"
    )


def test_protected_information_envelope() -> None:

    result = plan()

    assert (
        result.protected_information_start_utc_msc
        == SPLIT_BASE + 80_000
    )

    assert (
        result.protected_information_end_utc_msc
        == SPLIT_BASE + 171_000
    )


def test_overlapping_information_removed() -> None:

    result = plan()

    assert "overlap_left" in (
        result.purged_overlap_ids
    )

    assert "overlap_right" in (
        result.purged_overlap_ids
    )


def test_touching_interval_boundaries_purged() -> None:

    result = plan()

    assert "touch_left" in (
        result.purged_overlap_ids
    )

    assert "touch_right" in (
        result.purged_overlap_ids
    )


def test_pre_test_gap_enforced() -> None:

    result = plan()

    assert result.pre_gap_ids == (
        "pre_gap",
    )


def test_post_test_embargo_enforced() -> None:

    result = plan()

    assert result.embargoed_ids == (
        "embargoed",
    )


def test_future_training_excluded_in_forward_mode() -> None:

    result = plan()

    assert result.future_train_excluded_ids == (
        "future_safe",
    )


def test_purged_block_mode_retains_safe_later_samples() -> None:

    result = plan(
        policy=make_split_policy(
            "PURGED_BLOCK"
        )
    )

    assert "future_safe" in result.train_ids

    assert result.future_train_excluded_ids == ()

    assert result.status == (
        "OFFLINE_PURGED_BLOCK_SPLIT"
    )


def test_no_train_test_overlap() -> None:

    result = plan()

    assert not (
        set(result.train_ids)
        & set(result.test_ids)
    )


def test_training_information_disjoint_from_test() -> None:

    result = plan()

    by_id = {
        item.sample_id: item
        for item in make_samples()
    }

    for sample_id in result.train_ids:

        item = by_id[sample_id]

        assert (
            item.outcome_available_utc_msc

            < result.protected_information_start_utc_msc
        )


def test_exclusion_accounting_is_disjoint() -> None:

    result = plan()

    groups = [
        result.train_ids,

        result.test_ids,

        result.purged_overlap_ids,

        result.pre_gap_ids,

        result.embargoed_ids,

        result.future_train_excluded_ids,

        result.unavailable_ids,
    ]

    flattened = [
        sample_id
        for group in groups
        for sample_id in group
    ]

    assert len(flattened) == len(
        set(flattened)
    )

    assert set(flattened) == {
        item.sample_id
        for item in make_samples()
    }


def test_missing_test_outcome_blocks_split() -> None:

    samples = make_samples()

    samples[5] = replace(
        samples[5],

        outcome_available_utc_msc=(
            SPLIT_AS_OF + 1000
        ),
    )

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="TEST_OUTCOME_NOT_YET_AVAILABLE",
    ):
        plan(samples)


def test_unavailable_training_outcome_excluded() -> None:

    samples = make_samples()

    samples.append(
        sample(
            "unavailable_train",
            5,
            6,
            7,
            600,
        )
    )

    result = plan(samples)

    assert "unavailable_train" in (
        result.unavailable_ids
    )


def test_future_prediction_excluded() -> None:

    samples = make_samples()

    future = sample(
        "future_prediction",
        500,
        510,
        520,
        521,
    )

    assert plan(
        samples
    ) == plan(
        samples + [future]
    )


def test_duplicate_validation_sample_rejected() -> None:

    samples = make_samples()

    with pytest.raises(
        research.OverfittingContractError,

        match="DUPLICATE_VALIDATION_SAMPLE",
    ):
        plan(
            samples + [samples[0]]
        )


def test_duplicate_validation_timestamp_rejected() -> None:

    samples = make_samples()

    duplicate = replace(
        samples[0],

        sample_id="different_id",
    )

    with pytest.raises(
        research.OverfittingContractError,

        match="DUPLICATE_VALIDATION_DECISION",
    ):
        plan(
            samples + [duplicate]
        )


def test_validation_dataset_mismatch_rejected() -> None:

    samples = make_samples()

    samples[0] = replace(
        samples[0],

        dataset_id="different_dataset",
    )

    with pytest.raises(
        research.OverfittingContractError,

        match="VALIDATION_DATASET_MISMATCH",
    ):
        plan(samples)


def test_noncausal_validation_sample_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="NON_CAUSAL_VALIDATION_INTERVAL",
    ):
        sample(
            "invalid",
            10,
            20,
            19,
            30,
        )


def test_insufficient_train_samples_rejected() -> None:

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="INSUFFICIENT_PURGED_TRAIN_SAMPLES",
    ):
        plan(
            policy=replace(
                make_split_policy(),

                min_train_samples=100,
            )
        )


def test_insufficient_test_samples_rejected() -> None:

    with pytest.raises(
        research.OverfittingInsufficientEvidenceError,

        match="INSUFFICIENT_TEST_SAMPLES",
    ):
        plan(
            policy=replace(
                make_split_policy(),

                min_test_samples=100,
            )
        )


def test_split_deterministic_under_reordering() -> None:

    samples = make_samples()

    assert plan(samples) == plan(
        list(reversed(samples))
    )


def test_invalid_validation_mode_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="UNSUPPORTED_VALIDATION_MODE",
    ):
        replace(
            make_split_policy(),

            mode="RANDOM_SHUFFLE",
        )


def test_negative_embargo_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="INVALID_INTEGER",
    ):
        replace(
            make_split_policy(),

            post_test_embargo_seconds=-1,
        )


def test_raw_price_return_unit_rejected() -> None:

    with pytest.raises(
        research.OverfittingContractError,

        match="UNSUPPORTED_RETURN_UNIT",
    ):
        replace(
            make_context(),

            return_unit="PRICE_MOVEMENT",
        )
