
"""Synthetic statistical evidence contract verification."""

from __future__ import annotations

import hashlib
import importlib
import json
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

binding_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_research_policy_binding"
)

ledger_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_persistent_research_trial_ledger"
)


BASE = 1_796_742_000_000

WIDTH = 60_000

PERIODS = 32

START = BASE - PERIODS * WIDTH

END = BASE

AS_OF = BASE + 1000


def make_setup() -> tuple[Any, Any, Any, dict[str, Any]]:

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

    scope = evidence_module.EvidenceScope(
        candidate_id="candidate_a",

        horizon_seconds=60,

        cost_scenario_id="BASELINE",
    )

    return (
        frozen,

        configuration,

        scope,

        specification,
    )


def make_document(
    setup: tuple[Any, Any, Any, dict[str, Any]],
) -> dict[str, Any]:

    frozen, configuration, scope, specification = (
        setup
    )

    dataset = specification["dataset"]

    broker = specification["broker"]

    candidate = next(
        item

        for item in specification["candidates"]

        if item["candidate_id"] == scope.candidate_id
    )

    scenario = next(
        item

        for item in broker["cost_scenarios"]

        if item["scenario_id"] == scope.cost_scenario_id
    )

    predictions: list[dict[str, Any]] = []

    for i in range(10):

        decision = START + i * WIDTH + 1000

        entry = decision + 2000

        label_end = (
            entry + scope.horizon_seconds * 1000
        )

        predictions.append({
            "observation_id": f"prediction_{i}",

            "feature_available_utc_msc": (
                decision - 100
            ),

            "prediction_available_utc_msc": decision,

            "score": float(i) / 10.0,

            "status": "MATURED",

            "entry_utc_msc": entry,

            "label_end_utc_msc": label_end,

            "outcome_available_utc_msc": (
                label_end + 100
            ),

            "outcome": float(i) / 1000.0,

            "regime_state": "BULLISH_NORMAL_VOL",

            "regime_available_utc_msc": (
                decision - 100
            ),
        })

    returns: list[dict[str, Any]] = []

    for i in range(PERIODS):

        period_start = START + i * WIDTH

        period_end = period_start + WIDTH

        returns.append({
            "observation_id": f"return_{i}",

            "period_start_utc_msc": period_start,

            "period_end_utc_msc": period_end,

            "available_utc_msc": (
                period_end + 100
            ),

            "excess_return": (
                0.001 if i % 2 == 0
                else -0.0005
            ),

            "evidence_id": f"return_evidence_{i}",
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

        "evaluation_start_utc_msc": START,

        "evaluation_end_utc_msc": END,

        "as_of_utc_msc": AS_OF,

        "sampling_period_seconds": 60,

        "return_unit": "EXCESS_RETURN_DECIMAL",

        "score_definition_id": "synthetic_score",

        "outcome_definition_id": "synthetic_outcome",

        "return_definition_id": "synthetic_returns",

        "predictions": predictions,

        "returns": returns,

        "live_authorized": False,
    }


def verify(
    setup: tuple[Any, Any, Any, dict[str, Any]],

    document: dict[str, Any] | None = None,
) -> Any:

    frozen, configuration, scope, _ = setup

    if document is None:

        document = make_document(
            setup
        )

    payload = (
        evidence_module.encode_statistical_evidence(
            document
        )
    )

    return evidence_module.verify_statistical_evidence(
        payload,

        protocol_payload=frozen.canonical_bytes,

        expected_protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        configuration=configuration,

        scope=scope,
    )


def test_valid_evidence() -> None:

    result = verify(
        make_setup()
    )

    assert result.prediction_count == 10

    assert result.matured_count == 10

    assert result.return_period_count == 32

    assert result.outcome_coverage == 1.0

    assert result.live_authorized is False

    assert result.status == (
        "STRUCTURAL_EVIDENCE_VERIFIED"
    )


def test_evidence_fingerprint() -> None:

    result = verify(
        make_setup()
    )

    assert result.evidence_sha256 == (
        hashlib.sha256(
            result.canonical_bytes
        ).hexdigest()
    )


def test_deterministic_verification() -> None:

    setup = make_setup()

    assert verify(setup) == verify(setup)


def test_detached_document() -> None:

    setup = make_setup()

    document = make_document(setup)

    verified = verify(
        setup,
        document,
    )

    document["predictions"][0]["score"] = 999.0

    assert (
        verified.to_document()[
            "predictions"
        ][0]["score"] == 0.0
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("experiment_id", "different"),

        ("protocol_sha256", "f" * 64),

        ("binding_sha256", "f" * 64),

        ("dataset_id", "different"),

        ("dataset_sha256", "f" * 64),

        ("broker_context_id", "different"),

        (
            "broker_specification_sha256",
            "f" * 64,
        ),

        ("candidate_id", "candidate_b"),

        (
            "candidate_configuration_sha256",
            "f" * 64,
        ),

        ("horizon_seconds", 300),

        ("cost_scenario_id", "STRESS"),

        ("cost_definition_sha256", "f" * 64),

        ("evaluation_start_utc_msc", START - 1),

        ("evaluation_end_utc_msc", END + 1),

        ("return_unit", "RAW_PRICE"),

        ("live_authorized", True),

        ("live_authorized", 0),
    ],
)
def test_identity_mismatch(
    field: str,
    value: Any,
) -> None:

    setup = make_setup()

    document = make_document(setup)

    document[field] = value

    with pytest.raises(
        evidence_module.StatisticalEvidenceIntegrityError,

        match=f"EVIDENCE_IDENTITY_MISMATCH:{field}",
    ):

        verify(setup, document)


def test_unknown_root_field_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["reported_sharpe"] = 999

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="INVALID_OBJECT_FIELDS",
    ):

        verify(setup, document)


def test_missing_root_field_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    del document["returns"]

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="INVALID_OBJECT_FIELDS",
    ):

        verify(setup, document)


def test_modified_configuration_rejected() -> None:

    frozen, configuration, scope, specification = (
        make_setup()
    )

    document = make_document((
        frozen,

        configuration,

        scope,

        specification,
    ))

    modified = replace(
        configuration,

        binding_sha256="f" * 64,
    )

    with pytest.raises(
        evidence_module.StatisticalEvidenceIntegrityError,

        match="BOUND_CONFIGURATION_MISMATCH",
    ):

        verify(
            (
                frozen,

                modified,

                scope,

                specification,
            ),

            document,
        )


def test_noncanonical_bytes_rejected() -> None:

    frozen, configuration, scope, specification = (
        make_setup()
    )

    document = make_document((
        frozen,

        configuration,

        scope,

        specification,
    ))

    payload = json.dumps(
        document,

        indent=2,
    ).encode("ascii")

    with pytest.raises(
        evidence_module.StatisticalEvidenceIntegrityError,

        match="NON_CANONICAL_EVIDENCE",
    ):

        evidence_module.verify_statistical_evidence(
            payload,

            protocol_payload=frozen.canonical_bytes,

            expected_protocol_sha256=(
                frozen.fingerprint_sha256
            ),

            configuration=configuration,

            scope=scope,
        )


def test_duplicate_prediction_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"][1][
        "observation_id"
    ] = "prediction_0"

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="DUPLICATE_PREDICTION_ID",
    ):

        verify(setup, document)


def test_reordered_predictions_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"].reverse()

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="PREDICTIONS_NOT_STRICTLY_ORDERED",
    ):

        verify(setup, document)


def test_future_prediction_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"][0][
        "prediction_available_utc_msc"
    ] = END

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="PREDICTION_OUTSIDE_EVALUATION",
    ):

        verify(setup, document)


def test_future_feature_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    row = document["predictions"][0]

    row["feature_available_utc_msc"] = (
        row["prediction_available_utc_msc"] + 1
    )

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="IC_OBSERVATION_REJECTED",
    ):

        verify(setup, document)


def test_future_outcome_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"][0][
        "outcome_available_utc_msc"
    ] = AS_OF

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="OUTCOME_NOT_AVAILABLE_AT_CUTOFF",
    ):

        verify(setup, document)


def test_label_crossing_evaluation_end_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"][0][
        "label_end_utc_msc"
    ] = END + 1

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="LABEL_END_OUTSIDE_EVALUATION",
    ):

        verify(setup, document)


def test_pending_outcomes_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"][0][
        "status"
    ] = "PENDING"

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="UNRESOLVED_OR_INVALID_OUTCOME",
    ):

        verify(setup, document)


def test_missing_entry_preserved() -> None:

    setup = make_setup()

    document = make_document(setup)

    row = document["predictions"][0]

    row["status"] = "MISSING_ENTRY"

    row["entry_utc_msc"] = None

    row["label_end_utc_msc"] = None

    row["outcome"] = None

    result = verify(setup, document)

    assert result.missing_entry_count == 1

    assert result.matured_count == 9

    assert result.outcome_coverage == (
        pytest.approx(0.9)
    )


def test_missing_exit_preserved() -> None:

    setup = make_setup()

    document = make_document(setup)

    row = document["predictions"][0]

    row["status"] = "MISSING_EXIT"

    row["label_end_utc_msc"] = None

    row["outcome"] = None

    result = verify(setup, document)

    assert result.missing_exit_count == 1

    assert result.matured_count == 9


def test_missing_outcome_cannot_be_numeric() -> None:

    setup = make_setup()

    document = make_document(setup)

    row = document["predictions"][0]

    row["status"] = "MISSING_ENTRY"

    row["entry_utc_msc"] = None

    row["label_end_utc_msc"] = None

    row["outcome"] = 0.0

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="IC_OBSERVATION_REJECTED",
    ):

        verify(setup, document)


def test_invalid_regime_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"][0][
        "regime_state"
    ] = "INVALID"

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="INVALID_REGIME_STATE",
    ):

        verify(setup, document)


def test_future_regime_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    row = document["predictions"][0]

    row["regime_available_utc_msc"] = (
        row["prediction_available_utc_msc"] + 1
    )

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="FUTURE_REGIME_EVIDENCE",
    ):

        verify(setup, document)


def test_known_regime_requires_availability() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["predictions"][0][
        "regime_available_utc_msc"
    ] = None

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="REGIME_AVAILABILITY_REQUIRED",
    ):

        verify(setup, document)


def test_unknown_regime_is_preserved() -> None:

    setup = make_setup()

    document = make_document(setup)

    row = document["predictions"][0]

    row["regime_state"] = "UNKNOWN"

    row["regime_available_utc_msc"] = None

    assert verify(
        setup,
        document,
    ).prediction_count == 10


def test_missing_return_period_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["returns"].pop()

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="INCOMPLETE_RETURN_PERIOD_COVERAGE",
    ):

        verify(setup, document)


def test_duplicate_return_id_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["returns"][1][
        "observation_id"
    ] = "return_0"

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="DUPLICATE_RETURN_ID",
    ):

        verify(setup, document)


def test_return_gap_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["returns"][1][
        "period_start_utc_msc"
    ] += 1000

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="RETURN_PERIOD_GAP_OR_OVERLAP",
    ):

        verify(setup, document)


def test_future_return_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["returns"][-1][
        "available_utc_msc"
    ] = AS_OF

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="RETURN_NOT_AVAILABLE_AT_CUTOFF",
    ):

        verify(setup, document)


def test_premature_return_availability_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    row = document["returns"][0]

    row["available_utc_msc"] = (
        row["period_end_utc_msc"] - 1
    )

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="RETURN_OBSERVATION_REJECTED",
    ):

        verify(setup, document)


def test_invalid_sampling_period_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["sampling_period_seconds"] = 0

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="INVALID_INTEGER",
    ):

        verify(setup, document)


def test_unaligned_sampling_period_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["sampling_period_seconds"] = 17

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="UNALIGNED_RETURN_INTERVAL",
    ):

        verify(setup, document)


def test_zero_return_is_valid() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["returns"][0][
        "excess_return"
    ] = 0.0

    assert verify(
        setup,
        document,
    ).return_period_count == PERIODS


def test_boolean_return_rejected() -> None:

    setup = make_setup()

    document = make_document(setup)

    document["returns"][0][
        "excess_return"
    ] = True

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="INVALID_NUMBER",
    ):

        verify(setup, document)


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),

        float("inf"),

        float("-inf"),
    ],
)
def test_nonfinite_evidence_rejected(
    value: float,
) -> None:

    setup = make_setup()

    document = make_document(setup)

    document["returns"][0][
        "excess_return"
    ] = value

    with pytest.raises(ValueError):

        verify(setup, document)


def make_ledger(
    tmp_path: Path,

    setup: tuple[Any, Any, Any, dict[str, Any]],
) -> Any:

    frozen, _, _, specification = setup

    approval = ledger_module.build_approval_bytes(
        protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        authority_id="synthetic_reviewer",

        approved_utc_msc=BASE + 1000,

        approval_evidence_sha256="a" * 64,
    )

    return ledger_module.PersistentResearchTrialLedger(
        tmp_path / "evidence.sqlite",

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


def verify_from_ledger(
    ledger: Any,

    checkpoint: Any,

    setup: tuple[Any, Any, Any, dict[str, Any]],
) -> Any:

    frozen, configuration, scope, _ = setup

    return (
        evidence_module.verify_completed_trial_evidence(
            ledger=ledger,

            checkpoint=checkpoint,

            protocol_payload=frozen.canonical_bytes,

            expected_protocol_sha256=(
                frozen.fingerprint_sha256
            ),

            configuration=configuration,

            scope=scope,
        )
    )


def test_completed_ledger_evidence(
    tmp_path: Path,
) -> None:

    setup = make_setup()

    ledger = make_ledger(
        tmp_path,
        setup,
    )

    checkpoint = ledger.create()

    scope = ledger_module.TrialScope(
        candidate_id="candidate_a",

        horizon_seconds=60,

        cost_scenario_id="BASELINE",
    )

    checkpoint = ledger.start_trial(
        scope,

        expected=checkpoint,
    )

    payload = (
        evidence_module.encode_statistical_evidence(
            make_document(setup)
        )
    )

    checkpoint = ledger.finish_trial(
        scope,

        expected=checkpoint,

        status="COMPLETED",

        evidence=payload,
    )

    result = verify_from_ledger(
        ledger,

        checkpoint,

        setup,
    )

    assert result == verify(setup)


def test_unstarted_trial_rejected(
    tmp_path: Path,
) -> None:

    setup = make_setup()

    ledger = make_ledger(
        tmp_path,

        setup,
    )

    checkpoint = ledger.create()

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="TRIAL_NOT_COMPLETED",
    ):

        verify_from_ledger(
            ledger,

            checkpoint,

            setup,
        )


def test_running_trial_rejected(
    tmp_path: Path,
) -> None:

    setup = make_setup()

    ledger = make_ledger(
        tmp_path,

        setup,
    )

    checkpoint = ledger.create()

    scope = ledger_module.TrialScope(
        candidate_id="candidate_a",

        horizon_seconds=60,

        cost_scenario_id="BASELINE",
    )

    checkpoint = ledger.start_trial(
        scope,

        expected=checkpoint,
    )

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="TRIAL_NOT_COMPLETED",
    ):

        verify_from_ledger(
            ledger,

            checkpoint,

            setup,
        )


def test_completed_trial_with_future_cutoff_rejected(
    tmp_path: Path,
) -> None:

    setup = make_setup()

    ledger = make_ledger(
        tmp_path,

        setup,
    )

    checkpoint = ledger.create()

    scope = ledger_module.TrialScope(
        candidate_id="candidate_a",

        horizon_seconds=60,

        cost_scenario_id="BASELINE",
    )

    checkpoint = ledger.start_trial(
        scope,

        expected=checkpoint,
    )

    document = make_document(setup)

    document["as_of_utc_msc"] = (
        BASE + 1_000_000
    )

    checkpoint = ledger.finish_trial(
        scope,

        expected=checkpoint,

        status="COMPLETED",

        evidence=(
            evidence_module.encode_statistical_evidence(
                document
            )
        ),
    )

    with pytest.raises(
        evidence_module.StatisticalEvidenceError,

        match="EVIDENCE_CUTOFF_AFTER_TRIAL_COMPLETION",
    ):

        verify_from_ledger(
            ledger,

            checkpoint,

            setup,
        )
