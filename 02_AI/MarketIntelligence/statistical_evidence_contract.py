
"""
PulseViper Quantum Brain — Phase E.1-F.3-B.1.

Strict statistical evidence contract.

Validates:
- Trusted protocol and bound policy identity.
- Candidate, horizon and cost scenario identity.
- Dataset and broker identity.
- Prediction and outcome causality.
- Complete fixed-period excess-return series.
- Evaluation interval coverage.
- Canonical evidence serialization.
- Persistent trial ledger evidence binding.

No model fitting, protected data access, broker
connection, trading or research acceptance.

Evidence integrity does not establish economic truth.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math

from dataclasses import dataclass
from typing import Any, Mapping


protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

binding_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.research_policy_binding"
)

ic_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.information_coefficient"
)

sharpe_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.sharpe_research_statistics"
)

ledger_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.persistent_research_trial_ledger"
)


SCHEMA = "PV_QB_STATISTICAL_EVIDENCE_V1"

RETURN_UNIT = "EXCESS_RETURN_DECIMAL"

MAX_EVIDENCE_BYTES = 2_000_000

ALLOWED_OUTCOME_STATES = (
    "MATURED",
    "MISSING_ENTRY",
    "MISSING_EXIT",
)

ALLOWED_REGIMES = frozenset(
    ["UNKNOWN"]

    + [
        f"{trend}_{volatility}_VOL"

        for trend in (
            "BULLISH",
            "BEARISH",
            "RANGE",
        )

        for volatility in (
            "LOW",
            "NORMAL",
            "HIGH",
        )
    ]
)


class StatisticalEvidenceError(ValueError):
    """Invalid or inconsistent statistical evidence."""


class StatisticalEvidenceIntegrityError(
    StatisticalEvidenceError
):
    """Evidence identity or fingerprint mismatch."""


def _sha(payload: bytes) -> str:

    return hashlib.sha256(
        payload
    ).hexdigest()


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        type(value) is not str
        or not value.strip()
        or value != value.strip()
    ):
        raise StatisticalEvidenceError(
            f"INVALID_TEXT:{name}"
        )

    return value


def _timestamp(
    value: Any,
    name: str,
) -> int:

    if (
        type(value) is not int
        or not 0 < value < 10**14
    ):
        raise StatisticalEvidenceError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return value


def _positive_integer(
    value: Any,
    name: str,
) -> int:

    if type(value) is not int or value <= 0:

        raise StatisticalEvidenceError(
            f"INVALID_INTEGER:{name}"
        )

    return value


def _number(
    value: Any,
    name: str,
) -> float:

    if type(value) not in (int, float):

        raise StatisticalEvidenceError(
            f"INVALID_NUMBER:{name}"
        )

    try:

        result = float(value)

    except (TypeError, ValueError, OverflowError) as exc:

        raise StatisticalEvidenceError(
            f"INVALID_NUMBER:{name}"
        ) from exc

    if not math.isfinite(result):

        raise StatisticalEvidenceError(
            f"NON_FINITE_NUMBER:{name}"
        )

    return result


def _object(
    value: Any,
    fields: set[str],
    name: str,
) -> dict[str, Any]:

    if (
        not isinstance(value, dict)
        or set(value) != fields
    ):
        raise StatisticalEvidenceError(
            f"INVALID_OBJECT_FIELDS:{name}"
        )

    return value


def _array(
    value: Any,
    name: str,
) -> list[Any]:

    if (
        not isinstance(value, list)
        or not value
    ):
        raise StatisticalEvidenceError(
            f"INVALID_ARRAY:{name}"
        )

    return value


def _canonical(
    document: Mapping[str, Any],
) -> bytes:

    payload: bytes = (
        protocol_module.canonical_json_bytes(
            document
        )
    )

    if len(payload) > MAX_EVIDENCE_BYTES:

        raise StatisticalEvidenceError(
            "EVIDENCE_SIZE_LIMIT_EXCEEDED"
        )

    return payload


def _decode(
    payload: bytes,
) -> dict[str, Any]:

    if type(payload) is not bytes:

        raise StatisticalEvidenceError(
            "EVIDENCE_MUST_BE_BYTES"
        )

    if (
        not payload
        or len(payload) > MAX_EVIDENCE_BYTES
    ):
        raise StatisticalEvidenceError(
            "INVALID_EVIDENCE_SIZE"
        )

    try:

        document = json.loads(
            payload.decode("ascii")
        )

    except (
        ValueError,
        UnicodeDecodeError,
        RecursionError,
    ) as exc:

        raise StatisticalEvidenceError(
            "INVALID_EVIDENCE_JSON"
        ) from exc

    if not isinstance(document, dict):

        raise StatisticalEvidenceError(
            "EVIDENCE_MUST_BE_OBJECT"
        )

    # This also rejects duplicate JSON keys:
    # their decoded representation cannot serialize
    # back to the original duplicated byte content.

    if _canonical(document) != payload:

        raise StatisticalEvidenceIntegrityError(
            "NON_CANONICAL_EVIDENCE"
        )

    return document


@dataclass(frozen=True, order=True)
class EvidenceScope:

    candidate_id: str

    horizon_seconds: int

    cost_scenario_id: str

    def __post_init__(self) -> None:

        _text(
            self.candidate_id,
            "candidate_id",
        )

        if (
            type(self.horizon_seconds) is not int
            or self.horizon_seconds not in (60, 300, 900)
        ):
            raise StatisticalEvidenceError(
                "UNSUPPORTED_EVIDENCE_HORIZON"
            )

        if self.cost_scenario_id not in (
            "BASELINE",
            "CONSERVATIVE",
            "STRESS",
        ):
            raise StatisticalEvidenceError(
                "UNSUPPORTED_COST_SCENARIO"
            )


@dataclass(frozen=True)
class VerifiedStatisticalEvidence:

    scope: EvidenceScope

    experiment_id: str

    protocol_sha256: str

    binding_sha256: str

    dataset_id: str

    broker_context_id: str

    evidence_sha256: str

    canonical_bytes: bytes

    evaluation_start_utc_msc: int

    evaluation_end_utc_msc: int

    as_of_utc_msc: int

    sampling_period_seconds: int

    prediction_count: int

    matured_count: int

    missing_entry_count: int

    missing_exit_count: int

    return_period_count: int

    outcome_coverage: float

    status: str = "STRUCTURAL_EVIDENCE_VERIFIED"

    live_authorized: bool = False

    def to_document(
        self,
    ) -> dict[str, Any]:

        return _decode(
            self.canonical_bytes
        )


ROOT_FIELDS = {
    "schema",
    "experiment_id",
    "protocol_sha256",
    "binding_sha256",
    "dataset_id",
    "dataset_sha256",
    "broker_context_id",
    "broker_specification_sha256",
    "candidate_id",
    "candidate_configuration_sha256",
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
    "predictions",
    "returns",
    "live_authorized",
}


PREDICTION_FIELDS = {
    "observation_id",
    "feature_available_utc_msc",
    "prediction_available_utc_msc",
    "score",
    "status",
    "entry_utc_msc",
    "label_end_utc_msc",
    "outcome_available_utc_msc",
    "outcome",
    "regime_state",
    "regime_available_utc_msc",
}


RETURN_FIELDS = {
    "observation_id",
    "period_start_utc_msc",
    "period_end_utc_msc",
    "available_utc_msc",
    "excess_return",
    "evidence_id",
}


def _check_identity(
    document: dict[str, Any],
    expected: Mapping[str, Any],
) -> None:

    for name, value in expected.items():

        if (
            type(document[name]) is not type(value)
            or document[name] != value
        ):
            raise StatisticalEvidenceIntegrityError(
                f"EVIDENCE_IDENTITY_MISMATCH:{name}"
            )


def _ic_context(
    document: dict[str, Any],
) -> Any:

    return ic_module.ICResearchContext(
        experiment_id=document["experiment_id"],

        dataset_id=document["dataset_id"],

        model_id=document["candidate_id"],

        broker_context_id=document[
            "broker_context_id"
        ],

        score_definition_id=document[
            "score_definition_id"
        ],

        outcome_definition_id=document[
            "outcome_definition_id"
        ],

        horizon_seconds=document["horizon_seconds"],
    )


def _return_context(
    document: dict[str, Any],
) -> Any:

    return sharpe_module.SharpeResearchContext(
        experiment_id=document["experiment_id"],

        dataset_id=document["dataset_id"],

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

        return_unit=document["return_unit"],
    )


def _validate_predictions(
    document: dict[str, Any],
) -> tuple[int, int, int, int]:

    predictions = _array(
        document["predictions"],
        "predictions",
    )

    context = _ic_context(
        document
    )

    start = document[
        "evaluation_start_utc_msc"
    ]

    end = document[
        "evaluation_end_utc_msc"
    ]

    as_of = document[
        "as_of_utc_msc"
    ]

    seen_ids: set[str] = set()

    previous_prediction = 0

    counts = {
        state: 0

        for state in ALLOWED_OUTCOME_STATES
    }

    for raw in predictions:

        row = _object(
            raw,
            PREDICTION_FIELDS,
            "prediction",
        )

        observation_id = _text(
            row["observation_id"],
            "prediction_observation_id",
        )

        if observation_id in seen_ids:

            raise StatisticalEvidenceError(
                "DUPLICATE_PREDICTION_ID"
            )

        seen_ids.add(
            observation_id
        )

        decision = _timestamp(
            row["prediction_available_utc_msc"],
            "prediction_available",
        )

        if not start <= decision < end:

            raise StatisticalEvidenceError(
                "PREDICTION_OUTSIDE_EVALUATION"
            )

        if decision <= previous_prediction:

            raise StatisticalEvidenceError(
                "PREDICTIONS_NOT_STRICTLY_ORDERED"
            )

        previous_prediction = decision

        if row["status"] not in ALLOWED_OUTCOME_STATES:

            raise StatisticalEvidenceError(
                "UNRESOLVED_OR_INVALID_OUTCOME"
            )

        resolved = _timestamp(
            row["outcome_available_utc_msc"],
            "outcome_available",
        )

        if resolved >= as_of:

            raise StatisticalEvidenceError(
                "OUTCOME_NOT_AVAILABLE_AT_CUTOFF"
            )

        if row["label_end_utc_msc"] is not None:

            label_end = _timestamp(
                row["label_end_utc_msc"],
                "label_end",
            )

            if label_end > end:

                raise StatisticalEvidenceError(
                    "LABEL_END_OUTSIDE_EVALUATION"
                )

        regime = row["regime_state"]

        if regime not in ALLOWED_REGIMES:

            raise StatisticalEvidenceError(
                "INVALID_REGIME_STATE"
            )

        regime_available = (
            row["regime_available_utc_msc"]
        )

        if regime_available is None:

            if regime != "UNKNOWN":

                raise StatisticalEvidenceError(
                    "REGIME_AVAILABILITY_REQUIRED"
                )

        else:

            regime_time = _timestamp(
                regime_available,
                "regime_available",
            )

            if regime_time > decision:

                raise StatisticalEvidenceError(
                    "FUTURE_REGIME_EVIDENCE"
                )

        _number(
            row["score"],
            "prediction_score",
        )

        if row["outcome"] is not None:

            _number(
                row["outcome"],
                "prediction_outcome",
            )

        # Reuse existing observation-level causal
        # validators rather than implementing a
        # competing IC observation contract.

        try:

            ic_module.ICObservation(
                observation_id=observation_id,

                context=context,

                feature_available_utc_msc=(
                    row["feature_available_utc_msc"]
                ),

                prediction_available_utc_msc=decision,

                score=row["score"],

                status=row["status"],

                entry_utc_msc=row["entry_utc_msc"],

                label_end_utc_msc=(
                    row["label_end_utc_msc"]
                ),

                outcome_available_utc_msc=resolved,

                outcome=row["outcome"],
            )

        except (ValueError, TypeError) as exc:

            raise StatisticalEvidenceError(
                f"IC_OBSERVATION_REJECTED:{exc}"
            ) from exc

        counts[row["status"]] += 1

    return (
        len(predictions),

        counts["MATURED"],

        counts["MISSING_ENTRY"],

        counts["MISSING_EXIT"],
    )


def _validate_returns(
    document: dict[str, Any],
) -> int:

    returns = _array(
        document["returns"],
        "returns",
    )

    context = _return_context(
        document
    )

    start = document[
        "evaluation_start_utc_msc"
    ]

    end = document[
        "evaluation_end_utc_msc"
    ]

    as_of = document[
        "as_of_utc_msc"
    ]

    period = (
        document["sampling_period_seconds"] * 1000
    )

    if (end - start) % period != 0:

        raise StatisticalEvidenceError(
            "UNALIGNED_RETURN_INTERVAL"
        )

    expected_count = (
        (end - start) // period
    )

    if len(returns) != expected_count:

        raise StatisticalEvidenceError(
            "INCOMPLETE_RETURN_PERIOD_COVERAGE"
        )

    seen_ids: set[str] = set()

    for index, raw in enumerate(returns):

        row = _object(
            raw,
            RETURN_FIELDS,
            "return",
        )

        observation_id = _text(
            row["observation_id"],
            "return_observation_id",
        )

        if observation_id in seen_ids:

            raise StatisticalEvidenceError(
                "DUPLICATE_RETURN_ID"
            )

        seen_ids.add(
            observation_id
        )

        period_start = _timestamp(
            row["period_start_utc_msc"],
            "period_start",
        )

        period_end = _timestamp(
            row["period_end_utc_msc"],
            "period_end",
        )

        available = _timestamp(
            row["available_utc_msc"],
            "return_available",
        )

        expected_start = start + index * period

        if (
            period_start != expected_start
            or period_end != expected_start + period
        ):
            raise StatisticalEvidenceError(
                "RETURN_PERIOD_GAP_OR_OVERLAP"
            )

        if available >= as_of:

            raise StatisticalEvidenceError(
                "RETURN_NOT_AVAILABLE_AT_CUTOFF"
            )

        _number(
            row["excess_return"],
            "excess_return",
        )

        _text(
            row["evidence_id"],
            "return_evidence_id",
        )

        try:

            sharpe_module.ReturnObservation(
                observation_id=observation_id,

                context=context,

                strategy_id=document["candidate_id"],

                period_start_utc_msc=period_start,

                period_end_utc_msc=period_end,

                available_utc_msc=available,

                excess_return=row["excess_return"],

                evidence_id=row["evidence_id"],
            )

        except (ValueError, TypeError) as exc:

            raise StatisticalEvidenceError(
                f"RETURN_OBSERVATION_REJECTED:{exc}"
            ) from exc

    return len(returns)


def encode_statistical_evidence(
    document: Mapping[str, Any],
) -> bytes:
    """Encode evidence without claiming verification."""

    return _canonical(
        document
    )


def verify_statistical_evidence(
    payload: bytes,
    *,
    protocol_payload: bytes,
    expected_protocol_sha256: str,
    configuration: Any,
    scope: EvidenceScope,
) -> VerifiedStatisticalEvidence:

    verified_configuration = (
        binding_module.bind_research_configuration(
            protocol_payload,

            expected_protocol_sha256=(
                expected_protocol_sha256
            ),
        )
    )

    if configuration != verified_configuration:

        raise StatisticalEvidenceIntegrityError(
            "BOUND_CONFIGURATION_MISMATCH"
        )

    frozen = (
        protocol_module.verify_frozen_protocol(
            protocol_payload,

            expected_sha256=(
                expected_protocol_sha256
            ),
        )
    )

    protocol_document = frozen.to_document()

    document = _object(
        _decode(payload),

        ROOT_FIELDS,

        "statistical_evidence",
    )

    declared_scope = (
        binding_module.EvaluationScope(
            candidate_id=scope.candidate_id,

            horizon_seconds=scope.horizon_seconds,

            cost_scenario_id=scope.cost_scenario_id,
        )
    )

    if declared_scope not in configuration.evaluation_scopes:

        raise StatisticalEvidenceError(
            "UNDECLARED_EVIDENCE_SCOPE"
        )

    candidate = next(
        candidate

        for candidate

        in protocol_document["candidates"]

        if candidate["candidate_id"] == (
            scope.candidate_id
        )
    )

    broker = protocol_document["broker"]

    scenario = next(
        scenario

        for scenario

        in broker["cost_scenarios"]

        if scenario["scenario_id"] == (
            scope.cost_scenario_id
        )
    )

    dataset = protocol_document["dataset"]

    _check_identity(
        document,

        {
            "schema": SCHEMA,

            "experiment_id": frozen.experiment_id,

            "protocol_sha256": (
                frozen.fingerprint_sha256
            ),

            "binding_sha256": (
                configuration.binding_sha256
            ),

            "dataset_id": dataset["dataset_id"],

            "dataset_sha256": (
                dataset["snapshot_sha256"]
            ),

            "broker_context_id": (
                broker["broker_context_id"]
            ),

            "broker_specification_sha256": (
                broker["specification_sha256"]
            ),

            "candidate_id": scope.candidate_id,

            "candidate_configuration_sha256": (
                candidate["configuration_sha256"]
            ),

            "horizon_seconds": scope.horizon_seconds,

            "cost_scenario_id": scope.cost_scenario_id,

            "cost_definition_sha256": (
                scenario["definition_sha256"]
            ),

            "evaluation_start_utc_msc": (
                dataset["evaluation_start_utc_msc"]
            ),

            "evaluation_end_utc_msc": (
                dataset["evaluation_end_utc_msc"]
            ),

            "return_unit": RETURN_UNIT,

            "live_authorized": False,
        },
    )

    start = _timestamp(
        document["evaluation_start_utc_msc"],
        "evaluation_start",
    )

    end = _timestamp(
        document["evaluation_end_utc_msc"],
        "evaluation_end",
    )

    as_of = _timestamp(
        document["as_of_utc_msc"],
        "as_of",
    )

    if not start < end < as_of:

        raise StatisticalEvidenceError(
            "INVALID_EVIDENCE_INTERVAL"
        )

    sampling_period = _positive_integer(
        document["sampling_period_seconds"],
        "sampling_period_seconds",
    )

    for name in (
        "score_definition_id",
        "outcome_definition_id",
        "return_definition_id",
    ):

        _text(
            document[name],
            name,
        )

    total, matured, missing_entry, missing_exit = (
        _validate_predictions(document)
    )

    return_count = _validate_returns(
        document
    )

    return VerifiedStatisticalEvidence(
        scope=scope,

        experiment_id=frozen.experiment_id,

        protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        binding_sha256=(
            configuration.binding_sha256
        ),

        dataset_id=dataset["dataset_id"],

        broker_context_id=(
            broker["broker_context_id"]
        ),

        evidence_sha256=_sha(payload),

        canonical_bytes=payload,

        evaluation_start_utc_msc=start,

        evaluation_end_utc_msc=end,

        as_of_utc_msc=as_of,

        sampling_period_seconds=sampling_period,

        prediction_count=total,

        matured_count=matured,

        missing_entry_count=missing_entry,

        missing_exit_count=missing_exit,

        return_period_count=return_count,

        outcome_coverage=matured / total,
    )


def verify_completed_trial_evidence(
    *,
    ledger: Any,
    checkpoint: Any,
    protocol_payload: bytes,
    expected_protocol_sha256: str,
    configuration: Any,
    scope: EvidenceScope,
) -> VerifiedStatisticalEvidence:
    """Read completed evidence from an independently
    pinned ledger checkpoint and validate its contract.
    """

    if ledger.protocol_sha256 != expected_protocol_sha256:

        raise StatisticalEvidenceIntegrityError(
            "LEDGER_PROTOCOL_MISMATCH"
        )

    report = ledger.inspect(
        checkpoint
    )

    trial_scope = ledger_module.TrialScope(
        candidate_id=scope.candidate_id,

        horizon_seconds=scope.horizon_seconds,

        cost_scenario_id=scope.cost_scenario_id,
    )

    record = next(
        (
            item

            for item in report.records

            if item.scope == trial_scope
        ),

        None,
    )

    if (
        record is None
        or record.status != "COMPLETED"
    ):
        raise StatisticalEvidenceError(
            "TRIAL_NOT_COMPLETED"
        )

    payload = ledger.read_evidence(
        trial_scope,

        expected=checkpoint,
    )

    if _sha(payload) != record.evidence_sha256:

        raise StatisticalEvidenceIntegrityError(
            "LEDGER_EVIDENCE_FINGERPRINT_MISMATCH"
        )

    evidence = verify_statistical_evidence(
        payload,

        protocol_payload=protocol_payload,

        expected_protocol_sha256=(
            expected_protocol_sha256
        ),

        configuration=configuration,

        scope=scope,
    )

    if (
        record.finished_utc_msc is None

        or evidence.as_of_utc_msc
        > record.finished_utc_msc
    ):
        raise StatisticalEvidenceError(
            "EVIDENCE_CUTOFF_AFTER_TRIAL_COMPLETION"
        )

    return evidence
