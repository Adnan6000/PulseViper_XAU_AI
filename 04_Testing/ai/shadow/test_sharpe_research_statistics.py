
"""Synthetic offline Sharpe, PSR and DSR verification."""

from __future__ import annotations

import importlib
import math
import sys

from dataclasses import replace
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np
import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:

    sys.path.insert(
        0,
        str(REPO_ROOT),
    )


sr: Any = importlib.import_module(
    "02_AI.MarketIntelligence.sharpe_research_statistics"
)


NORMAL = NormalDist()

BASE = 1_796_742_000_000

PERIOD_SECONDS = 60

WIDTH = PERIOD_SECONDS * 1000

SAMPLE_COUNT = 128

END = BASE + SAMPLE_COUNT * WIDTH

AS_OF = END + 10000


def make_context() -> Any:

    return sr.SharpeResearchContext(
        experiment_id="synthetic_experiment",

        dataset_id="synthetic_dataset",

        broker_context_id="synthetic_broker",

        return_definition_id="fixed_period_excess_return",

        cost_scenario_id="synthetic_cost_adjusted",

        sampling_period_seconds=PERIOD_SECONDS,
    )


def make_policy() -> Any:

    return sr.SharpeResearchPolicy(
        min_samples=30,

        benchmark_sharpe_per_period=0.0,

        max_abs_lag1_autocorrelation=0.30,
    )


def make_assumptions() -> Any:

    return sr.InferenceAssumptions(
        returns_independence_justified=True,

        trial_normality_justified=True,

        review_evidence_id="synthetic_assumption_fixture",
    )


def make_returns() -> list[float]:

    rng = np.random.default_rng(
        42
    )

    return [
        float(value)
        for value in rng.normal(
            loc=0.001,
            scale=0.01,
            size=SAMPLE_COUNT,
        )
    ]


def make_observations(
    values: list[float] | None = None,
) -> list[Any]:

    returns = (
        make_returns()
        if values is None
        else values
    )

    context = make_context()

    observations = []

    for index, value in enumerate(
        returns
    ):

        start = (
            BASE + index * WIDTH
        )

        end = start + WIDTH

        observations.append(
            sr.ReturnObservation(
                observation_id=f"return_{index}",

                context=context,

                strategy_id="strategy_a",

                period_start_utc_msc=start,

                period_end_utc_msc=end,

                available_utc_msc=end + 100,

                excess_return=value,

                evidence_id=f"evidence_{index}",
            )
        )

    return observations


def make_ledger() -> Any:

    context = make_context()

    selected_sharpe = (
        sr.calculate_return_moments(
            make_returns()
        ).sharpe_per_period
    )

    values = [
        ("strategy_a", selected_sharpe),
        ("strategy_b", -0.12),
        ("strategy_c", 0.08),
        ("strategy_d", -0.03),
        ("strategy_e", 0.04),
    ]

    trials = tuple(
        sr.SharpeTrial(
            trial_id=trial_id,

            context=context,

            period_start_utc_msc=BASE,

            period_end_utc_msc=END,

            sample_count=SAMPLE_COUNT,

            sharpe_per_period=value,

            available_utc_msc=END + 500,

            evidence_id=f"evidence_{trial_id}",
        )
        for trial_id, value in values
    )

    return sr.TrialLedger(
        ledger_id="synthetic_complete_search",

        context=context,

        expected_trial_ids=tuple(
            trial_id
            for trial_id, _ in values
        ),

        trials=trials,

        effective_independent_trials=5,

        effective_trials_evidence_id=(
            "synthetic_effective_trials_fixture"
        ),

        complete_search_declared=True,
    )


def evaluate(
    observations: list[Any] | None = None,
    *,
    ledger: Any = None,
    assumptions: Any = None,
    policy: Any = None,
    **overrides: Any,
) -> Any:

    engine = sr.SharpeResearchEngine(
        make_context(),

        make_policy()
        if policy is None
        else policy,
    )

    options: dict[str, Any] = {
        "strategy_id": "strategy_a",

        "evaluation_start_utc_msc": BASE,

        "evaluation_end_utc_msc": END,

        "as_of_utc_msc": AS_OF,

        "assumptions": (
            make_assumptions()
            if assumptions is None
            else assumptions
        ),

        "ledger": ledger,
    }

    options.update(
        overrides
    )

    return engine.evaluate(
        make_observations()
        if observations is None
        else observations,

        **options,
    )


def test_sharpe_matches_numpy_reference() -> None:

    values = make_returns()

    expected = (
        float(np.mean(values))
        / float(np.std(values, ddof=1))
    )

    moments = sr.calculate_return_moments(
        values
    )

    assert moments.sharpe_per_period == pytest.approx(
        expected,
        abs=1e-12,
    )


def test_raw_kurtosis_not_excess_kurtosis() -> None:

    values = [
        -2.0,
        -1.0,
        1.0,
        2.0,
    ]

    moments = sr.calculate_return_moments(
        values,

        min_samples=4,
    )

    assert moments.skewness == pytest.approx(
        0.0
    )

    assert moments.raw_kurtosis == pytest.approx(
        1.36
    )


def test_moments_match_direct_reference() -> None:

    values = make_returns()

    mean = float(
        np.mean(values)
    )

    centered = [
        value - mean
        for value in values
    ]

    m2 = sum(
        value ** 2
        for value in centered
    ) / len(values)

    m3 = sum(
        value ** 3
        for value in centered
    ) / len(values)

    m4 = sum(
        value ** 4
        for value in centered
    ) / len(values)

    moments = sr.calculate_return_moments(
        values
    )

    assert moments.skewness == pytest.approx(
        m3 / m2 ** 1.5
    )

    assert moments.raw_kurtosis == pytest.approx(
        m4 / m2 ** 2
    )


def test_positive_scale_preserves_sharpe() -> None:

    values = make_returns()

    original = sr.calculate_return_moments(
        values
    )

    scaled = sr.calculate_return_moments([
        value * 100.0
        for value in values
    ])

    assert scaled.sharpe_per_period == pytest.approx(
        original.sharpe_per_period
    )


def test_large_values_are_numerically_stable() -> None:

    moments = sr.calculate_return_moments(
        [
            -1e200,
            1e200,
            2e200,
            3e200,
        ],

        min_samples=4,
    )

    assert math.isfinite(
        moments.sharpe_per_period
    )

    assert math.isfinite(
        moments.raw_kurtosis
    )


@pytest.mark.parametrize(
    "value",
    [0.0, 1.0, -1.0],
)
def test_zero_return_variance_rejected(
    value: float,
) -> None:

    with pytest.raises(
        sr.SharpeInsufficientEvidenceError,

        match="ZERO_RETURN_VARIANCE",
    ):
        sr.calculate_return_moments(
            [value] * 30
        )


def test_insufficient_return_samples() -> None:

    with pytest.raises(
        sr.SharpeInsufficientEvidenceError,

        match="INSUFFICIENT_RETURN_SAMPLES",
    ):
        sr.calculate_return_moments(
            [0.1, 0.2]
        )


@pytest.mark.parametrize(
    "invalid",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        True,
    ],
)
def test_invalid_return_values(
    invalid: Any,
) -> None:

    values = make_returns()

    values[0] = invalid

    with pytest.raises(
        sr.SharpeContractError
    ):
        sr.calculate_return_moments(
            values
        )


def test_psr_matches_reference_formula() -> None:

    observed = 0.2

    benchmark = 0.05

    count = 100

    skewness = -0.5

    kurtosis = 4.0

    denominator = math.sqrt(
        1.0
        - skewness * observed
        + (
            (kurtosis - 1.0) / 4.0
        ) * observed ** 2
    )

    z = (
        (observed - benchmark)
        * math.sqrt(count - 1)
        / denominator
    )

    expected = NORMAL.cdf(z)

    actual = sr.probabilistic_sharpe_ratio(
        observed_sharpe=observed,

        benchmark_sharpe=benchmark,

        sample_count=count,

        skewness=skewness,

        raw_kurtosis=kurtosis,
    )

    assert actual == pytest.approx(
        expected,
        abs=1e-12,
    )


def test_psr_equal_benchmark_is_half() -> None:

    result = sr.probabilistic_sharpe_ratio(
        observed_sharpe=0.2,

        benchmark_sharpe=0.2,

        sample_count=100,

        skewness=0.0,

        raw_kurtosis=3.0,
    )

    assert result == pytest.approx(
        0.5
    )


def test_psr_increases_with_sample_size_for_positive_edge() -> None:

    options = {
        "observed_sharpe": 0.1,

        "benchmark_sharpe": 0.0,

        "skewness": 0.0,

        "raw_kurtosis": 3.0,
    }

    smaller = sr.probabilistic_sharpe_ratio(
        sample_count=30,

        **options,
    )

    larger = sr.probabilistic_sharpe_ratio(
        sample_count=300,

        **options,
    )

    assert larger > smaller


def test_psr_decreases_with_higher_benchmark() -> None:

    options = {
        "observed_sharpe": 0.2,

        "sample_count": 100,

        "skewness": 0.0,

        "raw_kurtosis": 3.0,
    }

    low = sr.probabilistic_sharpe_ratio(
        benchmark_sharpe=0.0,

        **options,
    )

    high = sr.probabilistic_sharpe_ratio(
        benchmark_sharpe=0.15,

        **options,
    )

    assert high < low


def test_negative_skewness_penalizes_positive_edge() -> None:

    options = {
        "observed_sharpe": 0.2,

        "benchmark_sharpe": 0.0,

        "sample_count": 100,

        "raw_kurtosis": 4.0,
    }

    symmetric = sr.probabilistic_sharpe_ratio(
        skewness=0.0,

        **options,
    )

    negative = sr.probabilistic_sharpe_ratio(
        skewness=-1.0,

        **options,
    )

    assert negative < symmetric


def test_invalid_moment_combination_rejected() -> None:

    with pytest.raises(
        sr.SharpeContractError,

        match="INVALID_RETURN_MOMENTS",
    ):
        sr.probabilistic_sharpe_ratio(
            observed_sharpe=0.2,

            benchmark_sharpe=0.0,

            sample_count=100,

            skewness=3.0,

            raw_kurtosis=2.0,
        )


def test_single_trial_null_benchmark() -> None:

    assert sr.expected_maximum_null_sharpe(
        effective_trials=1,

        trial_sharpe_variance=0.0,
    ) == 0.0


def test_two_trial_exact_null_benchmark() -> None:

    expected = (
        math.sqrt(0.04)
        / math.sqrt(math.pi)
    )

    result = sr.expected_maximum_null_sharpe(
        effective_trials=2,

        trial_sharpe_variance=0.04,
    )

    assert result == pytest.approx(
        expected
    )


def test_dsr_benchmark_matches_reference() -> None:

    count = 100

    variance = 0.04

    gamma = 0.5772156649015329

    expected = math.sqrt(
        variance
    ) * (
        (1.0 - gamma)
        * NORMAL.inv_cdf(
            1.0 - 1.0 / count
        )

        + gamma
        * NORMAL.inv_cdf(
            1.0 - 1.0 / (count * math.e)
        )
    )

    actual = sr.expected_maximum_null_sharpe(
        effective_trials=count,

        trial_sharpe_variance=variance,
    )

    assert actual == pytest.approx(
        expected,
        abs=1e-12,
    )


def test_more_trials_increase_null_benchmark() -> None:

    smaller = sr.expected_maximum_null_sharpe(
        effective_trials=10,

        trial_sharpe_variance=0.01,
    )

    larger = sr.expected_maximum_null_sharpe(
        effective_trials=100,

        trial_sharpe_variance=0.01,
    )

    assert larger > smaller


def test_trial_variance_increases_null_benchmark() -> None:

    smaller = sr.expected_maximum_null_sharpe(
        effective_trials=100,

        trial_sharpe_variance=0.01,
    )

    larger = sr.expected_maximum_null_sharpe(
        effective_trials=100,

        trial_sharpe_variance=0.04,
    )

    assert larger == pytest.approx(
        smaller * 2.0
    )


def test_negative_trial_variance_rejected() -> None:

    with pytest.raises(
        sr.SharpeContractError,

        match="NEGATIVE_TRIAL_SHARPE_VARIANCE",
    ):
        sr.expected_maximum_null_sharpe(
            effective_trials=10,

            trial_sharpe_variance=-0.01,
        )


def test_zero_multi_trial_variance_rejected() -> None:

    with pytest.raises(
        sr.SharpeInsufficientEvidenceError,

        match="ZERO_TRIAL_SHARPE_VARIANCE",
    ):
        sr.expected_maximum_null_sharpe(
            effective_trials=10,

            trial_sharpe_variance=0.0,
        )


def test_dsr_equals_psr_at_deflated_benchmark() -> None:

    benchmark = sr.expected_maximum_null_sharpe(
        effective_trials=100,

        trial_sharpe_variance=0.01,
    )

    options = {
        "observed_sharpe": 0.25,

        "sample_count": 128,

        "skewness": -0.5,

        "raw_kurtosis": 4.0,
    }

    expected = sr.probabilistic_sharpe_ratio(
        benchmark_sharpe=benchmark,

        **options,
    )

    actual = sr.deflated_sharpe_ratio(
        effective_trials=100,

        trial_sharpe_variance=0.01,

        **options,
    )

    assert actual == pytest.approx(
        expected
    )


def test_dsr_penalizes_multiple_testing() -> None:

    options = {
        "observed_sharpe": 0.2,

        "sample_count": 128,

        "skewness": 0.0,

        "raw_kurtosis": 3.0,
    }

    single = sr.probabilistic_sharpe_ratio(
        benchmark_sharpe=0.0,

        **options,
    )

    deflated = sr.deflated_sharpe_ratio(
        effective_trials=100,

        trial_sharpe_variance=0.01,

        **options,
    )

    assert deflated < single


def test_complete_research_report() -> None:

    report = evaluate(
        ledger=make_ledger()
    )

    assert report.moments.sample_count == SAMPLE_COUNT

    assert report.psr is not None

    assert report.dsr is not None

    assert report.total_trials == 5

    assert report.effective_trials == 5

    assert report.psr_status == (
        "CONDITIONAL_ESTIMATE"
    )

    assert report.dsr_status == (
        "CONDITIONAL_ESTIMATE"
    )

    assert report.live_authorized is False


def test_trial_variance_matches_numpy() -> None:

    ledger = make_ledger()

    values = [
        trial.sharpe_per_period
        for trial in ledger.trials
    ]

    expected = float(
        np.var(values, ddof=1)
    )

    report = evaluate(
        ledger=ledger
    )

    assert report.trial_sharpe_variance == pytest.approx(
        expected
    )


def test_no_trial_ledger_blocks_dsr_only() -> None:

    report = evaluate()

    assert report.psr is not None

    assert report.dsr is None

    assert report.dsr_status == (
        "TRIAL_LEDGER_UNAVAILABLE"
    )


def test_unjustified_independence_blocks_inference() -> None:

    assumptions = replace(
        make_assumptions(),

        returns_independence_justified=False,
    )

    report = evaluate(
        assumptions=assumptions,

        ledger=make_ledger(),
    )

    assert report.psr is None

    assert report.dsr is None

    assert report.psr_status == (
        "RETURN_INDEPENDENCE_UNJUSTIFIED"
    )

    assert math.isfinite(
        report.moments.sharpe_per_period
    )


def test_unjustified_trial_distribution_blocks_dsr() -> None:

    assumptions = replace(
        make_assumptions(),

        trial_normality_justified=False,
    )

    report = evaluate(
        assumptions=assumptions,

        ledger=make_ledger(),
    )

    assert report.psr is not None

    assert report.dsr is None

    assert report.dsr_status == (
        "TRIAL_DISTRIBUTION_UNJUSTIFIED"
    )


def test_serial_dependence_blocks_inference() -> None:

    values = [
        index * 0.001
        for index in range(SAMPLE_COUNT)
    ]

    report = evaluate(
        make_observations(values)
    )

    assert abs(
        report.lag1_autocorrelation
    ) > 0.30

    assert report.psr is None

    assert report.psr_status == (
        "SERIAL_DEPENDENCE_DIAGNOSTIC_FAILED"
    )


def test_lag1_autocorrelation_reference() -> None:

    values = make_returns()

    mean = sum(values) / len(values)

    centered = [
        value - mean
        for value in values
    ]

    numerator = sum(
        centered[i] * centered[i - 1]
        for i in range(1, len(centered))
    )

    denominator = sum(
        value ** 2
        for value in centered
    )

    result = sr.lag1_autocorrelation(
        values
    )

    assert result == pytest.approx(
        numerator / denominator
    )


def test_missing_return_period_rejected() -> None:

    observations = make_observations()

    del observations[20]

    with pytest.raises(
        sr.SharpeInsufficientEvidenceError,

        match="INCOMPLETE_FIXED_PERIOD_RETURN_SERIES",
    ):
        evaluate(
            observations
        )


def test_unavailable_return_not_used() -> None:

    observations = make_observations()

    observations[-1] = replace(
        observations[-1],

        available_utc_msc=AS_OF + 1000,
    )

    with pytest.raises(
        sr.SharpeInsufficientEvidenceError,

        match="INCOMPLETE_FIXED_PERIOD_RETURN_SERIES",
    ):
        evaluate(
            observations
        )


def test_equal_cutoff_return_not_used() -> None:

    observations = make_observations()

    observations[-1] = replace(
        observations[-1],

        available_utc_msc=AS_OF,
    )

    with pytest.raises(
        sr.SharpeInsufficientEvidenceError,

        match="INCOMPLETE_FIXED_PERIOD_RETURN_SERIES",
    ):
        evaluate(
            observations
        )


def test_duplicate_return_id_rejected() -> None:

    observations = make_observations()

    with pytest.raises(
        sr.SharpeContractError,

        match="DUPLICATE_RETURN_OBSERVATION",
    ):
        evaluate(
            observations + [observations[0]]
        )


def test_duplicate_return_period_rejected() -> None:

    observations = make_observations()

    duplicate = replace(
        observations[0],

        observation_id="different_observation",
    )

    with pytest.raises(
        sr.SharpeContractError,

        match="DUPLICATE_RETURN_PERIOD",
    ):
        evaluate(
            observations + [duplicate]
        )


def test_overlapping_unaligned_return_rejected() -> None:

    observations = make_observations()

    item = observations[10]

    observations[10] = replace(
        item,

        period_start_utc_msc=(
            item.period_start_utc_msc + 1000
        ),

        period_end_utc_msc=(
            item.period_end_utc_msc + 1000
        ),

        available_utc_msc=(
            item.available_utc_msc + 1000
        ),
    )

    with pytest.raises(
        sr.SharpeContractError,

        match="RETURN_PERIOD_NOT_ALIGNED",
    ):
        evaluate(
            observations
        )


def test_return_context_mismatch_rejected() -> None:

    observations = make_observations()

    context = replace(
        make_context(),

        broker_context_id="different_broker",
    )

    observations[0] = replace(
        observations[0],

        context=context,
    )

    with pytest.raises(
        sr.SharpeContractError,

        match="RETURN_CONTEXT_MISMATCH",
    ):
        evaluate(
            observations
        )


def test_mixed_strategy_returns_rejected() -> None:

    observations = make_observations()

    observations[0] = replace(
        observations[0],

        strategy_id="strategy_b",
    )

    with pytest.raises(
        sr.SharpeContractError,

        match="RETURN_STRATEGY_MISMATCH",
    ):
        evaluate(
            observations
        )


def test_noncausal_return_rejected() -> None:

    observation = make_observations()[0]

    with pytest.raises(
        sr.SharpeContractError,

        match="RETURN_AVAILABLE_BEFORE_PERIOD_END",
    ):
        replace(
            observation,

            available_utc_msc=(
                observation.period_end_utc_msc - 1
            ),
        )


def test_raw_price_units_rejected() -> None:

    with pytest.raises(
        sr.SharpeContractError,

        match="UNSUPPORTED_RETURN_UNIT",
    ):
        replace(
            make_context(),

            return_unit="PRICE_MOVEMENT",
        )


def test_incomplete_search_blocks_dsr() -> None:

    ledger = replace(
        make_ledger(),

        complete_search_declared=False,
    )

    report = evaluate(
        ledger=ledger
    )

    assert report.dsr is None

    assert report.dsr_status == (
        "INCOMPLETE_SEARCH_DECLARATION"
    )


def test_missing_trial_blocks_dsr() -> None:

    original = make_ledger()

    ledger = replace(
        original,

        trials=original.trials[:-1],
    )

    report = evaluate(
        ledger=ledger
    )

    assert report.dsr is None

    assert report.dsr_status == (
        "INCOMPLETE_AVAILABLE_TRIAL_LEDGER"
    )


def test_future_trial_does_not_influence_dsr() -> None:

    original = make_ledger()

    future = replace(
        original.trials[-1],

        available_utc_msc=AS_OF + 1000,
    )

    ledger = replace(
        original,

        trials=original.trials[:-1] + (future,),
    )

    first = evaluate(
        ledger=ledger
    )

    changed = replace(
        future,

        sharpe_per_period=100000.0,
    )

    second = evaluate(
        ledger=replace(
            ledger,

            trials=(
                original.trials[:-1]
                + (changed,)
            ),
        )
    )

    assert first == second

    assert first.dsr is None


def test_duplicate_trial_rejected() -> None:

    original = make_ledger()

    with pytest.raises(
        sr.SharpeContractError,

        match="DUPLICATE_TRIAL_ID",
    ):
        replace(
            original,

            trials=(
                original.trials
                + (original.trials[0],)
            ),
        )


def test_effective_trials_cannot_exceed_total() -> None:

    with pytest.raises(
        sr.SharpeContractError,

        match="EFFECTIVE_TRIALS_EXCEED_TOTAL",
    ):
        replace(
            make_ledger(),

            effective_independent_trials=100,
        )


def test_selected_trial_sharpe_tampering_rejected() -> None:

    original = make_ledger()

    changed = replace(
        original.trials[0],

        sharpe_per_period=1000.0,
    )

    ledger = replace(
        original,

        trials=(
            (changed,)
            + original.trials[1:]
        ),
    )

    with pytest.raises(
        sr.SharpeContractError,

        match="SELECTED_TRIAL_SHARPE_MISMATCH",
    ):
        evaluate(
            ledger=ledger
        )


def test_trial_basis_mismatch_rejected() -> None:

    original = make_ledger()

    changed = replace(
        original.trials[1],

        period_start_utc_msc=BASE + WIDTH,

        sample_count=SAMPLE_COUNT - 1,
    )

    ledger = replace(
        original,

        trials=(
            original.trials[:1]
            + (changed,)
            + original.trials[2:]
        ),
    )

    with pytest.raises(
        sr.SharpeContractError,

        match="TRIAL_EVALUATION_BASIS_MISMATCH",
    ):
        evaluate(
            ledger=ledger
        )


def test_deterministic_under_input_reordering() -> None:

    observations = make_observations()

    ledger = make_ledger()

    original = evaluate(
        observations,

        ledger=ledger,
    )

    changed = evaluate(
        list(reversed(observations)),

        ledger=replace(
            ledger,

            trials=tuple(
                reversed(ledger.trials)
            ),

            expected_trial_ids=tuple(
                reversed(
                    ledger.expected_trial_ids
                )
            ),
        ),
    )

    assert original == changed


def test_future_return_outside_interval_excluded() -> None:

    observations = make_observations()

    future = replace(
        observations[-1],

        observation_id="future_return",

        period_start_utc_msc=END,

        period_end_utc_msc=END + WIDTH,

        available_utc_msc=END + WIDTH + 100,

        excess_return=99999.0,
    )

    assert evaluate(
        observations
    ) == evaluate(
        observations + [future]
    )


def test_invalid_policy_rejected() -> None:

    with pytest.raises(
        sr.SharpeContractError,

        match="INVALID_AUTOCORRELATION_THRESHOLD",
    ):
        replace(
            make_policy(),

            max_abs_lag1_autocorrelation=1.5,
        )


def test_invalid_effective_trial_count() -> None:

    with pytest.raises(
        sr.SharpeContractError,

        match="INVALID_INTEGER",
    ):
        sr.expected_maximum_null_sharpe(
            effective_trials=0,

            trial_sharpe_variance=0.01,
        )
