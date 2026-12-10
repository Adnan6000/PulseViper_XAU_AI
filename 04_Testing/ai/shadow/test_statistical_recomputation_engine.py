
"""Synthetic ledger-bound statistical recomputation tests."""

from __future__ import annotations

import hashlib
import importlib
import math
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


recompute: Any = importlib.import_module(
    "02_AI.MarketIntelligence.statistical_recomputation_engine"
)

evidence_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.statistical_evidence_contract"
)

protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

binding_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.research_policy_binding"
)

ledger_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.persistent_research_trial_ledger"
)

sharpe_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.sharpe_research_statistics"
)

binding_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_research_policy_binding"
)

ledger_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_persistent_research_trial_ledger"
)


BASE = 1_796_742_000_000

PERIOD_SECONDS = 60

WIDTH = PERIOD_SECONDS * 1000

PERIODS = 320

START = BASE - PERIODS * WIDTH

END = BASE

AS_OF = BASE + 1000


def make_setup(
    tmp_path: Path,
) -> tuple[Any, Any, Any, dict[str, Any]]:

    specification = binding_tests.make_document()

    specification["dataset"][
        "evaluation_start_utc_msc"
    ] = START

    specification["dataset"][
        "evaluation_end_utc_msc"
    ] = END

    frozen = (
        protocol_module.freeze_research_protocol(
            specification
        )
    )

    configuration = (
        binding_module.bind_research_configuration(
            frozen.canonical_bytes,

            expected_protocol_sha256=(
                frozen.fingerprint_sha256
            ),
        )
    )

    approval = ledger_module.build_approval_bytes(
        protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        authority_id="synthetic_reviewer",

        approved_utc_msc=BASE + 1000,

        approval_evidence_sha256="a" * 64,
    )

    ledger = ledger_module.PersistentResearchTrialLedger(
        tmp_path / "recomputation.sqlite",

        protocol_payload=frozen.canonical_bytes,

        expected_protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        approval_payload=approval,

        expected_approval_sha256=(
            hashlib.sha256(approval).hexdigest()
        ),

        registry=ledger_tests.make_registry(
            specification,

            tmp_path,
        ),

        clock_utc_msc=ledger_tests.FakeClock(),
    )

    return (
        frozen,

        configuration,

        ledger,

        specification,
    )


def make_document(
    setup: tuple[Any, Any, Any, dict[str, Any]],

    scope: Any,
) -> dict[str, Any]:

    frozen, configuration, _, specification = (
        setup
    )

    dataset = specification["dataset"]

    broker = specification["broker"]

    candidate = next(
        item

        for item in specification["candidates"]

        if item["candidate_id"] == (
            scope.candidate_id
        )
    )

    scenario = next(
        item

        for item in broker["cost_scenarios"]

        if item["scenario_id"] == (
            scope.cost_scenario_id
        )
    )

    predictions: list[
        dict[str, Any]
    ] = []

    for index in range(120):

        decision = (
            START + index * WIDTH + 1000
        )

        entry = decision + 2000

        label_end = (
            entry
            + scope.horizon_seconds * 1000
        )

        score = index / 120.0

        if scope.candidate_id == "candidate_b":

            score = -score

        predictions.append({
            "observation_id": (
                f"prediction_{index}"
            ),

            "feature_available_utc_msc": (
                decision - 100
            ),

            "prediction_available_utc_msc": (
                decision
            ),

            "score": score,

            "status": "MATURED",

            "entry_utc_msc": entry,

            "label_end_utc_msc": label_end,

            "outcome_available_utc_msc": (
                label_end + 100
            ),

            "outcome": index / 100_000.0,

            "regime_state": (
                "BULLISH_NORMAL_VOL"

                if index < 60

                else "RANGE_LOW_VOL"
            ),

            "regime_available_utc_msc": (
                decision - 100
            ),
        })

    rng = random.Random(
        100

        if scope.candidate_id == "candidate_a"

        else 200
    )

    mean = (
        0.0003

        if scope.candidate_id == "candidate_a"

        else 0.0001
    )

    returns: list[
        dict[str, Any]
    ] = []

    for index in range(PERIODS):

        period_start = (
            START + index * WIDTH
        )

        period_end = (
            period_start + WIDTH
        )

        returns.append({
            "observation_id": (
                f"return_{index}"
            ),

            "period_start_utc_msc": (
                period_start
            ),

            "period_end_utc_msc": (
                period_end
            ),

            "available_utc_msc": (
                period_end + 100
            ),

            "excess_return": (
                rng.gauss(mean, 0.001)
            ),

            "evidence_id": (
                f"synthetic_return_{index}"
            ),
        })

    return {
        "schema": evidence_module.SCHEMA,

        "experiment_id": frozen.experiment_id,

        "protocol_sha256": (
            frozen.fingerprint_sha256
        ),

        "binding_sha256": (
            configuration.binding_sha256
        ),

        "dataset_id": dataset[
            "dataset_id"
        ],

        "dataset_sha256": dataset[
            "snapshot_sha256"
        ],

        "broker_context_id": broker[
            "broker_context_id"
        ],

        "broker_specification_sha256": broker[
            "specification_sha256"
        ],

        "candidate_id": scope.candidate_id,

        "candidate_configuration_sha256": candidate[
            "configuration_sha256"
        ],

        "horizon_seconds": (
            scope.horizon_seconds
        ),

        "cost_scenario_id": (
            scope.cost_scenario_id
        ),

        "cost_definition_sha256": scenario[
            "definition_sha256"
        ],

        "evaluation_start_utc_msc": START,

        "evaluation_end_utc_msc": END,

        "as_of_utc_msc": AS_OF,

        "sampling_period_seconds": (
            PERIOD_SECONDS
        ),

        "return_unit": (
            "EXCESS_RETURN_DECIMAL"
        ),

        "return_definition_id": (
            "synthetic_return_definition"
        ),

        "score_definition_id": (
            "synthetic_score_definition"
        ),

        "outcome_definition_id": (
            "synthetic_outcome_definition"
        ),

        "predictions": predictions,

        "returns": returns,

        "live_authorized": False,
    }


def selected_group() -> Any:

    return recompute.StatisticalGroup(
        horizon_seconds=60,

        cost_scenario_id="BASELINE",
    )


def is_selected(
    scope: Any,
) -> bool:

    return (
        scope.horizon_seconds == 60

        and scope.cost_scenario_id == "BASELINE"
    )


def fill_ledger(
    setup: tuple[Any, Any, Any, dict[str, Any]],

    *,
    mutate: Any = None,

    fail_candidate: str | None = None,

    incomplete: bool = False,
) -> Any:

    _, _, ledger, _ = setup

    checkpoint = ledger.create()

    for index, scope in enumerate(
        ledger.declared_scopes
    ):

        if incomplete and index == 0:

            continue

        checkpoint = ledger.start_trial(
            scope,

            expected=checkpoint,
        )

        if (
            is_selected(scope)

            and scope.candidate_id == fail_candidate
        ):

            checkpoint = ledger.finish_trial(
                scope,

                expected=checkpoint,

                status="FAILED",

                evidence=b"synthetic_failure",

                reason_code="SYNTHETIC_FAILURE",
            )

            continue

        # Evidence for other groups is stored as
        # structural fixtures only. This test engine
        # evaluates the selected group.

        if is_selected(scope):

            document = make_document(
                setup,

                scope,
            )

            if mutate is not None:

                mutate(
                    document,

                    scope,
                )

            payload = (
                evidence_module.encode_statistical_evidence(
                    document
                )
            )

        else:

            payload = b"other_group_fixture"

        checkpoint = ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="COMPLETED",

            evidence=payload,
        )

    return checkpoint


def engine(
    setup: tuple[Any, Any, Any, dict[str, Any]],
) -> Any:

    frozen, configuration, ledger, _ = setup

    return (
        recompute.StatisticalRecomputationEngine(
            protocol_payload=frozen.canonical_bytes,

            expected_protocol_sha256=(
                frozen.fingerprint_sha256
            ),

            configuration=configuration,

            ledger=ledger,
        )
    )


@pytest.fixture
def completed(
    tmp_path: Path,
) -> tuple[Any, Any, Any]:

    setup = make_setup(
        tmp_path
    )

    checkpoint = fill_ledger(
        setup
    )

    return (
        setup,

        checkpoint,

        engine(setup),
    )


def test_recomputed_report(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    assert report.candidate_count == 2

    assert report.return_period_count == PERIODS

    assert len(report.candidates) == 2

    assert len(report.report_sha256) == 64

    assert report.live_authorized is False

    assert report.checkpoint_event_count == 37


def test_positive_and_negative_rank_ic(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    first, second = report.candidates

    assert first.candidate_id == "candidate_a"

    assert second.candidate_id == "candidate_b"

    assert first.rank_ic == pytest.approx(1.0)

    assert second.rank_ic == pytest.approx(-1.0)


def test_pearson_ic_recomputed(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    first, second = report.candidates

    assert first.pearson_ic == pytest.approx(1.0)

    assert second.pearson_ic == pytest.approx(-1.0)


def test_observation_counts_preserved(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    for item in report.candidates:

        assert item.prediction_count == 120

        assert item.matured_count == 120

        assert item.missing_entry_count == 0

        assert item.missing_exit_count == 0

        assert item.outcome_coverage == 1.0


def test_mean_return_matches_reference(
    completed: tuple[Any, Any, Any],
) -> None:

    setup, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    for item in report.candidates:

        scope = ledger_module.TrialScope(
            candidate_id=item.candidate_id,

            horizon_seconds=60,

            cost_scenario_id="BASELINE",
        )

        document = make_document(
            setup,

            scope,
        )

        expected = math.fsum(
            row["excess_return"]

            for row in document["returns"]
        ) / PERIODS

        assert item.mean_excess_return == (
            pytest.approx(expected)
        )


def test_sharpe_matches_existing_engine(
    completed: tuple[Any, Any, Any],
) -> None:

    setup, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    for item in report.candidates:

        document = make_document(
            setup,

            ledger_module.TrialScope(
                candidate_id=item.candidate_id,

                horizon_seconds=60,

                cost_scenario_id="BASELINE",
            ),
        )

        expected = (
            sharpe_module.calculate_return_moments(
                [
                    row["excess_return"]

                    for row in document["returns"]
                ]
            )
        )

        assert item.sharpe_per_period == (
            pytest.approx(
                expected.sharpe_per_period
            )
        )


def test_default_inference_not_approved(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    assert report.reviewed_assumptions_sha256 is None

    for item in report.candidates:

        assert item.psr is None

        assert item.dsr is None


def test_pbo_computed_for_complete_universe(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    assert report.pbo is not None

    assert 0.0 <= report.pbo <= 1.0

    assert report.pbo_combination_count == 70

    assert report.pbo_report_id is not None


def test_regime_statistics_accounting(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    first = report.candidates[0]

    regimes = {
        item.regime_state: item

        for item in first.regime_statistics
    }

    assert regimes[
        "BULLISH_NORMAL_VOL"
    ].prediction_count == 60

    assert regimes[
        "RANGE_LOW_VOL"
    ].prediction_count == 60

    assert regimes[
        "BULLISH_NORMAL_VOL"
    ].rank_ic == pytest.approx(1.0)

    assert sum(
        item.prediction_count

        for item in regimes.values()
    ) == 120


def test_empty_regimes_explicitly_preserved(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    first = report.candidates[0]

    regimes = {
        item.regime_state: item

        for item in first.regime_statistics
    }

    empty = regimes[
        "BEARISH_HIGH_VOL"
    ]

    assert empty.prediction_count == 0

    assert empty.outcome_coverage is None

    assert empty.rank_ic is None

    assert empty.status == "NO_REGIME_OBSERVATIONS"


def test_deterministic_report(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    first = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    second = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    assert first == second


@pytest.mark.parametrize(
    "horizon",
    [0, 120, 1800, True],
)
def test_invalid_horizon(
    horizon: Any,
) -> None:

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="INVALID_GROUP_HORIZON",
    ):

        recompute.StatisticalGroup(
            horizon_seconds=horizon,

            cost_scenario_id="BASELINE",
        )


def test_invalid_cost_scenario() -> None:

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="INVALID_GROUP_COST_SCENARIO",
    ):

        recompute.StatisticalGroup(
            horizon_seconds=60,

            cost_scenario_id="UNKNOWN",
        )


def test_incomplete_search_rejected(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    checkpoint = fill_ledger(
        setup,

        incomplete=True,
    )

    with pytest.raises(
        recompute.IncompleteResearchUniverseError,

        match="INCOMPLETE_GLOBAL_TRIAL_ACCOUNTING",
    ):

        engine(setup).evaluate_group(
            selected_group(),

            checkpoint=checkpoint,
        )


def test_failed_candidate_not_silently_removed(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    checkpoint = fill_ledger(
        setup,

        fail_candidate="candidate_b",
    )

    with pytest.raises(
        recompute.IncompleteResearchUniverseError,

        match="CANDIDATE_NOT_COMPLETED:candidate_b",
    ):

        engine(setup).evaluate_group(
            selected_group(),

            checkpoint=checkpoint,
        )


@pytest.mark.parametrize(
    "field",
    [
        "score_definition_id",

        "outcome_definition_id",

        "return_definition_id",
    ],
)
def test_mixed_semantic_definitions_rejected(
    tmp_path: Path,

    field: str,
) -> None:

    setup = make_setup(
        tmp_path
    )

    def mutate(
        document: dict[str, Any],

        scope: Any,
    ) -> None:

        if scope.candidate_id == "candidate_b":

            document[field] = "different_definition"

    checkpoint = fill_ledger(
        setup,

        mutate=mutate,
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match=f"COMMON_BASIS_MISMATCH:{field}",
    ):

        engine(setup).evaluate_group(
            selected_group(),

            checkpoint=checkpoint,
        )


def test_missing_candidate_prediction_rejected(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    def mutate(
        document: dict[str, Any],

        scope: Any,
    ) -> None:

        if scope.candidate_id == "candidate_b":

            document["predictions"].pop()

    checkpoint = fill_ledger(
        setup,

        mutate=mutate,
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="CANDIDATE_PREDICTION_BASIS_MISMATCH",
    ):

        engine(setup).evaluate_group(
            selected_group(),

            checkpoint=checkpoint,
        )


def test_inconsistent_regime_basis_rejected(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    def mutate(
        document: dict[str, Any],

        scope: Any,
    ) -> None:

        if scope.candidate_id == "candidate_b":

            document["predictions"][0][
                "regime_state"
            ] = "BEARISH_HIGH_VOL"

    checkpoint = fill_ledger(
        setup,

        mutate=mutate,
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="CANDIDATE_PREDICTION_BASIS_MISMATCH",
    ):

        engine(setup).evaluate_group(
            selected_group(),

            checkpoint=checkpoint,
        )


def test_missing_outcomes_preserved(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    def mutate(
        document: dict[str, Any],

        scope: Any,
    ) -> None:

        row = document["predictions"][0]

        row["status"] = "MISSING_ENTRY"

        row["entry_utc_msc"] = None

        row["label_end_utc_msc"] = None

        row["outcome"] = None

    checkpoint = fill_ledger(
        setup,

        mutate=mutate,
    )

    report = engine(setup).evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    for item in report.candidates:

        assert item.matured_count == 119

        assert item.missing_entry_count == 1

        assert item.outcome_coverage == (
            pytest.approx(119 / 120)
        )


def test_zero_variance_not_given_fake_sharpe(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    def mutate(
        document: dict[str, Any],

        scope: Any,
    ) -> None:

        if scope.candidate_id == "candidate_a":

            for row in document["returns"]:

                row["excess_return"] = 0.0

    checkpoint = fill_ledger(
        setup,

        mutate=mutate,
    )

    report = engine(setup).evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    first = report.candidates[0]

    assert first.mean_excess_return == 0.0

    assert first.sharpe_per_period is None

    assert first.psr is None

    assert first.dsr is None

    assert report.pbo is None


def make_review(
    completed: tuple[Any, Any, Any],
) -> Any:

    setup, checkpoint, instance = completed

    frozen, _, _, _ = setup

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,
    )

    return recompute.ReviewedInferenceAssumptions(
        protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        group=selected_group(),

        evidence_sha256s=tuple(
            sorted(
                (
                    item.candidate_id,

                    item.evidence_sha256,
                )

                for item in report.candidates
            )
        ),

        returns_independence_justified=True,

        trial_normality_justified=True,

        effective_independent_trials=2,

        review_evidence_id=(
            "synthetic_assumption_review"
        ),

        dependence_evidence_id=(
            "synthetic_dependence_review"
        ),
    )


def test_unpinned_review_rejected(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    review = make_review(
        completed
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="MISSING_TRUSTED_REVIEW_FINGERPRINT",
    ):

        instance.evaluate_group(
            selected_group(),

            checkpoint=checkpoint,

            inference_review=review,
        )


def test_wrong_review_fingerprint_rejected(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    review = make_review(
        completed
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="INFERENCE_REVIEW_FINGERPRINT_MISMATCH",
    ):

        instance.evaluate_group(
            selected_group(),

            checkpoint=checkpoint,

            inference_review=review,

            expected_review_sha256="f" * 64,
        )


def test_review_bound_to_exact_evidence(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    review = replace(
        make_review(completed),

        evidence_sha256s=(
            ("candidate_a", "f" * 64),

            ("candidate_b", "e" * 64),
        ),
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="INFERENCE_REVIEW_EVIDENCE_MISMATCH",
    ):

        instance.evaluate_group(
            selected_group(),

            checkpoint=checkpoint,

            inference_review=review,

            expected_review_sha256=(
                review.fingerprint_sha256
            ),
        )


def test_review_bound_to_group(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    review = replace(
        make_review(completed),

        group=recompute.StatisticalGroup(
            horizon_seconds=300,

            cost_scenario_id="BASELINE",
        ),
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="INFERENCE_REVIEW_GROUP_MISMATCH",
    ):

        instance.evaluate_group(
            selected_group(),

            checkpoint=checkpoint,

            inference_review=review,

            expected_review_sha256=(
                review.fingerprint_sha256
            ),
        )


def test_effective_trial_count_cannot_exceed_universe(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    review = replace(
        make_review(completed),

        effective_independent_trials=3,
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="EFFECTIVE_TRIAL_COUNT_EXCEEDS_UNIVERSE",
    ):

        instance.evaluate_group(
            selected_group(),

            checkpoint=checkpoint,

            inference_review=review,

            expected_review_sha256=(
                review.fingerprint_sha256
            ),
        )


def test_reviewed_inference_recomputed(
    completed: tuple[Any, Any, Any],
) -> None:

    _, checkpoint, instance = completed

    review = make_review(
        completed
    )

    report = instance.evaluate_group(
        selected_group(),

        checkpoint=checkpoint,

        inference_review=review,

        expected_review_sha256=(
            review.fingerprint_sha256
        ),
    )

    assert report.reviewed_assumptions_sha256 == (
        review.fingerprint_sha256
    )

    for item in report.candidates:

        assert item.psr is not None

        assert 0.0 <= item.psr <= 1.0

        assert item.dsr is not None

        assert 0.0 <= item.dsr <= 1.0

    assert report.live_authorized is False


def test_modified_bound_configuration_rejected(
    tmp_path: Path,
) -> None:

    frozen, configuration, ledger, _ = (
        make_setup(tmp_path)
    )

    modified = replace(
        configuration,

        binding_sha256="f" * 64,
    )

    with pytest.raises(
        recompute.StatisticalRecomputationError,

        match="BOUND_CONFIGURATION_MISMATCH",
    ):

        recompute.StatisticalRecomputationEngine(
            protocol_payload=frozen.canonical_bytes,

            expected_protocol_sha256=(
                frozen.fingerprint_sha256
            ),

            configuration=modified,

            ledger=ledger,
        )
