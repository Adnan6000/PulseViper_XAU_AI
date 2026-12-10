
"""
PulseViper Quantum Brain — Phase E.1-F.3-C.

Final development research acceptance engine.

Recomputes all declared statistical groups and evaluates
all frozen acceptance gates for every candidate.

Separates mathematical gate satisfaction from independently
reviewed research assurance.

No automatic candidate selection, model promotion,
protected partition access, model training or live trading.
"""

from __future__ import annotations

import hashlib
import importlib
import math
import re

from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence


protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

binding_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.research_policy_binding"
)

recompute_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.statistical_recomputation_engine"
)


SCHEMA = "PV_QB_RESEARCH_ACCEPTANCE_V1"

ASSURANCE_SCHEMA = "PV_QB_RESEARCH_ASSURANCE_V1"

PASS = "PASS"

REJECT = "REJECT"

INSUFFICIENT = "INSUFFICIENT"


METRIC_BOUNDS = {
    "pearson_ic": (-1.0, 1.0),
    "rank_ic": (-1.0, 1.0),
    "psr": (0.0, 1.0),
    "dsr": (0.0, 1.0),
    "pbo": (0.0, 1.0),
    "outcome_coverage": (0.0, 1.0),
    "net_mean_return": None,
}


REQUIRED_ASSURANCE_CLAIMS = (
    "dataset_provenance_verified",
    "prediction_completeness_verified",
    "economic_accounting_verified",
    "semantic_definitions_verified",
    "chronological_validation_verified",
    "regime_provenance_verified",
    "cross_group_selection_reviewed",
    "runtime_attestation_verified",
)


class ResearchAcceptanceError(ValueError):
    """Invalid final research evaluation."""


class ResearchAcceptanceIntegrityError(
    ResearchAcceptanceError
):
    """Research identity or integrity mismatch."""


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


def _hash(
    value: Any,
    name: str,
) -> str:

    if (
        type(value) is not str

        or re.fullmatch(
            r"[0-9a-f]{64}",
            value,
        ) is None
    ):
        raise ResearchAcceptanceError(
            f"INVALID_SHA256:{name}"
        )

    return value


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        type(value) is not str

        or not value.strip()

        or value != value.strip()
    ):
        raise ResearchAcceptanceError(
            f"INVALID_TEXT:{name}"
        )

    return value


def _number(
    value: Any,
    name: str,
) -> float:

    if type(value) not in (int, float):

        raise ResearchAcceptanceError(
            f"INVALID_NUMBER:{name}"
        )

    try:

        result = float(value)

    except (
        ValueError,
        TypeError,
        OverflowError,
    ) as exc:

        raise ResearchAcceptanceError(
            f"INVALID_NUMBER:{name}"
        ) from exc

    if not math.isfinite(result):

        raise ResearchAcceptanceError(
            f"NON_FINITE_NUMBER:{name}"
        )

    return result


def _count(
    value: Any,
    name: str,
    *,
    minimum: int = 0,
) -> int:

    if (
        type(value) is not int

        or value < minimum
    ):
        raise ResearchAcceptanceError(
            f"INVALID_COUNT:{name}"
        )

    return value


@dataclass(frozen=True, order=True)
class GroupKey:

    horizon_seconds: int

    cost_scenario_id: str

    def __post_init__(self) -> None:

        if (
            type(self.horizon_seconds) is not int

            or self.horizon_seconds
            not in (60, 300, 900)
        ):
            raise ResearchAcceptanceError(
                "INVALID_GROUP_HORIZON"
            )

        if self.cost_scenario_id not in (
            "BASELINE",
            "CONSERVATIVE",
            "STRESS",
        ):
            raise ResearchAcceptanceError(
                "INVALID_GROUP_COST_SCENARIO"
            )


@dataclass(frozen=True)
class GateResult:

    candidate_id: str

    gate_id: str

    metric: str

    group: GroupKey

    operator: str

    threshold: float

    value: float | None

    observation_count: int

    min_observations: int

    decision: str

    reason: str


@dataclass(frozen=True)
class GroupEvaluation:

    group: GroupKey

    report_sha256: str | None

    status: str

    reason: str


@dataclass(frozen=True)
class AssuranceClaim:

    name: str

    verified: bool

    evidence_sha256: str

    def __post_init__(self) -> None:

        if self.name not in (
            REQUIRED_ASSURANCE_CLAIMS
        ):

            raise ResearchAcceptanceError(
                "UNKNOWN_ASSURANCE_CLAIM"
            )

        if type(self.verified) is not bool:

            raise ResearchAcceptanceError(
                "INVALID_ASSURANCE_FLAG"
            )

        _hash(
            self.evidence_sha256,

            "assurance_evidence",
        )


@dataclass(frozen=True)
class ReviewedResearchAssurance:
    """Independent declaration bound to exact reports.

    A trusted fingerprint authenticates the expected
    declaration under the caller's trust model.

    It does not independently prove its claims.
    """

    protocol_sha256: str

    binding_sha256: str

    approval_sha256: str

    checkpoint_head_sha256: str

    checkpoint_event_count: int

    group_report_sha256s: tuple[
        tuple[GroupKey, str], ...
    ]

    authority_id: str

    reviewed_utc_msc: int

    claims: tuple[AssuranceClaim, ...]

    def __post_init__(self) -> None:

        for name in (
            "protocol_sha256",
            "binding_sha256",
            "approval_sha256",
            "checkpoint_head_sha256",
        ):

            _hash(
                getattr(self, name),

                name,
            )

        _count(
            self.checkpoint_event_count,

            "checkpoint_event_count",

            minimum=1,
        )

        _text(
            self.authority_id,

            "authority_id",
        )

        _count(
            self.reviewed_utc_msc,

            "reviewed_utc_msc",

            minimum=1,
        )

        if self.reviewed_utc_msc >= 10**14:

            raise ResearchAcceptanceError(
                "INVALID_REVIEW_TIMESTAMP"
            )

        if type(self.claims) is not tuple:

            raise ResearchAcceptanceError(
                "ASSURANCE_CLAIMS_MUST_BE_TUPLE"
            )

        names: set[str] = set()

        for claim in self.claims:

            if not isinstance(
                claim,

                AssuranceClaim,
            ):

                raise ResearchAcceptanceError(
                    "INVALID_ASSURANCE_CLAIM"
                )

            if claim.name in names:

                raise ResearchAcceptanceError(
                    "DUPLICATE_ASSURANCE_CLAIM"
                )

            names.add(
                claim.name
            )

        if names != set(
            REQUIRED_ASSURANCE_CLAIMS
        ):

            raise ResearchAcceptanceError(
                "INCOMPLETE_ASSURANCE_CLAIMS"
            )

        if type(
            self.group_report_sha256s
        ) is not tuple:

            raise ResearchAcceptanceError(
                "INVALID_ASSURANCE_GROUP_REPORTS"
            )

        groups: set[GroupKey] = set()

        for group, fingerprint in (
            self.group_report_sha256s
        ):

            if not isinstance(
                group,

                GroupKey,
            ):

                raise ResearchAcceptanceError(
                    "INVALID_ASSURANCE_GROUP"
                )

            if group in groups:

                raise ResearchAcceptanceError(
                    "DUPLICATE_ASSURANCE_GROUP"
                )

            groups.add(group)

            _hash(
                fingerprint,

                "group_report_sha256",
            )

    @property
    def fingerprint_sha256(self) -> str:

        return _sha(
            _canonical({
                "schema": ASSURANCE_SCHEMA,

                "assurance": asdict(self),
            })
        )


@dataclass(frozen=True)
class InferenceReviewBinding:

    group: GroupKey

    review: Any

    expected_review_sha256: str

    def __post_init__(self) -> None:

        _hash(
            self.expected_review_sha256,

            "expected_review_sha256",
        )


@dataclass(frozen=True)
class CandidateAcceptance:

    candidate_id: str

    gate_count: int

    passed_gate_count: int

    rejected_gate_count: int

    insufficient_gate_count: int

    mathematical_decision: str

    research_decision: str

    reasons: tuple[str, ...]

    gate_results: tuple[
        GateResult, ...
    ]

    live_authorized: bool = False


@dataclass(frozen=True)
class ResearchAcceptanceReport:

    experiment_id: str

    protocol_sha256: str

    binding_sha256: str

    approval_sha256: str

    checkpoint_head_sha256: str

    checkpoint_event_count: int

    expected_group_count: int

    recomputed_group_count: int

    required_gates_per_candidate: int

    actual_gates_per_candidate: int

    assurance_status: str

    assurance_sha256: str | None

    groups: tuple[
        GroupEvaluation, ...
    ]

    candidates: tuple[
        CandidateAcceptance, ...
    ]

    passing_candidate_ids: tuple[
        str, ...
    ]

    overall_decision: str

    report_sha256: str

    selected_candidate_id: None = None

    automatic_promotion_allowed: bool = False

    live_authorized: bool = False


def evaluate_gate(
    gate: Any,
    *,
    candidate_id: str,
    value: float | None,
    observation_count: int,
    unavailable_reason: str = "METRIC_UNAVAILABLE",
) -> GateResult:
    """Evaluate one frozen metric gate.

    Insufficient samples never become a false pass
    or an unsupported statistical rejection.
    """

    _text(
        candidate_id,

        "candidate_id",
    )

    _text(
        gate.gate_id,

        "gate_id",
    )

    metric = gate.metric

    if metric not in METRIC_BOUNDS:

        raise ResearchAcceptanceError(
            "UNKNOWN_GATE_METRIC"
        )

    expected_operator = (
        "LE"
        if metric == "pbo"
        else "GE"
    )

    if gate.operator != expected_operator:

        raise ResearchAcceptanceError(
            "INVALID_GATE_OPERATOR"
        )

    threshold = _number(
        gate.threshold,

        "gate_threshold",
    )

    minimum = _count(
        gate.min_observations,

        "min_observations",

        minimum=1,
    )

    count = _count(
        observation_count,

        "observation_count",
    )

    bounds = METRIC_BOUNDS[
        metric
    ]

    if bounds is not None:

        low, high = bounds

        if not low <= threshold <= high:

            raise ResearchAcceptanceError(
                "GATE_THRESHOLD_OUTSIDE_RANGE"
            )

    actual: float | None = None

    if value is not None:

        actual = _number(
            value,

            "metric_value",
        )

        if bounds is not None:

            low, high = bounds

            if not low <= actual <= high:

                raise ResearchAcceptanceError(
                    "METRIC_VALUE_OUTSIDE_RANGE"
                )

    if actual is None:

        decision = INSUFFICIENT

        reason = _text(
            unavailable_reason,

            "unavailable_reason",
        )

    elif count < minimum:

        decision = INSUFFICIENT

        reason = "INSUFFICIENT_OBSERVATIONS"

    else:

        passed = (
            actual <= threshold

            if gate.operator == "LE"

            else actual >= threshold
        )

        decision = (
            PASS if passed
            else REJECT
        )

        reason = (
            "THRESHOLD_SATISFIED"

            if passed

            else "THRESHOLD_NOT_SATISFIED"
        )

    return GateResult(
        candidate_id=candidate_id,

        gate_id=gate.gate_id,

        metric=metric,

        group=GroupKey(
            gate.horizon_seconds,

            gate.cost_scenario_id,
        ),

        operator=gate.operator,

        threshold=threshold,

        value=actual,

        observation_count=count,

        min_observations=minimum,

        decision=decision,

        reason=reason,
    )


def _metric_evidence(
    gate: Any,
    candidate: Any,
    report: Any,
) -> tuple[
    float | None,
    int,
    str,
]:

    metric = gate.metric

    if metric == "pearson_ic":

        return (
            candidate.pearson_ic,

            candidate.ic_sample_count,

            candidate.ic_status,
        )

    if metric == "rank_ic":

        return (
            candidate.rank_ic,

            candidate.ic_sample_count,

            candidate.ic_status,
        )

    if metric == "psr":

        return (
            candidate.psr,

            candidate.return_period_count,

            candidate.psr_status,
        )

    if metric == "dsr":

        return (
            candidate.dsr,

            candidate.return_period_count,

            candidate.dsr_status,
        )

    if metric == "pbo":

        return (
            report.pbo,

            report.return_period_count,

            report.pbo_status,
        )

    if metric == "outcome_coverage":

        return (
            candidate.outcome_coverage,

            candidate.prediction_count,

            "COVERAGE_UNAVAILABLE",
        )

    if metric == "net_mean_return":

        return (
            candidate.mean_excess_return,

            candidate.return_period_count,

            "RETURN_UNAVAILABLE",
        )

    raise ResearchAcceptanceError(
        "UNKNOWN_GATE_METRIC"
    )


def _validate_group_report(
    report: Any,
    *,
    group: GroupKey,
    configuration: Any,
    checkpoint: Any,
    ledger_report: Any,
) -> None:

    if (
        report.protocol_sha256
        != configuration.protocol_sha256

        or report.binding_sha256
        != configuration.binding_sha256

        or report.experiment_id
        != configuration.experiment_id

        or report.checkpoint_head_sha256
        != checkpoint.head_sha256

        or report.checkpoint_event_count
        != checkpoint.event_count
    ):

        raise ResearchAcceptanceIntegrityError(
            "GROUP_REPORT_IDENTITY_MISMATCH"
        )

    if (
        report.group.horizon_seconds
        != group.horizon_seconds

        or report.group.cost_scenario_id
        != group.cost_scenario_id
    ):

        raise ResearchAcceptanceIntegrityError(
            "GROUP_REPORT_SCOPE_MISMATCH"
        )

    if report.live_authorized is not False:

        raise ResearchAcceptanceIntegrityError(
            "UNEXPECTED_LIVE_AUTHORIZATION"
        )

    _hash(
        report.report_sha256,

        "group_report_sha256",
    )

    actual_ids = tuple(
        candidate.candidate_id

        for candidate in report.candidates
    )

    if (
        actual_ids != configuration.candidate_ids

        or report.candidate_count != len(actual_ids)
    ):

        raise ResearchAcceptanceIntegrityError(
            "GROUP_CANDIDATE_UNIVERSE_MISMATCH"
        )

    count = _count(
        report.return_period_count,

        "return_period_count",

        minimum=1,
    )

    records = {
        (
            record.scope.candidate_id,

            record.scope.horizon_seconds,

            record.scope.cost_scenario_id,
        ): record

        for record in ledger_report.records
    }

    for candidate in report.candidates:

        if candidate.live_authorized is not False:

            raise ResearchAcceptanceIntegrityError(
                "UNEXPECTED_CANDIDATE_LIVE_AUTHORIZATION"
            )

        record = records.get((
            candidate.candidate_id,

            group.horizon_seconds,

            group.cost_scenario_id,
        ))

        if (
            record is None

            or record.status != "COMPLETED"

            or record.evidence_sha256
            != candidate.evidence_sha256
        ):

            raise ResearchAcceptanceIntegrityError(
                "CANDIDATE_LEDGER_EVIDENCE_MISMATCH"
            )

        if candidate.return_period_count != count:

            raise ResearchAcceptanceIntegrityError(
                "GROUP_RETURN_COUNT_MISMATCH"
            )

        total = _count(
            candidate.prediction_count,

            "prediction_count",

            minimum=1,
        )

        matured = _count(
            candidate.matured_count,

            "matured_count",
        )

        missing_entry = _count(
            candidate.missing_entry_count,

            "missing_entry_count",
        )

        missing_exit = _count(
            candidate.missing_exit_count,

            "missing_exit_count",
        )

        if (
            matured

            + missing_entry

            + missing_exit

            != total
        ):

            raise ResearchAcceptanceIntegrityError(
                "PREDICTION_ACCOUNTING_MISMATCH"
            )

        if not math.isclose(
            candidate.outcome_coverage,

            matured / total,

            rel_tol=1e-12,

            abs_tol=1e-15,
        ):

            raise ResearchAcceptanceIntegrityError(
                "OUTCOME_COVERAGE_MISMATCH"
            )

        if not (
            0 <= candidate.ic_sample_count
            <= matured
        ):

            raise ResearchAcceptanceIntegrityError(
                "IC_SAMPLE_ACCOUNTING_MISMATCH"
            )

        if (
            report.reviewed_assumptions_sha256
            is None

            and (
                candidate.psr is not None

                or candidate.dsr is not None
            )
        ):

            raise ResearchAcceptanceIntegrityError(
                "UNREVIEWED_INFERENCE_METRIC"
            )


def _verify_assurance(
    assurance: ReviewedResearchAssurance | None,
    *,
    expected_assurance_sha256: str | None,
    configuration: Any,
    checkpoint: Any,
    reports: Mapping[GroupKey, Any],
    ledger_report: Any,
) -> tuple[
    str,
    str | None,
]:

    if assurance is None:

        if expected_assurance_sha256 is not None:

            raise ResearchAcceptanceError(
                "MISSING_RESEARCH_ASSURANCE"
            )

        return (
            "ASSURANCE_UNAVAILABLE",

            None,
        )

    expected = _hash(
        expected_assurance_sha256,

        "trusted_assurance",
    )

    actual = assurance.fingerprint_sha256

    if expected != actual:

        raise ResearchAcceptanceIntegrityError(
            "ASSURANCE_FINGERPRINT_MISMATCH"
        )

    if (
        assurance.protocol_sha256
        != configuration.protocol_sha256

        or assurance.binding_sha256
        != configuration.binding_sha256

        or assurance.approval_sha256
        != checkpoint.approval_sha256

        or assurance.checkpoint_head_sha256
        != checkpoint.head_sha256

        or assurance.checkpoint_event_count
        != checkpoint.event_count
    ):

        raise ResearchAcceptanceIntegrityError(
            "ASSURANCE_IDENTITY_MISMATCH"
        )

    expected_reports = tuple(
        sorted(
            (
                group,

                report.report_sha256,
            )

            for group, report in reports.items()
        )
    )

    if (
        assurance.group_report_sha256s
        != expected_reports
    ):

        raise ResearchAcceptanceIntegrityError(
            "ASSURANCE_REPORT_UNIVERSE_MISMATCH"
        )

    latest_completion = max(
        (
            record.finished_utc_msc

            for record in ledger_report.records

            if record.finished_utc_msc is not None
        ),

        default=0,
    )

    latest_cutoff = max(
        (
            report.as_of_utc_msc

            for report in reports.values()
        ),

        default=0,
    )

    if assurance.reviewed_utc_msc < max(
        latest_completion,

        latest_cutoff,
    ):

        raise ResearchAcceptanceIntegrityError(
            "ASSURANCE_PRECEDES_RESEARCH_EVIDENCE"
        )

    if len(reports) != 9:

        return (
            "ASSURANCE_INCOMPLETE_GROUPS",

            actual,
        )

    if not all(
        claim.verified

        for claim in assurance.claims
    ):

        return (
            "ASSURANCE_CLAIMS_UNSATISFIED",

            actual,
        )

    return (
        "REVIEWED_ASSURANCE_DECLARATION",

        actual,
    )


def _candidate_decision(
    candidate_id: str,
    gates: tuple[GateResult, ...],
    *,
    assurance_status: str,
) -> CandidateAcceptance:

    passed = sum(
        gate.decision == PASS

        for gate in gates
    )

    rejected = sum(
        gate.decision == REJECT

        for gate in gates
    )

    insufficient = sum(
        gate.decision == INSUFFICIENT

        for gate in gates
    )

    reasons: list[str] = []

    if rejected:

        mathematical = REJECT

        reasons.append(
            "ONE_OR_MORE_GATES_REJECTED"
        )

    elif insufficient or not gates:

        mathematical = INSUFFICIENT

        reasons.append(
            "INSUFFICIENT_GATE_EVIDENCE"
        )

    else:

        mathematical = PASS

    if (
        assurance_status
        != "REVIEWED_ASSURANCE_DECLARATION"
    ):

        reasons.append(
            assurance_status
        )

        research = (
            REJECT
            if mathematical == REJECT
            else INSUFFICIENT
        )

    else:

        research = mathematical

    return CandidateAcceptance(
        candidate_id=candidate_id,

        gate_count=len(gates),

        passed_gate_count=passed,

        rejected_gate_count=rejected,

        insufficient_gate_count=insufficient,

        mathematical_decision=mathematical,

        research_decision=research,

        reasons=tuple(reasons),

        gate_results=gates,
    )


class ResearchAcceptanceEngine:
    """Final development research evaluation."""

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

            raise ResearchAcceptanceIntegrityError(
                "BOUND_CONFIGURATION_MISMATCH"
            )

        if (
            ledger.protocol_sha256
            != expected_protocol_sha256
        ):

            raise ResearchAcceptanceIntegrityError(
                "LEDGER_PROTOCOL_MISMATCH"
            )

        self._protocol_payload = (
            protocol_payload
        )

        self._protocol_sha256 = (
            expected_protocol_sha256
        )

        self._configuration = verified

        self._ledger = ledger

        self._recompute = (
            recompute_module.StatisticalRecomputationEngine(
                protocol_payload=protocol_payload,

                expected_protocol_sha256=(
                    expected_protocol_sha256
                ),

                configuration=verified,

                ledger=ledger,
            )
        )

    def evaluate(
        self,
        *,
        checkpoint: Any,
        inference_reviews: Sequence[
            InferenceReviewBinding
        ] = (),
        assurance: (
            ReviewedResearchAssurance | None
        ) = None,
        expected_assurance_sha256: (
            str | None
        ) = None,
    ) -> ResearchAcceptanceReport:

        configuration = (
            binding_module.bind_research_configuration(
                self._protocol_payload,

                expected_protocol_sha256=(
                    self._protocol_sha256
                ),
            )
        )

        if configuration != self._configuration:

            raise ResearchAcceptanceIntegrityError(
                "BOUND_CONFIGURATION_CHANGED"
            )

        ledger_report = self._ledger.inspect(
            checkpoint
        )

        groups = tuple(
            GroupKey(
                horizon,

                scenario,
            )

            for horizon in (60, 300, 900)

            for scenario in (
                "BASELINE",
                "CONSERVATIVE",
                "STRESS",
            )
        )

        review_map: dict[
            GroupKey,
            InferenceReviewBinding,
        ] = {}

        for binding in inference_reviews:

            if binding.group not in groups:

                raise ResearchAcceptanceError(
                    "UNDECLARED_INFERENCE_REVIEW_GROUP"
                )

            if binding.group in review_map:

                raise ResearchAcceptanceError(
                    "DUPLICATE_GROUP_INFERENCE_REVIEW"
                )

            review_map[
                binding.group
            ] = binding

        reports: dict[
            GroupKey,
            Any,
        ] = {}

        group_results: list[
            GroupEvaluation
        ] = []

        for group in groups:

            review_binding = review_map.get(
                group
            )

            review = (
                review_binding.review

                if review_binding is not None

                else None
            )

            review_hash = (
                review_binding.expected_review_sha256

                if review_binding is not None

                else None
            )

            try:

                report = (
                    self._recompute.evaluate_group(
                        recompute_module.StatisticalGroup(
                            group.horizon_seconds,

                            group.cost_scenario_id,
                        ),

                        checkpoint=checkpoint,

                        inference_review=review,

                        expected_review_sha256=review_hash,
                    )
                )

            except (
                recompute_module
                .IncompleteResearchUniverseError
            ) as exc:

                group_results.append(
                    GroupEvaluation(
                        group=group,

                        report_sha256=None,

                        status=INSUFFICIENT,

                        reason=str(exc),
                    )
                )

                continue

            # Integrity and contract errors propagate.
            # They are never hidden as missing evidence.

            _validate_group_report(
                report,

                group=group,

                configuration=configuration,

                checkpoint=checkpoint,

                ledger_report=ledger_report,
            )

            reports[group] = report

            group_results.append(
                GroupEvaluation(
                    group=group,

                    report_sha256=(
                        report.report_sha256
                    ),

                    status="RECOMPUTED",

                    reason="GROUP_EVIDENCE_AVAILABLE",
                )
            )

        assurance_status, assurance_hash = (
            _verify_assurance(
                assurance,

                expected_assurance_sha256=(
                    expected_assurance_sha256
                ),

                configuration=configuration,

                checkpoint=checkpoint,

                reports=reports,

                ledger_report=ledger_report,
            )
        )

        candidate_results: list[
            CandidateAcceptance
        ] = []

        for candidate_id in (
            configuration.candidate_ids
        ):

            evaluated_gates: list[
                GateResult
            ] = []

            for gate in (
                configuration.acceptance_gates
            ):

                group = GroupKey(
                    gate.horizon_seconds,

                    gate.cost_scenario_id,
                )

                report = reports.get(
                    group
                )

                if report is None:

                    result = evaluate_gate(
                        gate,

                        candidate_id=candidate_id,

                        value=None,

                        observation_count=0,

                        unavailable_reason=(
                            "GROUP_EVIDENCE_INCOMPLETE"
                        ),
                    )

                else:

                    candidate = next(
                        candidate

                        for candidate
                        in report.candidates

                        if candidate.candidate_id
                        == candidate_id
                    )

                    value, count, reason = (
                        _metric_evidence(
                            gate,

                            candidate,

                            report,
                        )
                    )

                    result = evaluate_gate(
                        gate,

                        candidate_id=candidate_id,

                        value=value,

                        observation_count=count,

                        unavailable_reason=reason,
                    )

                evaluated_gates.append(
                    result
                )

            if len(evaluated_gates) != (
                configuration.actual_gate_count
            ):

                raise ResearchAcceptanceIntegrityError(
                    "INCOMPLETE_CANDIDATE_GATE_ACCOUNTING"
                )

            candidate_results.append(
                _candidate_decision(
                    candidate_id,

                    tuple(evaluated_gates),

                    assurance_status=(
                        assurance_status
                    ),
                )
            )

        candidates = tuple(
            candidate_results
        )

        passing = tuple(
            candidate.candidate_id

            for candidate in candidates

            if candidate.research_decision
            == PASS
        )

        # This summarizes the declared candidate
        # universe; it does not select a winner.

        if all(
            candidate.research_decision
            == PASS

            for candidate in candidates
        ):

            overall = PASS

        elif all(
            candidate.research_decision
            == REJECT

            for candidate in candidates
        ):

            overall = REJECT

        else:

            overall = INSUFFICIENT

        # Ensure the same independently pinned
        # checkpoint is still current.

        self._ledger.inspect(
            checkpoint
        )

        identity = {
            "schema": SCHEMA,

            "experiment_id": (
                configuration.experiment_id
            ),

            "protocol_sha256": (
                configuration.protocol_sha256
            ),

            "binding_sha256": (
                configuration.binding_sha256
            ),

            "checkpoint": asdict(
                checkpoint
            ),

            "expected_group_count": len(groups),

            "recomputed_group_count": len(reports),

            "required_gates_per_candidate": (
                configuration.required_gate_count
            ),

            "actual_gates_per_candidate": (
                configuration.actual_gate_count
            ),

            "assurance_status": assurance_status,

            "assurance_sha256": assurance_hash,

            "groups": [
                asdict(group)

                for group in group_results
            ],

            "candidates": [
                asdict(candidate)

                for candidate in candidates
            ],

            "passing_candidate_ids": passing,

            "overall_decision": overall,

            "selected_candidate_id": None,

            "automatic_promotion_allowed": False,

            "live_authorized": False,
        }

        return ResearchAcceptanceReport(
            experiment_id=(
                configuration.experiment_id
            ),

            protocol_sha256=(
                configuration.protocol_sha256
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

            expected_group_count=len(groups),

            recomputed_group_count=len(reports),

            required_gates_per_candidate=(
                configuration.required_gate_count
            ),

            actual_gates_per_candidate=(
                configuration.actual_gate_count
            ),

            assurance_status=assurance_status,

            assurance_sha256=assurance_hash,

            groups=tuple(group_results),

            candidates=candidates,

            passing_candidate_ids=passing,

            overall_decision=overall,

            report_sha256=_sha(
                _canonical(identity)
            ),
        )
