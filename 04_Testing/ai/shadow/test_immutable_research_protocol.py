
"""Synthetic immutable research protocol verification."""

from __future__ import annotations

import hashlib
import importlib
import json
import sys

from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import Any

import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


protocol: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)


BASE = 1_796_742_000_000


def digest(value: str) -> str:

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def make_candidate(
    candidate_id: str,
    depth: int,
    seed: int = 42,
) -> dict[str, Any]:

    parameters = {
        "max_depth": depth,
        "n_estimators": 100,
        "min_samples_leaf": 10,
    }

    return {
        "candidate_id": candidate_id,

        "model_family": "EXTRA_TREES",

        "hyperparameters": parameters,

        "random_seed": seed,

        "configuration_sha256": (
            protocol.candidate_configuration_sha256(
                model_family="EXTRA_TREES",

                hyperparameters=parameters,

                random_seed=seed,
            )
        ),
    }


def make_document() -> dict[str, Any]:

    features = [
        "relative_atr",
        "directional_move_atr",
        "spread_to_atr_ratio",
    ]

    policies = {
        name: {
            "implementation_sha256": digest(
                f"synthetic_implementation_{name}"
            ),

            "parameters": {
                "synthetic_fixture": True,
            },
        }

        for name
        in protocol.REQUIRED_POLICY_NAMES
    }

    policies["purged_validation"][
        "parameters"
    ] = {
        "mode": "FORWARD_ONLY",
        "pre_test_gap_seconds": 120,
        "post_test_embargo_seconds": 120,
    }

    # Synthetic thresholds for testing validation.
    # Not approved economic acceptance thresholds.

    metrics = [
        ("rank_ic", "GE", 0.01),
        ("psr", "GE", 0.90),
        ("dsr", "GE", 0.90),
        ("pbo", "LE", 0.40),
        ("outcome_coverage", "GE", 0.80),
        ("net_mean_return", "GE", 0.0),
    ]

    return {
        "schema_version": (
            protocol.SCHEMA_VERSION
        ),

        "research_lane": (
            protocol.RESEARCH_LANE
        ),

        "experiment_id": (
            "synthetic_experiment_v1"
        ),

        "protocol_revision": 1,

        "frozen_utc_msc": BASE,

        "parent_protocol_sha256": None,

        "code_commit": "a" * 40,

        "dataset": {
            "dataset_id": (
                "PV_V2_SYNTHETIC_RESEARCH"
            ),

            "classification": (
                "V2_AUTHORIZED_RESEARCH"
            ),

            "schema_version": "PV_MEMORY_V2",

            "snapshot_sha256": digest(
                "synthetic_snapshot"
            ),

            "recorder_config_sha256": digest(
                "synthetic_recorder_config"
            ),

            "manifest_set_sha256": digest(
                "synthetic_manifest_set"
            ),

            "partition": "DEVELOPMENT_TRAIN",

            "partition_sha256": digest(
                "synthetic_train_partition"
            ),

            "row_count": 1000,

            "evaluation_start_utc_msc": (
                BASE - 1_000_000
            ),

            "evaluation_end_utc_msc": (
                BASE - 1000
            ),
        },

        "features": {
            "contract_id": (
                "synthetic_feature_contract"
            ),

            "ordered_names": features,

            "ordered_names_sha256": (
                protocol.ordered_feature_sha256(
                    features
                )
            ),

            "implementation_sha256": digest(
                "synthetic_features_implementation"
            ),
        },

        "candidates": [
            make_candidate("candidate_a", 5),

            make_candidate("candidate_b", 8),
        ],

        "horizons_seconds": [
            60, 300, 900
        ],

        "broker": {
            "broker_context_id": (
                "synthetic_broker_context"
            ),

            "specification_sha256": digest(
                "synthetic_broker_specification"
            ),

            "specification_schema": (
                "PV_BROKER_SPEC_V2"
            ),

            "timestamp_authority_id": (
                "synthetic_utc_authority"
            ),

            "cost_scenarios": [
                {
                    "scenario_id": scenario,

                    "definition_sha256": digest(
                        scenario
                    ),
                }

                for scenario

                in (
                    "BASELINE",
                    "CONSERVATIVE",
                    "STRESS",
                )
            ],
        },

        "policies": policies,

        "acceptance_gates": [
            {
                "gate_id": f"gate_{metric}",

                "metric": metric,

                "operator": operator,

                "threshold": threshold,

                "horizon_seconds": 300,

                "cost_scenario_id": (
                    "CONSERVATIVE"
                ),

                "min_observations": 100,
            }

            for metric, operator, threshold

            in metrics
        ],

        "protected_access_allowed": False,

        "live_authorized": False,
    }


def freeze(
    document: dict[str, Any] | None = None,
) -> Any:

    return protocol.freeze_research_protocol(
        make_document()
        if document is None
        else document
    )


def test_complete_protocol_freeze() -> None:

    frozen = freeze()

    assert len(
        frozen.fingerprint_sha256
    ) == 64

    assert frozen.experiment_id == (
        "synthetic_experiment_v1"
    )

    assert frozen.revision == 1

    assert frozen.candidate_ids == (
        "candidate_a",
        "candidate_b",
    )


def test_fingerprint_matches_hashlib() -> None:

    frozen = freeze()

    expected = hashlib.sha256(
        frozen.canonical_bytes
    ).hexdigest()

    assert frozen.fingerprint_sha256 == expected


def test_canonical_json_reference() -> None:

    document = make_document()

    expected = json.dumps(
        document,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")

    assert freeze(
        document
    ).canonical_bytes == expected


def test_dictionary_order_does_not_change_hash() -> None:

    document = make_document()

    changed = dict(
        reversed(
            list(document.items())
        )
    )

    assert freeze(document) == freeze(changed)


def test_nested_dictionary_order_is_deterministic() -> None:

    document = make_document()

    original = freeze(document)

    parameters = document[
        "candidates"
    ][0]["hyperparameters"]

    document["candidates"][0][
        "hyperparameters"
    ] = dict(
        reversed(
            list(parameters.items())
        )
    )

    assert freeze(document) == original


def test_input_mutation_cannot_modify_protocol() -> None:

    document = make_document()

    frozen = freeze(document)

    document["dataset"]["row_count"] = 999999

    document["features"][
        "ordered_names"
    ].append("new_feature")

    assert (
        frozen.to_document()["dataset"]["row_count"]
        == 1000
    )

    assert len(
        frozen.to_document()[
            "features"
        ]["ordered_names"]
    ) == 3


def test_document_copy_is_detached() -> None:

    frozen = freeze()

    copy = frozen.to_document()

    copy["live_authorized"] = True

    assert frozen.to_document()[
        "live_authorized"
    ] is False


def test_frozen_object_cannot_be_reassigned() -> None:

    frozen = freeze()

    with pytest.raises(FrozenInstanceError):

        frozen.fingerprint_sha256 = (
            "b" * 64
        )


def test_verify_against_trusted_fingerprint() -> None:

    frozen = freeze()

    verified = protocol.verify_frozen_protocol(
        frozen.canonical_bytes,

        expected_sha256=(
            frozen.fingerprint_sha256
        ),
    )

    assert verified == frozen


def test_wrong_trusted_fingerprint_rejected() -> None:

    frozen = freeze()

    with pytest.raises(
        protocol.ProtocolIntegrityError,

        match="TRUSTED_PROTOCOL_FINGERPRINT_MISMATCH",
    ):

        protocol.verify_frozen_protocol(
            frozen.canonical_bytes,

            expected_sha256="f" * 64,
        )


def test_changed_threshold_cannot_reuse_trusted_hash() -> None:

    document = make_document()

    original = freeze(document)

    document["acceptance_gates"][0][
        "threshold"
    ] = 0.02

    changed = freeze(document)

    assert (
        changed.fingerprint_sha256
        != original.fingerprint_sha256
    )

    with pytest.raises(
        protocol.ProtocolIntegrityError,

        match="TRUSTED_PROTOCOL_FINGERPRINT_MISMATCH",
    ):

        protocol.verify_frozen_protocol(
            changed.canonical_bytes,

            expected_sha256=(
                original.fingerprint_sha256
            ),
        )


def test_noncanonical_bytes_rejected_even_with_matching_hash() -> None:

    payload = json.dumps(
        make_document(),
        indent=2,
    ).encode("ascii")

    with pytest.raises(
        protocol.ProtocolIntegrityError,

        match="NON_CANONICAL_PROTOCOL_BYTES",
    ):

        protocol.verify_frozen_protocol(
            payload,

            expected_sha256=(
                hashlib.sha256(payload).hexdigest()
            ),
        )


def test_duplicate_json_keys_rejected() -> None:

    payload = b'{"a":1,"a":2}'

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DUPLICATE_JSON_KEY",
    ):

        protocol.verify_frozen_protocol(
            payload,

            expected_sha256=(
                hashlib.sha256(payload).hexdigest()
            ),
        )


def test_invalid_json_rejected() -> None:

    payload = b'{"incomplete":'

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_PROTOCOL_JSON",
    ):

        protocol.verify_frozen_protocol(
            payload,

            expected_sha256=(
                hashlib.sha256(payload).hexdigest()
            ),
        )


def test_nonfinite_json_constant_rejected() -> None:

    payload = b'{"value":NaN}'

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_JSON_CONSTANT",
    ):

        protocol.verify_frozen_protocol(
            payload,

            expected_sha256=(
                hashlib.sha256(payload).hexdigest()
            ),
        )


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_nonfinite_configuration_rejected(
    value: float,
) -> None:

    document = make_document()

    document["policies"]["regime"][
        "parameters"
    ]["threshold"] = value

    with pytest.raises(
        protocol.ResearchProtocolError
    ):

        freeze(document)


def test_unknown_root_field_rejected() -> None:

    document = make_document()

    document["unexpected"] = True

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_OBJECT_FIELDS:protocol",
    ):

        freeze(document)


def test_missing_root_field_rejected() -> None:

    document = make_document()

    del document["features"]

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_OBJECT_FIELDS:protocol",
    ):

        freeze(document)


@pytest.mark.parametrize(
    "partition",
    [
        "TEST",
        "VALIDATION",
        "SEALED_TEST",
        "SEALED_VALIDATION",
        "FULL_DATASET",
    ],
)
def test_protected_partition_rejected(
    partition: str,
) -> None:

    document = make_document()

    document["dataset"][
        "partition"
    ] = partition

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="PROTECTED_PARTITION_PROHIBITED",
    ):

        freeze(document)


@pytest.mark.parametrize(
    "classification",
    [
        "HISTORICAL_EVIDENCE_ONLY",
        "V2_COLLECTION_ONLY",
        "UNKNOWN",
    ],
)
def test_unauthorized_dataset_classification_rejected(
    classification: str,
) -> None:

    document = make_document()

    document["dataset"][
        "classification"
    ] = classification

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DATASET_CLASSIFICATION_NOT_ALLOWED",
    ):

        freeze(document)


def test_v1_dataset_rejected() -> None:

    document = make_document()

    document["dataset"][
        "dataset_id"
    ] = "PV_V1_XAUUSD_PERIOD_M1"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="HISTORICAL_V1_DATASET_PROHIBITED",
    ):

        freeze(document)


def test_live_authorization_rejected() -> None:

    document = make_document()

    document["live_authorized"] = True

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="LIVE_AUTHORIZATION_PROHIBITED",
    ):

        freeze(document)


def test_protected_access_flag_rejected() -> None:

    document = make_document()

    document["protected_access_allowed"] = True

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="PROTECTED_ACCESS_PROHIBITED",
    ):

        freeze(document)


def test_integer_zero_is_not_false_authority_flag() -> None:

    document = make_document()

    document["live_authorized"] = 0

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="LIVE_AUTHORIZATION_PROHIBITED",
    ):

        freeze(document)


def test_invalid_dataset_hash_rejected() -> None:

    document = make_document()

    document["dataset"][
        "snapshot_sha256"
    ] = "not-a-hash"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_SHA256",
    ):

        freeze(document)


def test_invalid_evaluation_interval_rejected() -> None:

    document = make_document()

    document["dataset"][
        "evaluation_end_utc_msc"
    ] = document["dataset"][
        "evaluation_start_utc_msc"
    ]

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_EVALUATION_INTERVAL",
    ):

        freeze(document)


def test_boolean_row_count_rejected() -> None:

    document = make_document()

    document["dataset"][
        "row_count"
    ] = True

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_INTEGER:row_count",
    ):

        freeze(document)


def test_feature_hash_reference() -> None:

    names = ["a", "b", "c"]

    expected = hashlib.sha256(
        b'["a","b","c"]'
    ).hexdigest()

    assert (
        protocol.ordered_feature_sha256(names)
        == expected
    )


def test_feature_order_tampering_rejected() -> None:

    document = make_document()

    document["features"][
        "ordered_names"
    ].reverse()

    with pytest.raises(
        protocol.ProtocolIntegrityError,

        match="FEATURE_ORDER_FINGERPRINT_MISMATCH",
    ):

        freeze(document)


def test_duplicate_features_rejected() -> None:

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DUPLICATE_FEATURE_NAME",
    ):

        protocol.ordered_feature_sha256(
            ["feature_a", "feature_a"]
        )


def test_empty_features_rejected() -> None:

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="EMPTY_FEATURE_CONTRACT",
    ):

        protocol.ordered_feature_sha256([])


def test_feature_order_changes_fingerprint() -> None:

    assert (
        protocol.ordered_feature_sha256(
            ["a", "b"]
        )

        != protocol.ordered_feature_sha256(
            ["b", "a"]
        )
    )


def test_candidate_hyperparameter_tampering_rejected() -> None:

    document = make_document()

    document["candidates"][0][
        "hyperparameters"
    ]["max_depth"] = 100

    with pytest.raises(
        protocol.ProtocolIntegrityError,

        match="CANDIDATE_CONFIGURATION_MISMATCH",
    ):

        freeze(document)


def test_candidate_seed_tampering_rejected() -> None:

    document = make_document()

    document["candidates"][0][
        "random_seed"
    ] = 99

    with pytest.raises(
        protocol.ProtocolIntegrityError,

        match="CANDIDATE_CONFIGURATION_MISMATCH",
    ):

        freeze(document)


def test_duplicate_candidate_id_rejected() -> None:

    document = make_document()

    document["candidates"][1][
        "candidate_id"
    ] = "candidate_a"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DUPLICATE_CANDIDATE_ID",
    ):

        freeze(document)


def test_duplicate_candidate_configuration_rejected() -> None:

    document = make_document()

    document["candidates"][1] = (
        make_candidate("candidate_b", 5)
    )

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DUPLICATE_CANDIDATE_CONFIGURATION",
    ):

        freeze(document)


def test_single_candidate_rejected() -> None:

    document = make_document()

    document["candidates"].pop()

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_ARRAY:candidates",
    ):

        freeze(document)


def test_invalid_random_seed_rejected() -> None:

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="RANDOM_SEED_OUTSIDE_RANGE",
    ):

        protocol.candidate_configuration_sha256(
            model_family="EXTRA_TREES",

            hyperparameters={},

            random_seed=2**32,
        )


@pytest.mark.parametrize(
    "horizons",
    [
        [60, 300],
        [60, 300, 1800],
        [900, 300, 60],
        [60, 60, 900],
    ],
)
def test_required_horizon_contract(
    horizons: list[int],
) -> None:

    document = make_document()

    document["horizons_seconds"] = horizons

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="REQUIRED_HORIZONS_MISMATCH",
    ):

        freeze(document)


def test_old_broker_specification_rejected() -> None:

    document = make_document()

    document["broker"][
        "specification_schema"
    ] = "PV_BROKER_SPEC_V1"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="UNSUPPORTED_BROKER_SPECIFICATION",
    ):

        freeze(document)


def test_missing_cost_scenario_rejected() -> None:

    document = make_document()

    document["broker"][
        "cost_scenarios"
    ].pop()

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="REQUIRED_COST_SCENARIOS_MISMATCH",
    ):

        freeze(document)


def test_duplicate_cost_scenario_rejected() -> None:

    document = make_document()

    scenarios = document["broker"][
        "cost_scenarios"
    ]

    scenarios.append(
        dict(scenarios[0])
    )

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DUPLICATE_COST_SCENARIO",
    ):

        freeze(document)


def test_missing_policy_rejected() -> None:

    document = make_document()

    del document["policies"]["pbo"]

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_OBJECT_FIELDS:policies",
    ):

        freeze(document)


def test_empty_policy_parameters_rejected() -> None:

    document = make_document()

    document["policies"]["regime"][
        "parameters"
    ] = {}

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="EMPTY_POLICY_PARAMETERS",
    ):

        freeze(document)


def test_non_forward_model_validation_rejected() -> None:

    document = make_document()

    document["policies"][
        "purged_validation"
    ]["parameters"]["mode"] = "PURGED_BLOCK"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="NON_FORWARD_VALIDATION_PROHIBITED",
    ):

        freeze(document)


def test_policy_change_updates_fingerprint() -> None:

    document = make_document()

    original = freeze(document)

    document["policies"][
        "purged_validation"
    ]["parameters"][
        "pre_test_gap_seconds"
    ] = 180

    assert (
        freeze(document).fingerprint_sha256
        != original.fingerprint_sha256
    )


def test_missing_required_gate_rejected() -> None:

    document = make_document()

    document["acceptance_gates"].pop()

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="MISSING_REQUIRED_GATE_METRIC",
    ):

        freeze(document)


def test_duplicate_gate_id_rejected() -> None:

    document = make_document()

    gates = document["acceptance_gates"]

    gates.append(
        dict(gates[0])
    )

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DUPLICATE_GATE_ID",
    ):

        freeze(document)


def test_duplicate_gate_scope_rejected() -> None:

    document = make_document()

    gates = document["acceptance_gates"]

    duplicate = dict(gates[0])

    duplicate["gate_id"] = "different_gate"

    gates.append(duplicate)

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="DUPLICATE_GATE_SCOPE",
    ):

        freeze(document)


def test_pbo_gate_direction_rejected() -> None:

    document = make_document()

    for gate in document["acceptance_gates"]:

        if gate["metric"] == "pbo":

            gate["operator"] = "GE"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_GATE_OPERATOR",
    ):

        freeze(document)


def test_invalid_probability_threshold_rejected() -> None:

    document = make_document()

    for gate in document["acceptance_gates"]:

        if gate["metric"] == "dsr":

            gate["threshold"] = 1.5

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="GATE_THRESHOLD_OUTSIDE_RANGE",
    ):

        freeze(document)


def test_unknown_gate_metric_rejected() -> None:

    document = make_document()

    document["acceptance_gates"][0][
        "metric"
    ] = "unknown_metric"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="UNSUPPORTED_GATE_METRIC",
    ):

        freeze(document)


def test_invalid_gate_horizon_rejected() -> None:

    document = make_document()

    document["acceptance_gates"][0][
        "horizon_seconds"
    ] = 120

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="UNSUPPORTED_GATE_HORIZON",
    ):

        freeze(document)


def test_invalid_gate_scenario_rejected() -> None:

    document = make_document()

    document["acceptance_gates"][0][
        "cost_scenario_id"
    ] = "UNKNOWN"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="UNSUPPORTED_GATE_COST_SCENARIO",
    ):

        freeze(document)


def test_invalid_gate_sample_count_rejected() -> None:

    document = make_document()

    document["acceptance_gates"][0][
        "min_observations"
    ] = 0

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_INTEGER:min_observations",
    ):

        freeze(document)


def test_invalid_code_commit_rejected() -> None:

    document = make_document()

    document["code_commit"] = "main"

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_CODE_COMMIT",
    ):

        freeze(document)


def make_revision(
    previous: Any,
) -> dict[str, Any]:

    document = previous.to_document()

    document["experiment_id"] = (
        "synthetic_experiment_v2"
    )

    document["protocol_revision"] = 2

    document["frozen_utc_msc"] += 1000

    document["parent_protocol_sha256"] = (
        previous.fingerprint_sha256
    )

    return document


def test_valid_explicit_revision_lineage() -> None:

    previous = freeze()

    current = freeze(
        make_revision(previous)
    )

    protocol.verify_protocol_revision(
        previous,
        current,
    )


def test_revised_protocol_requires_new_experiment() -> None:

    previous = freeze()

    document = make_revision(previous)

    document["experiment_id"] = (
        previous.experiment_id
    )

    current = freeze(document)

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="REVISED_PROTOCOL_REQUIRES_NEW_EXPERIMENT",
    ):

        protocol.verify_protocol_revision(
            previous,
            current,
        )


def test_wrong_parent_hash_rejected() -> None:

    previous = freeze()

    document = make_revision(previous)

    document["parent_protocol_sha256"] = (
        "f" * 64
    )

    current = freeze(document)

    with pytest.raises(
        protocol.ProtocolIntegrityError,

        match="PROTOCOL_PARENT_FINGERPRINT_MISMATCH",
    ):

        protocol.verify_protocol_revision(
            previous,
            current,
        )


def test_revision_sequence_cannot_skip() -> None:

    previous = freeze()

    document = make_revision(previous)

    document["protocol_revision"] = 3

    current = freeze(document)

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INVALID_PROTOCOL_REVISION_SEQUENCE",
    ):

        protocol.verify_protocol_revision(
            previous,
            current,
        )


def test_revision_time_must_increase() -> None:

    previous = freeze()

    document = make_revision(previous)

    document["frozen_utc_msc"] = BASE

    current = freeze(document)

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="NON_MONOTONIC_PROTOCOL_FREEZE_TIME",
    ):

        protocol.verify_protocol_revision(
            previous,
            current,
        )


def test_first_revision_cannot_have_parent() -> None:

    document = make_document()

    document["parent_protocol_sha256"] = (
        "f" * 64
    )

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="INITIAL_PROTOCOL_HAS_PARENT",
    ):

        freeze(document)


def test_size_limit_enforced() -> None:

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="PROTOCOL_SIZE_LIMIT_EXCEEDED",
    ):

        protocol.canonical_json_bytes({
            "large": (
                "x" * protocol.MAX_PROTOCOL_BYTES
            ),
        })


def test_nested_configuration_limit_enforced() -> None:

    value: Any = 1

    for _ in range(40):

        value = {
            "nested": value
        }

    with pytest.raises(
        protocol.ResearchProtocolError,

        match="JSON_NESTING_LIMIT_EXCEEDED",
    ):

        protocol.canonical_json_bytes(value)
