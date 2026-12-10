
"""Synthetic final research acceptance tests."""

from __future__ import annotations

import hashlib
import importlib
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


acceptance: Any = importlib.import_module(
    "02_AI.MarketIntelligence.research_acceptance_engine"
)

binding: Any = importlib.import_module(
    "02_AI.MarketIntelligence.research_policy_binding"
)

protocol: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

recompute: Any = importlib.import_module(
    "02_AI.MarketIntelligence.statistical_recomputation_engine"
)

evidence_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.statistical_evidence_contract"
)

ledger_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.persistent_research_trial_ledger"
)

recompute_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_statistical_recomputation_engine"
)

ledger_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_persistent_research_trial_ledger"
)


def make_gate(
    *,
    metric: str = "rank_ic",
    operator: str = "GE",
    threshold: float = 0.10,
    minimum: int = 100,
) -> Any:

    return binding.GateDefinition(
        gate_id=f"gate_{metric}",

        metric=metric,

        operator=operator,

        threshold=threshold,

        horizon_seconds=60,

        cost_scenario_id="BASELINE",

        min_observations=minimum,
    )


def evaluate(
    *,
    gate: Any = None,
    value: float | None = 0.20,
    count: int = 200,
) -> Any:

    return acceptance.evaluate_gate(
        make_gate()
        if gate is None
        else gate,

        candidate_id="candidate_a",

        value=value,

        observation_count=count,
    )


@pytest.mark.parametrize(
    "value,expected",
    [
        (0.20, "PASS"),

        (0.10, "PASS"),

        (0.05, "REJECT"),

        (-0.20, "REJECT"),
    ],
)
def test_lower_bound_gate(
    value: float,
    expected: str,
) -> None:

    assert evaluate(
        value=value
    ).decision == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (0.20, "PASS"),

        (0.40, "PASS"),

        (0.41, "REJECT"),

        (0.90, "REJECT"),
    ],
)
def test_upper_bound_pbo_gate(
    value: float,
    expected: str,
) -> None:

    gate = make_gate(
        metric="pbo",

        operator="LE",

        threshold=0.40,
    )

    assert evaluate(
        gate=gate,

        value=value,
    ).decision == expected


def test_missing_metric_is_insufficient() -> None:

    result = evaluate(
        value=None
    )

    assert result.decision == "INSUFFICIENT"

    assert result.reason == "METRIC_UNAVAILABLE"


def test_low_sample_count_is_insufficient() -> None:

    result = evaluate(
        value=0.90,

        count=99,
    )

    assert result.decision == "INSUFFICIENT"

    assert result.reason == (
        "INSUFFICIENT_OBSERVATIONS"
    )


def test_insufficient_sample_is_not_false_rejection() -> None:

    result = evaluate(
        value=-0.90,

        count=99,
    )

    assert result.decision == "INSUFFICIENT"


def test_exact_minimum_sample_count() -> None:

    assert evaluate(
        count=100
    ).decision == "PASS"


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),

        float("inf"),

        float("-inf"),

        True,

        "0.50",
    ],
)
def test_invalid_metric_value(
    value: Any,
) -> None:

    with pytest.raises(
        acceptance.ResearchAcceptanceError
    ):

        evaluate(
            value=value
        )


@pytest.mark.parametrize(
    "value",
    [-1.1, 1.1],
)
def test_ic_bounds(
    value: float,
) -> None:

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="METRIC_VALUE_OUTSIDE_RANGE",
    ):

        evaluate(
            value=value
        )


def test_probability_bounds() -> None:

    gate = make_gate(
        metric="dsr",

        threshold=0.90,
    )

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="METRIC_VALUE_OUTSIDE_RANGE",
    ):

        evaluate(
            gate=gate,

            value=1.1,
        )


@pytest.mark.parametrize(
    "count",
    [-1, True, 100.0],
)
def test_invalid_observation_count(
    count: Any,
) -> None:

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="INVALID_COUNT",
    ):

        evaluate(
            count=count
        )


def test_invalid_gate_operator() -> None:

    gate = make_gate(
        operator="LE"
    )

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="INVALID_GATE_OPERATOR",
    ):

        evaluate(gate=gate)


def test_invalid_gate_metric() -> None:

    gate = make_gate(
        metric="unknown_metric"
    )

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="UNKNOWN_GATE_METRIC",
    ):

        evaluate(gate=gate)


def test_net_mean_return_can_be_negative() -> None:

    gate = make_gate(
        metric="net_mean_return",

        threshold=0.0,
    )

    assert evaluate(
        gate=gate,

        value=-0.0001,
    ).decision == "REJECT"


def test_zero_return_is_not_missing() -> None:

    gate = make_gate(
        metric="net_mean_return",

        threshold=0.0,
    )

    result = evaluate(
        gate=gate,

        value=0.0,
    )

    assert result.decision == "PASS"

    assert result.value == 0.0


def test_mathematical_pass_requires_assurance() -> None:

    gate = evaluate()

    result = acceptance._candidate_decision(
        "candidate_a",

        (gate,),

        assurance_status="ASSURANCE_UNAVAILABLE",
    )

    assert result.mathematical_decision == "PASS"

    assert result.research_decision == "INSUFFICIENT"


def test_reviewed_assurance_can_preserve_pass() -> None:

    result = acceptance._candidate_decision(
        "candidate_a",

        (evaluate(),),

        assurance_status=(
            "REVIEWED_ASSURANCE_DECLARATION"
        ),
    )

    assert result.research_decision == "PASS"

    assert result.live_authorized is False


def test_rejected_gate_has_precedence() -> None:

    passed = evaluate(
        value=0.20
    )

    rejected = evaluate(
        value=-0.20
    )

    missing = evaluate(
        value=None
    )

    result = acceptance._candidate_decision(
        "candidate_a",

        (
            passed,

            rejected,

            missing,
        ),

        assurance_status=(
            "REVIEWED_ASSURANCE_DECLARATION"
        ),
    )

    assert result.passed_gate_count == 1

    assert result.rejected_gate_count == 1

    assert result.insufficient_gate_count == 1

    assert result.research_decision == "REJECT"


def make_setup(
    tmp_path: Path,
    *,
    permissive: bool = False,
) -> tuple[Any, Any, Any, dict[str, Any]]:

    if not permissive:

        result: tuple[
            Any,
            Any,
            Any,
            dict[str, Any],
        ] = recompute_tests.make_setup(
            tmp_path
        )

        return result

    original = recompute_tests.make_setup(
        tmp_path
    )

    specification = original[3]

    # Synthetic testing thresholds only.
    # Never use these as real acceptance thresholds.

    for gate in specification["acceptance_gates"]:

        metric = gate["metric"]

        if metric == "rank_ic":

            gate["threshold"] = -1.0

            gate["min_observations"] = 30

        elif metric in (
            "psr",
            "dsr",
        ):

            gate["threshold"] = 0.0

            gate["min_observations"] = 30

        elif metric == "pbo":

            gate["threshold"] = 1.0

            gate["min_observations"] = 240

        elif metric == "outcome_coverage":

            gate["threshold"] = 0.0

            gate["min_observations"] = 1

        elif metric == "net_mean_return":

            gate["threshold"] = -1.0

            gate["min_observations"] = 1

    frozen = protocol.freeze_research_protocol(
        specification
    )

    configuration = (
        binding.bind_research_configuration(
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

        approved_utc_msc=(
            specification["frozen_utc_msc"]
            + 1000
        ),

        approval_evidence_sha256="a" * 64,
    )

    ledger = (
        ledger_module.PersistentResearchTrialLedger(
            tmp_path / "acceptance.sqlite",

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

            clock_utc_msc=(
                ledger_tests.FakeClock()
            ),
        )
    )

    return (
        frozen,

        configuration,

        ledger,

        specification,
    )


def complete_ledger(
    setup: tuple[Any, Any, Any, dict[str, Any]],
    *,
    fail_scope: Any = None,
) -> Any:

    _, _, ledger, _ = setup

    checkpoint = ledger.create()

    for scope in ledger.declared_scopes:

        checkpoint = ledger.start_trial(
            scope,

            expected=checkpoint,
        )

        if scope == fail_scope:

            checkpoint = ledger.finish_trial(
                scope,

                expected=checkpoint,

                status="FAILED",

                evidence=b"synthetic_failure",

                reason_code="SYNTHETIC_FAILURE",
            )

            continue

        document = recompute_tests.make_document(
            setup,

            scope,
        )

        payload = (
            evidence_module.encode_statistical_evidence(
                document
            )
        )

        checkpoint = ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="COMPLETED",

            evidence=payload,
        )

    return checkpoint


def make_engine(
    setup: tuple[Any, Any, Any, dict[str, Any]],
) -> Any:

    frozen, configuration, ledger, _ = setup

    return acceptance.ResearchAcceptanceEngine(
        protocol_payload=frozen.canonical_bytes,

        expected_protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        configuration=configuration,

        ledger=ledger,
    )


@pytest.fixture(scope="module")
def complete_experiment(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[Any, Any, Any]:

    setup = make_setup(
        tmp_path_factory.mktemp(
            "complete_acceptance"
        ),

        permissive=True,
    )

    checkpoint = complete_ledger(
        setup
    )

    return (
        setup,

        checkpoint,

        make_engine(setup),
    )


@pytest.fixture(scope="module")
def no_review_report(
    complete_experiment: tuple[Any, Any, Any],
) -> Any:

    _, checkpoint, instance = complete_experiment

    return instance.evaluate(
        checkpoint=checkpoint
    )


def test_all_nine_groups_recomputed(
    no_review_report: Any,
) -> None:

    assert (
        no_review_report.expected_group_count
        == 9
    )

    assert (
        no_review_report.recomputed_group_count
        == 9
    )

    assert len(
        no_review_report.groups
    ) == 9


def test_all_candidate_gates_evaluated(
    no_review_report: Any,
) -> None:

    assert (
        no_review_report.required_gates_per_candidate
        == 54
    )

    assert (
        no_review_report.actual_gates_per_candidate
        == 54
    )

    assert len(
        no_review_report.candidates
    ) == 2

    for candidate in no_review_report.candidates:

        assert candidate.gate_count == 54

        assert (
            candidate.passed_gate_count

            + candidate.rejected_gate_count

            + candidate.insufficient_gate_count

            == 54
        )


def test_unreviewed_inference_remains_insufficient(
    no_review_report: Any,
) -> None:

    for candidate in no_review_report.candidates:

        inference = [
            gate

            for gate in candidate.gate_results

            if gate.metric in (
                "psr",
                "dsr",
            )
        ]

        assert len(inference) == 18

        assert all(
            gate.decision == "INSUFFICIENT"

            and gate.value is None

            for gate in inference
        )


def test_no_automatic_promotion(
    no_review_report: Any,
) -> None:

    assert (
        no_review_report.selected_candidate_id
        is None
    )

    assert (
        no_review_report.automatic_promotion_allowed
        is False
    )

    assert (
        no_review_report.live_authorized
        is False
    )

    assert (
        no_review_report.overall_decision
        == "INSUFFICIENT"
    )


def test_incomplete_ledger_all_gates_insufficient(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    ledger = setup[2]

    checkpoint = ledger.create()

    result = make_engine(
        setup
    ).evaluate(
        checkpoint=checkpoint
    )

    assert result.recomputed_group_count == 0

    assert result.overall_decision == "INSUFFICIENT"

    for candidate in result.candidates:

        assert (
            candidate.insufficient_gate_count
            == 54
        )


def test_failed_candidate_group_preserved(
    tmp_path: Path,
) -> None:

    setup = make_setup(
        tmp_path
    )

    fail_scope = ledger_module.TrialScope(
        candidate_id="candidate_b",

        horizon_seconds=60,

        cost_scenario_id="BASELINE",
    )

    checkpoint = complete_ledger(
        setup,

        fail_scope=fail_scope,
    )

    report = make_engine(
        setup
    ).evaluate(
        checkpoint=checkpoint
    )

    assert report.recomputed_group_count == 8

    group = next(
        item

        for item in report.groups

        if item.group.horizon_seconds == 60

        and item.group.cost_scenario_id
        == "BASELINE"
    )

    assert group.status == "INSUFFICIENT"

    assert group.report_sha256 is None

    assert (
        "CANDIDATE_NOT_COMPLETED"
        in group.reason
    )


def test_wrong_protocol_configuration_rejected(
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
        acceptance.ResearchAcceptanceIntegrityError,

        match="BOUND_CONFIGURATION_MISMATCH",
    ):

        acceptance.ResearchAcceptanceEngine(
            protocol_payload=(
                frozen.canonical_bytes
            ),

            expected_protocol_sha256=(
                frozen.fingerprint_sha256
            ),

            configuration=modified,

            ledger=ledger,
        )


@pytest.fixture(scope="module")
def inference_bindings(
    complete_experiment: tuple[Any, Any, Any],
) -> tuple[Any, ...]:

    setup, checkpoint, _ = complete_experiment

    frozen, _, ledger, _ = setup

    ledger_report = ledger.inspect(
        checkpoint
    )

    result: list[Any] = []

    for horizon in (60, 300, 900):

        for scenario in (
            "BASELINE",

            "CONSERVATIVE",

            "STRESS",
        ):

            evidence_hashes = tuple(
                sorted(
                    (
                        record.scope.candidate_id,

                        record.evidence_sha256,
                    )

                    for record in ledger_report.records

                    if record.scope.horizon_seconds
                    == horizon

                    and record.scope.cost_scenario_id
                    == scenario
                )
            )

            review = (
                recompute.ReviewedInferenceAssumptions(
                    protocol_sha256=(
                        frozen.fingerprint_sha256
                    ),

                    group=recompute.StatisticalGroup(
                        horizon,

                        scenario,
                    ),

                    evidence_sha256s=evidence_hashes,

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
            )

            result.append(
                acceptance.InferenceReviewBinding(
                    group=acceptance.GroupKey(
                        horizon,

                        scenario,
                    ),

                    review=review,

                    expected_review_sha256=(
                        review.fingerprint_sha256
                    ),
                )
            )

    return tuple(result)


@pytest.fixture(scope="module")
def reviewed_metrics_report(
    complete_experiment: tuple[Any, Any, Any],

    inference_bindings: tuple[Any, ...],
) -> Any:

    _, checkpoint, instance = complete_experiment

    return instance.evaluate(
        checkpoint=checkpoint,

        inference_reviews=inference_bindings,
    )


def test_mathematical_pass_without_assurance(
    reviewed_metrics_report: Any,
) -> None:

    for candidate in (
        reviewed_metrics_report.candidates
    ):

        assert (
            candidate.mathematical_decision
            == "PASS"
        )

        assert (
            candidate.research_decision
            == "INSUFFICIENT"
        )

        assert candidate.passed_gate_count == 54


@pytest.fixture(scope="module")
def assurance_review(
    complete_experiment: tuple[Any, Any, Any],

    reviewed_metrics_report: Any,
) -> Any:

    setup, checkpoint, _ = complete_experiment

    frozen, configuration, _, _ = setup

    return acceptance.ReviewedResearchAssurance(
        protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        binding_sha256=(
            configuration.binding_sha256
        ),

        approval_sha256=(
            checkpoint.approval_sha256
        ),

        checkpoint_head_sha256=(
            checkpoint.head_sha256
        ),

        checkpoint_event_count=(
            checkpoint.event_count
        ),

        group_report_sha256s=tuple(
            sorted(
                (
                    group.group,

                    group.report_sha256,
                )

                for group
                in reviewed_metrics_report.groups
            )
        ),

        authority_id="synthetic_assurance_reviewer",

        reviewed_utc_msc=(
            recompute_tests.BASE
            + 20_000
        ),

        claims=tuple(
            acceptance.AssuranceClaim(
                name=name,

                verified=True,

                evidence_sha256=(
                    hashlib.sha256(
                        name.encode("utf-8")
                    ).hexdigest()
                ),
            )

            for name
            in acceptance.REQUIRED_ASSURANCE_CLAIMS
        ),
    )


def test_complete_synthetic_assurance_pass(
    complete_experiment: tuple[Any, Any, Any],

    inference_bindings: tuple[Any, ...],

    assurance_review: Any,
) -> None:

    _, checkpoint, instance = complete_experiment

    report = instance.evaluate(
        checkpoint=checkpoint,

        inference_reviews=inference_bindings,

        assurance=assurance_review,

        expected_assurance_sha256=(
            assurance_review.fingerprint_sha256
        ),
    )

    assert report.overall_decision == "PASS"

    assert report.passing_candidate_ids == (
        "candidate_a",

        "candidate_b",
    )

    assert report.assurance_status == (
        "REVIEWED_ASSURANCE_DECLARATION"
    )

    assert report.live_authorized is False

    assert report.selected_candidate_id is None


def test_assurance_claim_failure_withholds_pass(
    complete_experiment: tuple[Any, Any, Any],

    inference_bindings: tuple[Any, ...],

    assurance_review: Any,
) -> None:

    _, checkpoint, instance = complete_experiment

    claims = list(
        assurance_review.claims
    )

    claims[0] = replace(
        claims[0],

        verified=False,
    )

    modified = replace(
        assurance_review,

        claims=tuple(claims),
    )

    report = instance.evaluate(
        checkpoint=checkpoint,

        inference_reviews=inference_bindings,

        assurance=modified,

        expected_assurance_sha256=(
            modified.fingerprint_sha256
        ),
    )

    assert report.overall_decision == "INSUFFICIENT"

    assert report.assurance_status == (
        "ASSURANCE_CLAIMS_UNSATISFIED"
    )


def test_wrong_assurance_hash_rejected(
    complete_experiment: tuple[Any, Any, Any],

    inference_bindings: tuple[Any, ...],

    assurance_review: Any,
) -> None:

    _, checkpoint, instance = complete_experiment

    with pytest.raises(
        acceptance.ResearchAcceptanceIntegrityError,

        match="ASSURANCE_FINGERPRINT_MISMATCH",
    ):

        instance.evaluate(
            checkpoint=checkpoint,

            inference_reviews=inference_bindings,

            assurance=assurance_review,

            expected_assurance_sha256="f" * 64,
        )


def test_assurance_bound_to_exact_reports(
    complete_experiment: tuple[Any, Any, Any],

    inference_bindings: tuple[Any, ...],

    assurance_review: Any,
) -> None:

    _, checkpoint, instance = complete_experiment

    modified = replace(
        assurance_review,

        group_report_sha256s=(
            assurance_review.group_report_sha256s[:-1]
        ),
    )

    with pytest.raises(
        acceptance.ResearchAcceptanceIntegrityError,

        match="ASSURANCE_REPORT_UNIVERSE_MISMATCH",
    ):

        instance.evaluate(
            checkpoint=checkpoint,

            inference_reviews=inference_bindings,

            assurance=modified,

            expected_assurance_sha256=(
                modified.fingerprint_sha256
            ),
        )


def test_assurance_cannot_predate_completion(
    complete_experiment: tuple[Any, Any, Any],

    inference_bindings: tuple[Any, ...],

    assurance_review: Any,
) -> None:

    _, checkpoint, instance = complete_experiment

    modified = replace(
        assurance_review,

        reviewed_utc_msc=(
            recompute_tests.BASE
        ),
    )

    with pytest.raises(
        acceptance.ResearchAcceptanceIntegrityError,

        match="ASSURANCE_PRECEDES_RESEARCH_EVIDENCE",
    ):

        instance.evaluate(
            checkpoint=checkpoint,

            inference_reviews=inference_bindings,

            assurance=modified,

            expected_assurance_sha256=(
                modified.fingerprint_sha256
            ),
        )


def test_missing_assurance_claim_rejected(
    assurance_review: Any,
) -> None:

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="INCOMPLETE_ASSURANCE_CLAIMS",
    ):

        replace(
            assurance_review,

            claims=assurance_review.claims[:-1],
        )


def test_duplicate_assurance_claim_rejected(
    assurance_review: Any,
) -> None:

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="DUPLICATE_ASSURANCE_CLAIM",
    ):

        replace(
            assurance_review,

            claims=(
                assurance_review.claims

                + (
                    assurance_review.claims[0],
                )
            ),
        )


def test_duplicate_inference_group_rejected(
    complete_experiment: tuple[Any, Any, Any],

    inference_bindings: tuple[Any, ...],
) -> None:

    _, checkpoint, instance = complete_experiment

    with pytest.raises(
        acceptance.ResearchAcceptanceError,

        match="DUPLICATE_GROUP_INFERENCE_REVIEW",
    ):

        instance.evaluate(
            checkpoint=checkpoint,

            inference_reviews=(
                inference_bindings

                + (
                    inference_bindings[0],
                )
            ),
        )


def test_final_report_deterministic(
    complete_experiment: tuple[Any, Any, Any],

    no_review_report: Any,
) -> None:

    _, checkpoint, instance = complete_experiment

    repeated = instance.evaluate(
        checkpoint=checkpoint
    )

    assert repeated == no_review_report

    assert len(
        repeated.report_sha256
    ) == 64


def test_integrity_errors_not_hidden(
    complete_experiment: tuple[Any, Any, Any],

    monkeypatch: pytest.MonkeyPatch,
) -> None:

    setup, checkpoint, _ = complete_experiment

    instance = make_engine(
        setup
    )

    def corrupted_group(
        *args: Any,

        **kwargs: Any,
    ) -> Any:

        raise ValueError(
            "SYNTHETIC_EVIDENCE_CORRUPTION"
        )

    monkeypatch.setattr(
        instance._recompute,

        "evaluate_group",

        corrupted_group,
    )

    with pytest.raises(
        ValueError,

        match="SYNTHETIC_EVIDENCE_CORRUPTION",
    ):

        instance.evaluate(
            checkpoint=checkpoint
        )
