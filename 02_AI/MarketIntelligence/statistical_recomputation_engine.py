
"""
PulseViper Quantum Brain — Phase E.1-F.3-B.2.

Ledger-bound statistical recomputation.

Reuses existing IC, Sharpe, PSR, DSR and CSCV engines.

Provides:
- Complete candidate-universe verification.
- Common statistical definition checks.
- Fixed-period return alignment.
- Predictive and economic metric recomputation.
- Regime-conditioned predictive statistics.
- Explicit inference assumption restrictions.
- Deterministic research report fingerprints.

No model training, dataset loading, protected partition
access, execution authorization or live trading.

Structurally verified input evidence is not proof of
underlying financial authenticity.
"""

from __future__ import annotations

import hashlib
import importlib
import math

from dataclasses import asdict, dataclass
from typing import Any, Mapping


protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

binding_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.research_policy_binding"
)

evidence_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.statistical_evidence_contract"
)

ledger_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.persistent_research_trial_ledger"
)

ic_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.information_coefficient"
)

sharpe_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.sharpe_research_statistics"
)

pbo_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.overfitting_research"
)


REPORT_SCHEMA = "PV_QB_STATISTICAL_RECOMPUTATION_V1"


class StatisticalRecomputationError(ValueError):
    """Inconsistent statistical research evidence."""


class IncompleteResearchUniverseError(
    StatisticalRecomputationError
):
    """Complete candidate evidence is unavailable."""


def _canonical(
    document: Mapping[str, Any],
) -> bytes:

    payload: bytes = (
        protocol_module.canonical_json_bytes(
            document
        )
    )

    return payload


def _sha(
    payload: bytes,
) -> str:

    return hashlib.sha256(
        payload
    ).hexdigest()


def _number(
    value: Any,
    name: str,
) -> float:

    if type(value) not in (int, float):

        raise StatisticalRecomputationError(
            f"INVALID_NUMBER:{name}"
        )

    try:

        result = float(value)

    except (
        TypeError,
        ValueError,
        OverflowError,
    ) as exc:

        raise StatisticalRecomputationError(
            f"INVALID_NUMBER:{name}"
        ) from exc

    if not math.isfinite(result):

        raise StatisticalRecomputationError(
            f"NON_FINITE_NUMBER:{name}"
        )

    return result


def _mean(
    values: tuple[float, ...],
) -> float:

    if not values:

        raise StatisticalRecomputationError(
            "EMPTY_RETURN_SERIES"
        )

    scale = max(
        abs(value)
        for value in values
    )

    if scale == 0.0:

        return 0.0

    result = (
        math.fsum(
            value / scale
            for value in values
        )

        / len(values)

        * scale
    )

    return _number(
        result,
        "mean_excess_return",
    )


@dataclass(frozen=True, order=True)
class StatisticalGroup:

    horizon_seconds: int

    cost_scenario_id: str

    def __post_init__(self) -> None:

        if (
            type(self.horizon_seconds) is not int

            or self.horizon_seconds
            not in (60, 300, 900)
        ):
            raise StatisticalRecomputationError(
                "INVALID_GROUP_HORIZON"
            )

        if self.cost_scenario_id not in (
            "BASELINE",
            "CONSERVATIVE",
            "STRESS",
        ):
            raise StatisticalRecomputationError(
                "INVALID_GROUP_COST_SCENARIO"
            )


@dataclass(frozen=True)
class ReviewedInferenceAssumptions:
    """Externally reviewed inference declaration.

    Hash verification binds the declaration to the
    exact candidate evidence universe.

    It does not prove the assumptions are true.
    """

    protocol_sha256: str

    group: StatisticalGroup

    evidence_sha256s: tuple[
        tuple[str, str], ...
    ]

    returns_independence_justified: bool

    trial_normality_justified: bool

    effective_independent_trials: int

    review_evidence_id: str

    dependence_evidence_id: str

    def __post_init__(self) -> None:

        for name in (
            "returns_independence_justified",

            "trial_normality_justified",
        ):

            if type(getattr(self, name)) is not bool:

                raise StatisticalRecomputationError(
                    f"INVALID_ASSUMPTION_FLAG:{name}"
                )

        if (
            type(self.effective_independent_trials)
            is not int

            or self.effective_independent_trials < 1
        ):
            raise StatisticalRecomputationError(
                "INVALID_EFFECTIVE_TRIAL_COUNT"
            )

        for name in (
            "review_evidence_id",

            "dependence_evidence_id",
        ):

            value = getattr(
                self,
                name,
            )

            if (
                type(value) is not str
                or not value.strip()
                or value != value.strip()
            ):
                raise StatisticalRecomputationError(
                    f"INVALID_REVIEW_EVIDENCE:{name}"
                )

    @property
    def fingerprint_sha256(self) -> str:

        return _sha(
            _canonical(
                asdict(self)
            )
        )


@dataclass(frozen=True)
class RegimeStatistics:

    regime_state: str

    prediction_count: int

    matured_count: int

    outcome_coverage: float | None

    pearson_ic: float | None

    rank_ic: float | None

    sample_count: int

    status: str


@dataclass(frozen=True)
class CandidateStatistics:

    candidate_id: str

    evidence_sha256: str

    prediction_count: int

    matured_count: int

    missing_entry_count: int

    missing_exit_count: int

    outcome_coverage: float

    pearson_ic: float | None

    rank_ic: float | None

    ic_sample_count: int

    ic_status: str

    non_overlapping_rank_ic: float | None

    non_overlapping_ic_sample_count: int

    rank_icir: float | None

    rank_ic_valid_windows: int

    return_period_count: int

    mean_excess_return: float

    sharpe_per_period: float | None

    psr: float | None

    psr_status: str

    dsr: float | None

    dsr_status: str

    regime_statistics: tuple[
        RegimeStatistics, ...
    ]

    live_authorized: bool = False


@dataclass(frozen=True)
class RecomputedStatisticalReport:

    experiment_id: str

    protocol_sha256: str

    binding_sha256: str

    checkpoint_head_sha256: str

    checkpoint_event_count: int

    group: StatisticalGroup

    as_of_utc_msc: int

    candidate_count: int

    return_period_count: int

    candidates: tuple[
        CandidateStatistics, ...
    ]

    pbo: float | None

    pbo_status: str

    pbo_combination_count: int | None

    pbo_report_id: str | None

    reviewed_assumptions_sha256: str | None

    report_sha256: str

    status: str = (
        "RECOMPUTED_FROM_STRUCTURAL_EVIDENCE"
    )

    live_authorized: bool = False


def _construct_ic_observations(
    document: dict[str, Any],
) -> tuple[Any, tuple[Any, ...]]:

    context = ic_module.ICResearchContext(
        experiment_id=document[
            "experiment_id"
        ],

        dataset_id=document[
            "dataset_id"
        ],

        model_id=document[
            "candidate_id"
        ],

        broker_context_id=document[
            "broker_context_id"
        ],

        score_definition_id=document[
            "score_definition_id"
        ],

        outcome_definition_id=document[
            "outcome_definition_id"
        ],

        horizon_seconds=document[
            "horizon_seconds"
        ],
    )

    observations = tuple(
        ic_module.ICObservation(
            observation_id=row[
                "observation_id"
            ],

            context=context,

            feature_available_utc_msc=row[
                "feature_available_utc_msc"
            ],

            prediction_available_utc_msc=row[
                "prediction_available_utc_msc"
            ],

            score=row["score"],

            status=row["status"],

            entry_utc_msc=row[
                "entry_utc_msc"
            ],

            label_end_utc_msc=row[
                "label_end_utc_msc"
            ],

            outcome_available_utc_msc=row[
                "outcome_available_utc_msc"
            ],

            outcome=row["outcome"],
        )

        for row in document["predictions"]
    )

    return context, observations


def _sharpe_context(
    document: dict[str, Any],
) -> Any:

    return sharpe_module.SharpeResearchContext(
        experiment_id=document[
            "experiment_id"
        ],

        dataset_id=document[
            "dataset_id"
        ],

        broker_context_id=document[
            "broker_context_id"
        ],

        return_definition_id=document[
            "return_definition_id"
        ],

        cost_scenario_id=document[
            "cost_scenario_id"
        ],

        sampling_period_seconds=document[
            "sampling_period_seconds"
        ],

        return_unit=document[
            "return_unit"
        ],
    )


def _construct_returns(
    document: dict[str, Any],
    context: Any,
) -> tuple[Any, ...]:

    return tuple(
        sharpe_module.ReturnObservation(
            observation_id=row[
                "observation_id"
            ],

            context=context,

            strategy_id=document[
                "candidate_id"
            ],

            period_start_utc_msc=row[
                "period_start_utc_msc"
            ],

            period_end_utc_msc=row[
                "period_end_utc_msc"
            ],

            available_utc_msc=row[
                "available_utc_msc"
            ],

            excess_return=row[
                "excess_return"
            ],

            evidence_id=row[
                "evidence_id"
            ],
        )

        for row in document["returns"]
    )


def _return_values(
    document: dict[str, Any],
) -> tuple[float, ...]:

    return tuple(
        _number(
            row["excess_return"],
            "excess_return",
        )

        for row in document["returns"]
    )


def _verify_common_basis(
    documents: tuple[
        dict[str, Any], ...
    ],
) -> None:

    if not documents:

        raise IncompleteResearchUniverseError(
            "EMPTY_CANDIDATE_UNIVERSE"
        )

    reference = documents[0]

    common_fields = (
        "schema",
        "experiment_id",
        "protocol_sha256",
        "binding_sha256",
        "dataset_id",
        "dataset_sha256",
        "broker_context_id",
        "broker_specification_sha256",
        "horizon_seconds",
        "cost_scenario_id",
        "cost_definition_sha256",
        "evaluation_start_utc_msc",
        "evaluation_end_utc_msc",
        "as_of_utc_msc",
        "sampling_period_seconds",
        "return_unit",
        "return_definition_id",
        "score_definition_id",
        "outcome_definition_id",
    )

    reference_periods = tuple(
        (
            row["period_start_utc_msc"],

            row["period_end_utc_msc"],
        )

        for row in reference["returns"]
    )

    reference_predictions = tuple(
        (
            row["observation_id"],

            row["feature_available_utc_msc"],

            row["prediction_available_utc_msc"],

            row["regime_state"],

            row["regime_available_utc_msc"],
        )

        for row in reference["predictions"]
    )

    for document in documents[1:]:

        for field in common_fields:

            if document[field] != reference[field]:

                raise StatisticalRecomputationError(
                    f"COMMON_BASIS_MISMATCH:{field}"
                )

        periods = tuple(
            (
                row["period_start_utc_msc"],

                row["period_end_utc_msc"],
            )

            for row in document["returns"]
        )

        if periods != reference_periods:

            raise StatisticalRecomputationError(
                "CANDIDATE_RETURN_TIMELINE_MISMATCH"
            )

        predictions = tuple(
            (
                row["observation_id"],

                row["feature_available_utc_msc"],

                row["prediction_available_utc_msc"],

                row["regime_state"],

                row["regime_available_utc_msc"],
            )

            for row in document["predictions"]
        )

        if predictions != reference_predictions:

            raise StatisticalRecomputationError(
                "CANDIDATE_PREDICTION_BASIS_MISMATCH"
            )


def _regime_statistics(
    document: dict[str, Any],
    observations: tuple[Any, ...],
    context: Any,
    policy: Any,
) -> tuple[RegimeStatistics, ...]:

    results: list[
        RegimeStatistics
    ] = []

    for state in sorted(
        evidence_module.ALLOWED_REGIMES
    ):

        selected = tuple(
            observation

            for row, observation in zip(
                document["predictions"],

                observations,

                strict=True,
            )

            if row["regime_state"] == state
        )

        if not selected:

            results.append(
                RegimeStatistics(
                    regime_state=state,

                    prediction_count=0,

                    matured_count=0,

                    outcome_coverage=None,

                    pearson_ic=None,

                    rank_ic=None,

                    sample_count=0,

                    status="NO_REGIME_OBSERVATIONS",
                )
            )

            continue

        report = (
            ic_module.InformationCoefficientEngine(
                context,

                policy,
            ).evaluate(
                selected,

                as_of_utc_msc=document[
                    "as_of_utc_msc"
                ],
            )
        )

        results.append(
            RegimeStatistics(
                regime_state=state,

                prediction_count=(
                    report.total_observations
                ),

                matured_count=(
                    report.matured_observations
                ),

                outcome_coverage=(
                    report.outcome_coverage
                ),

                pearson_ic=(
                    report.full_sample.pearson
                ),

                rank_ic=(
                    report.full_sample.spearman
                ),

                sample_count=(
                    report.full_sample.sample_count
                ),

                status=(
                    report.full_sample.status
                ),
            )
        )

    return tuple(results)


def _verify_review(
    review: ReviewedInferenceAssumptions | None,
    *,
    expected_review_sha256: str | None,
    protocol_sha256: str,
    group: StatisticalGroup,
    evidence: tuple[Any, ...],
) -> str | None:

    if review is None:

        if expected_review_sha256 is not None:

            raise StatisticalRecomputationError(
                "MISSING_INFERENCE_REVIEW"
            )

        return None

    if expected_review_sha256 is None:

        raise StatisticalRecomputationError(
            "MISSING_TRUSTED_REVIEW_FINGERPRINT"
        )

    actual = review.fingerprint_sha256

    if actual != expected_review_sha256:

        raise StatisticalRecomputationError(
            "INFERENCE_REVIEW_FINGERPRINT_MISMATCH"
        )

    if review.protocol_sha256 != protocol_sha256:

        raise StatisticalRecomputationError(
            "INFERENCE_REVIEW_PROTOCOL_MISMATCH"
        )

    if review.group != group:

        raise StatisticalRecomputationError(
            "INFERENCE_REVIEW_GROUP_MISMATCH"
        )

    expected_evidence = tuple(
        sorted(
            (
                item.scope.candidate_id,

                item.evidence_sha256,
            )

            for item in evidence
        )
    )

    if (
        review.evidence_sha256s
        != expected_evidence
    ):
        raise StatisticalRecomputationError(
            "INFERENCE_REVIEW_EVIDENCE_MISMATCH"
        )

    if (
        review.effective_independent_trials
        > len(evidence)
    ):
        raise StatisticalRecomputationError(
            "EFFECTIVE_TRIAL_COUNT_EXCEEDS_UNIVERSE"
        )

    return actual


def _build_sharpe_ledger(
    *,
    documents: tuple[
        dict[str, Any], ...
    ],

    evidence: tuple[Any, ...],

    policy: Any,

    review: ReviewedInferenceAssumptions | None,

    context: Any,

    checkpoint: Any,
) -> Any:

    if review is None:

        return None

    trials: list[Any] = []

    for document, verified in zip(
        documents,

        evidence,

        strict=True,
    ):

        try:

            moments = (
                sharpe_module.calculate_return_moments(
                    _return_values(
                        document
                    ),

                    min_samples=policy.min_samples,
                )
            )

        except sharpe_module.SharpeInsufficientEvidenceError:

            # DSR cannot silently discard an
            # unsuccessful or undefined candidate.

            return None

        trials.append(
            sharpe_module.SharpeTrial(
                trial_id=document[
                    "candidate_id"
                ],

                context=context,

                period_start_utc_msc=document[
                    "evaluation_start_utc_msc"
                ],

                period_end_utc_msc=document[
                    "evaluation_end_utc_msc"
                ],

                sample_count=(
                    moments.sample_count
                ),

                sharpe_per_period=(
                    moments.sharpe_per_period
                ),

                available_utc_msc=max(
                    row["available_utc_msc"]

                    for row in document["returns"]
                ),

                evidence_id=(
                    verified.evidence_sha256
                ),
            )
        )

    return sharpe_module.TrialLedger(
        ledger_id=checkpoint.head_sha256,

        context=context,

        expected_trial_ids=tuple(
            document["candidate_id"]

            for document in documents
        ),

        trials=tuple(trials),

        effective_independent_trials=(
            review.effective_independent_trials
        ),

        effective_trials_evidence_id=(
            review.dependence_evidence_id
        ),

        complete_search_declared=True,
    )


def _calculate_pbo(
    *,
    documents: tuple[
        dict[str, Any], ...
    ],

    evidence: tuple[Any, ...],

    policy: Any,

    checkpoint: Any,
) -> tuple[
    float | None,
    str,
    int | None,
    str | None,
]:

    first = documents[0]

    context = pbo_module.PBOResearchContext(
        experiment_id=first[
            "experiment_id"
        ],

        dataset_id=first[
            "dataset_id"
        ],

        broker_context_id=first[
            "broker_context_id"
        ],

        return_definition_id=first[
            "return_definition_id"
        ],

        cost_scenario_id=first[
            "cost_scenario_id"
        ],

        sampling_period_seconds=first[
            "sampling_period_seconds"
        ],

        return_unit=first[
            "return_unit"
        ],
    )

    candidates = tuple(
        pbo_module.CandidateReturnSeries(
            candidate_id=document[
                "candidate_id"
            ],

            context=context,

            period_starts_utc_msc=tuple(
                row["period_start_utc_msc"]

                for row in document["returns"]
            ),

            excess_returns=_return_values(
                document
            ),

            available_utc_msc=tuple(
                row["available_utc_msc"]

                for row in document["returns"]
            ),

            evidence_id=verified.evidence_sha256,
        )

        for document, verified in zip(
            documents,

            evidence,

            strict=True,
        )
    )

    universe = pbo_module.CandidateUniverse(
        universe_id=_sha(
            _canonical({
                "checkpoint": (
                    checkpoint.head_sha256
                ),

                "horizon": first[
                    "horizon_seconds"
                ],

                "scenario": first[
                    "cost_scenario_id"
                ],

                "evidence": [
                    item.evidence_sha256

                    for item in evidence
                ],
            })
        ),

        context=context,

        expected_candidate_ids=tuple(
            document["candidate_id"]

            for document in documents
        ),

        candidates=candidates,

        complete_search_declared=True,

        search_evidence_id=(
            checkpoint.head_sha256
        ),
    )

    try:

        report = (
            pbo_module.CSCVOverfittingEngine(
                policy
            ).evaluate(
                universe,

                as_of_utc_msc=first[
                    "as_of_utc_msc"
                ],
            )
        )

    except pbo_module.OverfittingInsufficientEvidenceError as exc:

        return (
            None,

            f"INSUFFICIENT_EVIDENCE:{exc}",

            None,

            None,
        )

    return (
        report.pbo,

        report.status,

        report.combination_count,

        report.report_id,
    )


def _candidate_statistics(
    *,
    document: dict[str, Any],

    verified: Any,

    ic_policy: Any,

    sharpe_policy: Any,

    context: Any,

    assumptions: Any,

    sharpe_ledger: Any,
) -> CandidateStatistics:

    ic_context, observations = (
        _construct_ic_observations(
            document
        )
    )

    ic_report = (
        ic_module.InformationCoefficientEngine(
            ic_context,

            ic_policy,
        ).evaluate(
            observations,

            as_of_utc_msc=document[
                "as_of_utc_msc"
            ],
        )
    )

    if (
        ic_report.total_observations
        != verified.prediction_count

        or ic_report.matured_observations
        != verified.matured_count

        or ic_report.missing_entry_count
        != verified.missing_entry_count

        or ic_report.missing_exit_count
        != verified.missing_exit_count

        or ic_report.pending_count != 0
    ):
        raise StatisticalRecomputationError(
            "IC_EVIDENCE_ACCOUNTING_MISMATCH"
        )

    returns = _construct_returns(
        document,

        context,
    )

    values = _return_values(
        document
    )

    mean_return = _mean(values)

    sharpe: float | None = None

    psr: float | None = None

    dsr: float | None = None

    psr_status = "INSUFFICIENT_EVIDENCE"

    dsr_status = "INSUFFICIENT_EVIDENCE"

    try:

        report = (
            sharpe_module.SharpeResearchEngine(
                context,

                sharpe_policy,
            ).evaluate(
                returns,

                strategy_id=document[
                    "candidate_id"
                ],

                evaluation_start_utc_msc=document[
                    "evaluation_start_utc_msc"
                ],

                evaluation_end_utc_msc=document[
                    "evaluation_end_utc_msc"
                ],

                as_of_utc_msc=document[
                    "as_of_utc_msc"
                ],

                assumptions=assumptions,

                ledger=sharpe_ledger,
            )
        )

        if (
            report.moments.sample_count
            != verified.return_period_count
        ):
            raise StatisticalRecomputationError(
                "SHARPE_RETURN_COUNT_MISMATCH"
            )

        if not math.isclose(
            report.moments.mean_excess_return,

            mean_return,

            rel_tol=1e-10,

            abs_tol=1e-15,
        ):
            raise StatisticalRecomputationError(
                "MEAN_RETURN_RECOMPUTATION_MISMATCH"
            )

        sharpe = (
            report.moments.sharpe_per_period
        )

        psr = report.psr

        psr_status = report.psr_status

        dsr = report.dsr

        dsr_status = report.dsr_status

    except sharpe_module.SharpeInsufficientEvidenceError as exc:

        psr_status = (
            f"INSUFFICIENT_EVIDENCE:{exc}"
        )

        dsr_status = psr_status

    regimes = _regime_statistics(
        document,

        observations,

        ic_context,

        ic_policy,
    )

    if sum(
        item.prediction_count

        for item in regimes
    ) != verified.prediction_count:

        raise StatisticalRecomputationError(
            "REGIME_PREDICTION_ACCOUNTING_MISMATCH"
        )

    if sum(
        item.matured_count

        for item in regimes
    ) != verified.matured_count:

        raise StatisticalRecomputationError(
            "REGIME_OUTCOME_ACCOUNTING_MISMATCH"
        )

    return CandidateStatistics(
        candidate_id=document[
            "candidate_id"
        ],

        evidence_sha256=(
            verified.evidence_sha256
        ),

        prediction_count=(
            verified.prediction_count
        ),

        matured_count=(
            verified.matured_count
        ),

        missing_entry_count=(
            verified.missing_entry_count
        ),

        missing_exit_count=(
            verified.missing_exit_count
        ),

        outcome_coverage=(
            ic_report.outcome_coverage
        ),

        pearson_ic=(
            ic_report.full_sample.pearson
        ),

        rank_ic=(
            ic_report.full_sample.spearman
        ),

        ic_sample_count=(
            ic_report.full_sample.sample_count
        ),

        ic_status=(
            ic_report.full_sample.status
        ),

        non_overlapping_rank_ic=(
            ic_report.non_overlapping_sample.spearman
        ),

        non_overlapping_ic_sample_count=(
            ic_report.non_overlapping_sample.sample_count
        ),

        rank_icir=(
            ic_report.rank_stability.icir
        ),

        rank_ic_valid_windows=(
            ic_report.rank_stability.valid_window_count
        ),

        return_period_count=(
            verified.return_period_count
        ),

        mean_excess_return=mean_return,

        sharpe_per_period=sharpe,

        psr=psr,

        psr_status=psr_status,

        dsr=dsr,

        dsr_status=dsr_status,

        regime_statistics=regimes,
    )


class StatisticalRecomputationEngine:
    """Recompute one horizon/cost group from the
    complete independently checkpointed ledger.
    """

    def __init__(
        self,
        *,
        protocol_payload: bytes,

        expected_protocol_sha256: str,

        configuration: Any,

        ledger: Any,
    ) -> None:

        verified = (
            binding_module.bind_research_configuration(
                protocol_payload,

                expected_protocol_sha256=(
                    expected_protocol_sha256
                ),
            )
        )

        if configuration != verified:

            raise StatisticalRecomputationError(
                "BOUND_CONFIGURATION_MISMATCH"
            )

        if (
            ledger.protocol_sha256
            != expected_protocol_sha256
        ):
            raise StatisticalRecomputationError(
                "LEDGER_PROTOCOL_MISMATCH"
            )

        self._protocol_payload = protocol_payload

        self._protocol_sha256 = (
            expected_protocol_sha256
        )

        self._configuration = verified

        self._ledger = ledger

    def _policy(
        self,
        name: str,
    ) -> Any:

        return binding_module.materialize_bound_policy(
            self._configuration,

            name,

            protocol_payload=(
                self._protocol_payload
            ),

            expected_protocol_sha256=(
                self._protocol_sha256
            ),
        )

    def evaluate_group(
        self,
        group: StatisticalGroup,
        *,
        checkpoint: Any,

        inference_review: (
            ReviewedInferenceAssumptions | None
        ) = None,

        expected_review_sha256: str | None = None,
    ) -> RecomputedStatisticalReport:

        ledger_report = self._ledger.inspect(
            checkpoint
        )

        if not ledger_report.all_scopes_accounted_for:

            raise IncompleteResearchUniverseError(
                "INCOMPLETE_GLOBAL_TRIAL_ACCOUNTING"
            )

        expected_ids = tuple(
            self._configuration.candidate_ids
        )

        records = {
            (
                record.scope.candidate_id,

                record.scope.horizon_seconds,

                record.scope.cost_scenario_id,
            ): record

            for record in ledger_report.records
        }

        verified_evidence: list[Any] = []

        for candidate_id in expected_ids:

            key = (
                candidate_id,

                group.horizon_seconds,

                group.cost_scenario_id,
            )

            record = records.get(key)

            if (
                record is None

                or record.status != "COMPLETED"
            ):
                raise IncompleteResearchUniverseError(
                    f"CANDIDATE_NOT_COMPLETED:{candidate_id}"
                )

            scope = evidence_module.EvidenceScope(
                candidate_id=candidate_id,

                horizon_seconds=(
                    group.horizon_seconds
                ),

                cost_scenario_id=(
                    group.cost_scenario_id
                ),
            )

            verified = (
                evidence_module.verify_completed_trial_evidence(
                    ledger=self._ledger,

                    checkpoint=checkpoint,

                    protocol_payload=(
                        self._protocol_payload
                    ),

                    expected_protocol_sha256=(
                        self._protocol_sha256
                    ),

                    configuration=(
                        self._configuration
                    ),

                    scope=scope,
                )
            )

            verified_evidence.append(
                verified
            )

        evidence = tuple(
            verified_evidence
        )

        documents = tuple(
            item.to_document()

            for item in evidence
        )

        _verify_common_basis(
            documents
        )

        review_sha256 = _verify_review(
            inference_review,

            expected_review_sha256=(
                expected_review_sha256
            ),

            protocol_sha256=(
                self._protocol_sha256
            ),

            group=group,

            evidence=evidence,
        )

        ic_policy = self._policy(
            "information_coefficient"
        )

        sharpe_policy = self._policy(
            "sharpe"
        )

        pbo_policy = self._policy(
            "pbo"
        )

        context = _sharpe_context(
            documents[0]
        )

        # No automatic inference approval.

        if inference_review is None:

            assumptions = (
                sharpe_module.InferenceAssumptions(
                    returns_independence_justified=False,

                    trial_normality_justified=False,

                    review_evidence_id=(
                        "NO_REVIEW_AVAILABLE"
                    ),
                )
            )

        else:

            assumptions = (
                sharpe_module.InferenceAssumptions(
                    returns_independence_justified=(
                        inference_review
                        .returns_independence_justified
                    ),

                    trial_normality_justified=(
                        inference_review
                        .trial_normality_justified
                    ),

                    review_evidence_id=(
                        inference_review.review_evidence_id
                    ),
                )
            )

        sharpe_ledger = _build_sharpe_ledger(
            documents=documents,

            evidence=evidence,

            policy=sharpe_policy,

            review=inference_review,

            context=context,

            checkpoint=checkpoint,
        )

        candidates = tuple(
            _candidate_statistics(
                document=document,

                verified=verified,

                ic_policy=ic_policy,

                sharpe_policy=sharpe_policy,

                context=context,

                assumptions=assumptions,

                sharpe_ledger=sharpe_ledger,
            )

            for document, verified in zip(
                documents,

                evidence,

                strict=True,
            )
        )

        pbo, pbo_status, combinations, pbo_id = (
            _calculate_pbo(
                documents=documents,

                evidence=evidence,

                policy=pbo_policy,

                checkpoint=checkpoint,
            )
        )

        identity = {
            "schema": REPORT_SCHEMA,

            "experiment_id": (
                self._configuration.experiment_id
            ),

            "protocol_sha256": (
                self._protocol_sha256
            ),

            "binding_sha256": (
                self._configuration.binding_sha256
            ),

            "checkpoint": asdict(
                checkpoint
            ),

            "group": asdict(
                group
            ),

            "as_of_utc_msc": documents[0][
                "as_of_utc_msc"
            ],

            "candidate_count": len(
                candidates
            ),

            "return_period_count": (
                evidence[0].return_period_count
            ),

            "candidates": [
                asdict(candidate)

                for candidate in candidates
            ],

            "pbo": pbo,

            "pbo_status": pbo_status,

            "pbo_combination_count": combinations,

            "pbo_report_id": pbo_id,

            "reviewed_assumptions_sha256": (
                review_sha256
            ),

            "live_authorized": False,
        }

        return RecomputedStatisticalReport(
            experiment_id=(
                self._configuration.experiment_id
            ),

            protocol_sha256=(
                self._protocol_sha256
            ),

            binding_sha256=(
                self._configuration.binding_sha256
            ),

            checkpoint_head_sha256=(
                checkpoint.head_sha256
            ),

            checkpoint_event_count=(
                checkpoint.event_count
            ),

            group=group,

            as_of_utc_msc=documents[0][
                "as_of_utc_msc"
            ],

            candidate_count=len(
                candidates
            ),

            return_period_count=(
                evidence[0].return_period_count
            ),

            candidates=candidates,

            pbo=pbo,

            pbo_status=pbo_status,

            pbo_combination_count=combinations,

            pbo_report_id=pbo_id,

            reviewed_assumptions_sha256=(
                review_sha256
            ),

            report_sha256=_sha(
                _canonical(identity)
            ),
        )
