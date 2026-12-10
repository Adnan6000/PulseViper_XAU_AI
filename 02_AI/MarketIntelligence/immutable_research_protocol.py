
"""
PulseViper Quantum Brain — Phase E.1-F.1-B.

Immutable development-only research protocol.

Provides:
- Strict research configuration validation.
- Canonical JSON serialization.
- SHA-256 protocol identity.
- Ordered feature contract identity.
- Predeclared candidate and gate definitions.
- Independent trusted fingerprint verification.
- Explicit development-only partition restrictions.

Does not authorize datasets, access protected partitions,
fit models, execute experiments, or authorize live trading.

Persistent authorization and trial ledger enforcement
belong to subsequent integration checkpoints.
"""

from __future__ import annotations

import hashlib
import json
import math
import re

from dataclasses import dataclass
from typing import Any, Mapping, Sequence


SCHEMA_VERSION = "PV_QB_RESEARCH_PROTOCOL_V1"

RESEARCH_LANE = "QUANTUM_BRAIN_V2"

ALLOWED_PARTITION = "DEVELOPMENT_TRAIN"

REQUIRED_HORIZONS = (60, 300, 900)

REQUIRED_COST_SCENARIOS = (
    "BASELINE",
    "CONSERVATIVE",
    "STRESS",
)

REQUIRED_POLICY_NAMES = (
    "outcome",
    "execution_cost",
    "regime",
    "information_coefficient",
    "sharpe",
    "pbo",
    "purged_validation",
)

MAX_PROTOCOL_BYTES = 2_000_000

SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class ResearchProtocolError(ValueError):
    """Invalid research protocol."""


class ProtocolIntegrityError(ResearchProtocolError):
    """Protocol integrity or trusted identity mismatch."""


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        not isinstance(value, str)
        or not value.strip()
        or value != value.strip()
    ):
        raise ResearchProtocolError(
            f"INVALID_TEXT:{name}"
        )

    return value


def _integer(
    value: Any,
    name: str,
    *,
    minimum: int = 0,
) -> int:

    if (
        type(value) is not int
        or value < minimum
    ):
        raise ResearchProtocolError(
            f"INVALID_INTEGER:{name}"
        )

    return value


def _number(
    value: Any,
    name: str,
) -> float:

    if type(value) not in (int, float):
        raise ResearchProtocolError(
            f"INVALID_NUMBER:{name}"
        )

    try:
        result = float(value)

    except (ValueError, OverflowError) as exc:

        raise ResearchProtocolError(
            f"INVALID_NUMBER:{name}"
        ) from exc

    if not math.isfinite(result):
        raise ResearchProtocolError(
            f"NON_FINITE_NUMBER:{name}"
        )

    return result


def _timestamp(
    value: Any,
    name: str,
) -> int:

    result = _integer(
        value,
        name,
        minimum=1,
    )

    if result >= 10**14:
        raise ResearchProtocolError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return result


def _sha256(
    value: Any,
    name: str,
) -> str:

    if (
        not isinstance(value, str)
        or SHA256_PATTERN.fullmatch(value) is None
    ):
        raise ResearchProtocolError(
            f"INVALID_SHA256:{name}"
        )

    return value


def sha256_bytes(
    payload: bytes,
) -> str:

    return hashlib.sha256(
        payload
    ).hexdigest()


def _normalize_json(
    value: Any,
    *,
    depth: int = 0,
) -> Any:
    """Create detached, strictly JSON-compatible values."""

    if depth > 32:
        raise ResearchProtocolError(
            "JSON_NESTING_LIMIT_EXCEEDED"
        )

    if value is None or type(value) is bool:
        return value

    if type(value) is str:
        return value

    if type(value) is int:
        return value

    if type(value) is float:

        _number(
            value,
            "json_number",
        )

        return value

    if isinstance(value, Mapping):

        result: dict[str, Any] = {}

        for key, item in value.items():

            key = _text(
                key,
                "json_key",
            )

            result[key] = _normalize_json(
                item,
                depth=depth + 1,
            )

        return result

    if isinstance(value, (tuple, list)):

        return [
            _normalize_json(
                item,
                depth=depth + 1,
            )
            for item in value
        ]

    raise ResearchProtocolError(
        "UNSUPPORTED_JSON_VALUE"
    )


def canonical_json_bytes(
    document: Mapping[str, Any],
) -> bytes:

    if not isinstance(document, Mapping):
        raise ResearchProtocolError(
            "DOCUMENT_MUST_BE_OBJECT"
        )

    normalized = _normalize_json(
        document
    )

    try:

        encoded = json.dumps(
            normalized,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")

    except (
        TypeError,
        ValueError,
        OverflowError,
    ) as exc:

        raise ResearchProtocolError(
            "CANONICAL_SERIALIZATION_FAILED"
        ) from exc

    if len(encoded) > MAX_PROTOCOL_BYTES:
        raise ResearchProtocolError(
            "PROTOCOL_SIZE_LIMIT_EXCEEDED"
        )

    return encoded


def _reject_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:

    result: dict[str, Any] = {}

    for key, value in pairs:

        if key in result:
            raise ResearchProtocolError(
                f"DUPLICATE_JSON_KEY:{key}"
            )

        result[key] = value

    return result


def _reject_nonfinite_constant(
    value: str,
) -> Any:

    raise ResearchProtocolError(
        f"INVALID_JSON_CONSTANT:{value}"
    )


def _decode_document(
    payload: bytes,
) -> dict[str, Any]:

    if type(payload) is not bytes:
        raise ResearchProtocolError(
            "PROTOCOL_PAYLOAD_MUST_BE_BYTES"
        )

    if len(payload) > MAX_PROTOCOL_BYTES:
        raise ResearchProtocolError(
            "PROTOCOL_SIZE_LIMIT_EXCEEDED"
        )

    try:

        document = json.loads(
            payload.decode("ascii"),

            object_pairs_hook=(
                _reject_duplicate_keys
            ),

            parse_constant=(
                _reject_nonfinite_constant
            ),
        )

    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        RecursionError,
    ) as exc:

        raise ResearchProtocolError(
            "INVALID_PROTOCOL_JSON"
        ) from exc

    if not isinstance(document, dict):
        raise ResearchProtocolError(
            "DOCUMENT_MUST_BE_OBJECT"
        )

    return document


def _object(
    value: Any,
    name: str,
    keys: set[str],
) -> dict[str, Any]:

    if not isinstance(value, dict):
        raise ResearchProtocolError(
            f"INVALID_OBJECT:{name}"
        )

    if set(value) != keys:
        raise ResearchProtocolError(
            f"INVALID_OBJECT_FIELDS:{name}"
        )

    return value


def _array(
    value: Any,
    name: str,
    *,
    minimum: int = 1,
) -> list[Any]:

    if (
        not isinstance(value, list)
        or len(value) < minimum
    ):
        raise ResearchProtocolError(
            f"INVALID_ARRAY:{name}"
        )

    return value


def ordered_feature_sha256(
    feature_names: Sequence[str],
) -> str:

    if isinstance(feature_names, str):
        raise ResearchProtocolError(
            "INVALID_FEATURE_SEQUENCE"
        )

    names = [
        _text(name, "feature_name")
        for name in feature_names
    ]

    if not names:
        raise ResearchProtocolError(
            "EMPTY_FEATURE_CONTRACT"
        )

    if len(set(names)) != len(names):
        raise ResearchProtocolError(
            "DUPLICATE_FEATURE_NAME"
        )

    payload = json.dumps(
        names,
        ensure_ascii=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("ascii")

    return sha256_bytes(payload)


def candidate_configuration_sha256(
    *,
    model_family: str,
    hyperparameters: Mapping[str, Any],
    random_seed: int,
) -> str:

    _text(
        model_family,
        "model_family",
    )

    _integer(
        random_seed,
        "random_seed",
    )

    if random_seed > 2**32 - 1:
        raise ResearchProtocolError(
            "RANDOM_SEED_OUTSIDE_RANGE"
        )

    if not isinstance(
        hyperparameters,
        Mapping,
    ):
        raise ResearchProtocolError(
            "INVALID_HYPERPARAMETERS"
        )

    return sha256_bytes(
        canonical_json_bytes({
            "model_family": model_family,
            "hyperparameters": hyperparameters,
            "random_seed": random_seed,
        })
    )


def _validate_dataset(
    value: Any,
) -> None:

    dataset = _object(
        value,
        "dataset",
        {
            "dataset_id",
            "classification",
            "schema_version",
            "snapshot_sha256",
            "recorder_config_sha256",
            "manifest_set_sha256",
            "partition",
            "partition_sha256",
            "row_count",
            "evaluation_start_utc_msc",
            "evaluation_end_utc_msc",
        },
    )

    dataset_id = _text(
        dataset["dataset_id"],
        "dataset_id",
    )

    if dataset_id.upper().startswith("PV_V1"):
        raise ResearchProtocolError(
            "HISTORICAL_V1_DATASET_PROHIBITED"
        )

    if dataset["classification"] != (
        "V2_AUTHORIZED_RESEARCH"
    ):
        raise ResearchProtocolError(
            "DATASET_CLASSIFICATION_NOT_ALLOWED"
        )

    if dataset["schema_version"] != "PV_MEMORY_V2":
        raise ResearchProtocolError(
            "UNSUPPORTED_DATASET_SCHEMA"
        )

    if dataset["partition"] != ALLOWED_PARTITION:
        raise ResearchProtocolError(
            "PROTECTED_PARTITION_PROHIBITED"
        )

    for field in (
        "snapshot_sha256",
        "recorder_config_sha256",
        "manifest_set_sha256",
        "partition_sha256",
    ):
        _sha256(
            dataset[field],
            field,
        )

    _integer(
        dataset["row_count"],
        "row_count",
        minimum=1,
    )

    start = _timestamp(
        dataset["evaluation_start_utc_msc"],
        "evaluation_start",
    )

    end = _timestamp(
        dataset["evaluation_end_utc_msc"],
        "evaluation_end",
    )

    if start >= end:
        raise ResearchProtocolError(
            "INVALID_EVALUATION_INTERVAL"
        )


def _validate_features(
    value: Any,
) -> None:

    features = _object(
        value,
        "features",
        {
            "contract_id",
            "ordered_names",
            "ordered_names_sha256",
            "implementation_sha256",
        },
    )

    _text(
        features["contract_id"],
        "feature_contract_id",
    )

    names = _array(
        features["ordered_names"],
        "ordered_feature_names",
    )

    expected = _sha256(
        features["ordered_names_sha256"],
        "ordered_names_sha256",
    )

    actual = ordered_feature_sha256(
        names
    )

    if actual != expected:
        raise ProtocolIntegrityError(
            "FEATURE_ORDER_FINGERPRINT_MISMATCH"
        )

    _sha256(
        features["implementation_sha256"],
        "feature_implementation_sha256",
    )


def _validate_candidates(
    value: Any,
) -> None:

    candidates = _array(
        value,
        "candidates",
        minimum=2,
    )

    ids: set[str] = set()

    configurations: set[str] = set()

    for raw in candidates:

        candidate = _object(
            raw,
            "candidate",
            {
                "candidate_id",
                "model_family",
                "hyperparameters",
                "random_seed",
                "configuration_sha256",
            },
        )

        candidate_id = _text(
            candidate["candidate_id"],
            "candidate_id",
        )

        if candidate_id in ids:
            raise ResearchProtocolError(
                "DUPLICATE_CANDIDATE_ID"
            )

        ids.add(candidate_id)

        actual = candidate_configuration_sha256(
            model_family=(
                candidate["model_family"]
            ),

            hyperparameters=(
                candidate["hyperparameters"]
            ),

            random_seed=(
                candidate["random_seed"]
            ),
        )

        expected = _sha256(
            candidate["configuration_sha256"],
            "candidate_configuration_sha256",
        )

        if actual != expected:
            raise ProtocolIntegrityError(
                "CANDIDATE_CONFIGURATION_MISMATCH"
            )

        if actual in configurations:
            raise ResearchProtocolError(
                "DUPLICATE_CANDIDATE_CONFIGURATION"
            )

        configurations.add(actual)


def _validate_broker(
    value: Any,
) -> None:

    broker = _object(
        value,
        "broker",
        {
            "broker_context_id",
            "specification_sha256",
            "specification_schema",
            "timestamp_authority_id",
            "cost_scenarios",
        },
    )

    for field in (
        "broker_context_id",
        "timestamp_authority_id",
    ):
        _text(
            broker[field],
            field,
        )

    _sha256(
        broker["specification_sha256"],
        "broker_specification_sha256",
    )

    if broker["specification_schema"] != (
        "PV_BROKER_SPEC_V2"
    ):
        raise ResearchProtocolError(
            "UNSUPPORTED_BROKER_SPECIFICATION"
        )

    scenarios = _array(
        broker["cost_scenarios"],
        "cost_scenarios",
    )

    ids: set[str] = set()

    for raw in scenarios:

        scenario = _object(
            raw,
            "cost_scenario",
            {
                "scenario_id",
                "definition_sha256",
            },
        )

        scenario_id = _text(
            scenario["scenario_id"],
            "scenario_id",
        )

        if scenario_id in ids:
            raise ResearchProtocolError(
                "DUPLICATE_COST_SCENARIO"
            )

        ids.add(scenario_id)

        _sha256(
            scenario["definition_sha256"],
            "cost_definition_sha256",
        )

    if ids != set(REQUIRED_COST_SCENARIOS):
        raise ResearchProtocolError(
            "REQUIRED_COST_SCENARIOS_MISMATCH"
        )


def _validate_policies(
    value: Any,
) -> None:

    policies = _object(
        value,
        "policies",
        set(REQUIRED_POLICY_NAMES),
    )

    for name, raw in policies.items():

        policy = _object(
            raw,
            f"policy:{name}",
            {
                "implementation_sha256",
                "parameters",
            },
        )

        _sha256(
            policy["implementation_sha256"],
            f"policy_implementation:{name}",
        )

        if not isinstance(
            policy["parameters"],
            dict,
        ):
            raise ResearchProtocolError(
                f"INVALID_POLICY_PARAMETERS:{name}"
            )

        if not policy["parameters"]:
            raise ResearchProtocolError(
                f"EMPTY_POLICY_PARAMETERS:{name}"
            )

    # Restrict the outer research protocol to
    # forward-only model validation.
    validation = policies[
        "purged_validation"
    ]["parameters"]

    if validation.get("mode") != "FORWARD_ONLY":
        raise ResearchProtocolError(
            "NON_FORWARD_VALIDATION_PROHIBITED"
        )

    # CSCV remains a separate diagnostic over
    # frozen candidate return series.
    #
    # Detailed engine-specific policy validation
    # is performed by the integration layer.


ALLOWED_GATE_METRICS = {
    "pearson_ic": (-1.0, 1.0),
    "rank_ic": (-1.0, 1.0),
    "psr": (0.0, 1.0),
    "dsr": (0.0, 1.0),
    "pbo": (0.0, 1.0),
    "outcome_coverage": (0.0, 1.0),
    "net_mean_return": None,
}


REQUIRED_GATE_METRICS = {
    "rank_ic",
    "psr",
    "dsr",
    "pbo",
    "outcome_coverage",
    "net_mean_return",
}


def _validate_gates(
    value: Any,
) -> None:

    gates = _array(
        value,
        "acceptance_gates",
    )

    seen_ids: set[str] = set()

    seen_scope: set[
        tuple[str, int, str]
    ] = set()

    seen_metrics: set[str] = set()

    for raw in gates:

        gate = _object(
            raw,
            "acceptance_gate",
            {
                "gate_id",
                "metric",
                "operator",
                "threshold",
                "horizon_seconds",
                "cost_scenario_id",
                "min_observations",
            },
        )

        gate_id = _text(
            gate["gate_id"],
            "gate_id",
        )

        if gate_id in seen_ids:
            raise ResearchProtocolError(
                "DUPLICATE_GATE_ID"
            )

        seen_ids.add(gate_id)

        metric = _text(
            gate["metric"],
            "metric",
        )

        if metric not in ALLOWED_GATE_METRICS:
            raise ResearchProtocolError(
                "UNSUPPORTED_GATE_METRIC"
            )

        seen_metrics.add(metric)

        expected_operator = (
            "LE"
            if metric == "pbo"
            else "GE"
        )

        if gate["operator"] != expected_operator:
            raise ResearchProtocolError(
                "INVALID_GATE_OPERATOR"
            )

        threshold = _number(
            gate["threshold"],
            "gate_threshold",
        )

        bounds = ALLOWED_GATE_METRICS[
            metric
        ]

        if bounds is not None:

            low, high = bounds

            if not low <= threshold <= high:
                raise ResearchProtocolError(
                    "GATE_THRESHOLD_OUTSIDE_RANGE"
                )

        horizon = _integer(
            gate["horizon_seconds"],
            "gate_horizon",
            minimum=1,
        )

        if horizon not in REQUIRED_HORIZONS:
            raise ResearchProtocolError(
                "UNSUPPORTED_GATE_HORIZON"
            )

        scenario = _text(
            gate["cost_scenario_id"],
            "gate_cost_scenario",
        )

        if scenario not in REQUIRED_COST_SCENARIOS:
            raise ResearchProtocolError(
                "UNSUPPORTED_GATE_COST_SCENARIO"
            )

        scope = (
            metric,
            horizon,
            scenario,
        )

        if scope in seen_scope:
            raise ResearchProtocolError(
                "DUPLICATE_GATE_SCOPE"
            )

        seen_scope.add(scope)

        _integer(
            gate["min_observations"],
            "min_observations",
            minimum=1,
        )

    if not REQUIRED_GATE_METRICS.issubset(
        seen_metrics
    ):
        raise ResearchProtocolError(
            "MISSING_REQUIRED_GATE_METRIC"
        )


def validate_protocol_document(
    document: dict[str, Any],
) -> None:

    root = _object(
        document,
        "protocol",
        {
            "schema_version",
            "research_lane",
            "experiment_id",
            "protocol_revision",
            "frozen_utc_msc",
            "parent_protocol_sha256",
            "code_commit",
            "dataset",
            "features",
            "candidates",
            "horizons_seconds",
            "broker",
            "policies",
            "acceptance_gates",
            "protected_access_allowed",
            "live_authorized",
        },
    )

    if root["schema_version"] != SCHEMA_VERSION:
        raise ResearchProtocolError(
            "UNSUPPORTED_PROTOCOL_SCHEMA"
        )

    if root["research_lane"] != RESEARCH_LANE:
        raise ResearchProtocolError(
            "UNSUPPORTED_RESEARCH_LANE"
        )

    _text(
        root["experiment_id"],
        "experiment_id",
    )

    revision = _integer(
        root["protocol_revision"],
        "protocol_revision",
        minimum=1,
    )

    _timestamp(
        root["frozen_utc_msc"],
        "frozen_utc_msc",
    )

    parent = root[
        "parent_protocol_sha256"
    ]

    if revision == 1:

        if parent is not None:
            raise ResearchProtocolError(
                "INITIAL_PROTOCOL_HAS_PARENT"
            )

    else:

        _sha256(
            parent,
            "parent_protocol_sha256",
        )

    commit = _text(
        root["code_commit"],
        "code_commit",
    )

    if re.fullmatch(
        r"[0-9a-f]{40}",
        commit,
    ) is None:
        raise ResearchProtocolError(
            "INVALID_CODE_COMMIT"
        )

    if root["protected_access_allowed"] is not False:
        raise ResearchProtocolError(
            "PROTECTED_ACCESS_PROHIBITED"
        )

    if root["live_authorized"] is not False:
        raise ResearchProtocolError(
            "LIVE_AUTHORIZATION_PROHIBITED"
        )

    horizons = _array(
        root["horizons_seconds"],
        "horizons_seconds",
    )

    validated_horizons = tuple(
        _integer(
            item,
            "horizon",
            minimum=1,
        )
        for item in horizons
    )

    if validated_horizons != REQUIRED_HORIZONS:
        raise ResearchProtocolError(
            "REQUIRED_HORIZONS_MISMATCH"
        )

    _validate_dataset(
        root["dataset"]
    )

    _validate_features(
        root["features"]
    )

    _validate_candidates(
        root["candidates"]
    )

    _validate_broker(
        root["broker"]
    )

    _validate_policies(
        root["policies"]
    )

    _validate_gates(
        root["acceptance_gates"]
    )


@dataclass(frozen=True)
class FrozenResearchProtocol:
    """Canonical immutable protocol snapshot.

    Byte content is immutable under ordinary Python use.

    This object alone is not authorization to perform
    research or access an underlying dataset.
    """

    canonical_bytes: bytes

    fingerprint_sha256: str

    def __post_init__(self) -> None:

        expected = _sha256(
            self.fingerprint_sha256,
            "protocol_fingerprint",
        )

        document = _decode_document(
            self.canonical_bytes
        )

        if (
            canonical_json_bytes(document)
            != self.canonical_bytes
        ):
            raise ProtocolIntegrityError(
                "NON_CANONICAL_PROTOCOL_BYTES"
            )

        actual = sha256_bytes(
            self.canonical_bytes
        )

        if actual != expected:
            raise ProtocolIntegrityError(
                "PROTOCOL_FINGERPRINT_MISMATCH"
            )

        validate_protocol_document(
            document
        )

    def to_document(
        self,
    ) -> dict[str, Any]:
        """Return a detached copy, never internal mutable state."""

        return _decode_document(
            self.canonical_bytes
        )

    @property
    def experiment_id(self) -> str:

        return self.to_document()[
            "experiment_id"
        ]

    @property
    def revision(self) -> int:

        return self.to_document()[
            "protocol_revision"
        ]

    @property
    def candidate_ids(
        self,
    ) -> tuple[str, ...]:

        return tuple(
            candidate["candidate_id"]

            for candidate

            in self.to_document()[
                "candidates"
            ]
        )


def freeze_research_protocol(
    document: Mapping[str, Any],
) -> FrozenResearchProtocol:

    payload = canonical_json_bytes(
        document
    )

    return FrozenResearchProtocol(
        canonical_bytes=payload,

        fingerprint_sha256=(
            sha256_bytes(payload)
        ),
    )


def verify_frozen_protocol(
    payload: bytes,
    *,
    expected_sha256: str,
) -> FrozenResearchProtocol:
    """Verify against a separately trusted expected hash.

    The caller must obtain expected_sha256 from a trusted
    authority, not from the untrusted protocol itself.
    """

    expected = _sha256(
        expected_sha256,
        "trusted_protocol_sha256",
    )

    if type(payload) is not bytes:
        raise ResearchProtocolError(
            "PROTOCOL_PAYLOAD_MUST_BE_BYTES"
        )

    if len(payload) > MAX_PROTOCOL_BYTES:
        raise ResearchProtocolError(
            "PROTOCOL_SIZE_LIMIT_EXCEEDED"
        )

    if sha256_bytes(payload) != expected:
        raise ProtocolIntegrityError(
            "TRUSTED_PROTOCOL_FINGERPRINT_MISMATCH"
        )

    return FrozenResearchProtocol(
        canonical_bytes=payload,

        fingerprint_sha256=expected,
    )


def verify_protocol_revision(
    previous: FrozenResearchProtocol,
    current: FrozenResearchProtocol,
) -> None:
    """Validate explicit lineage without authorizing it."""

    previous_doc = previous.to_document()

    current_doc = current.to_document()

    if (
        current_doc["protocol_revision"]
        != previous_doc["protocol_revision"] + 1
    ):
        raise ResearchProtocolError(
            "INVALID_PROTOCOL_REVISION_SEQUENCE"
        )

    if current_doc["parent_protocol_sha256"] != (
        previous.fingerprint_sha256
    ):
        raise ProtocolIntegrityError(
            "PROTOCOL_PARENT_FINGERPRINT_MISMATCH"
        )

    if current_doc["experiment_id"] == (
        previous_doc["experiment_id"]
    ):
        raise ResearchProtocolError(
            "REVISED_PROTOCOL_REQUIRES_NEW_EXPERIMENT"
        )

    if current_doc["frozen_utc_msc"] <= (
        previous_doc["frozen_utc_msc"]
    ):
        raise ResearchProtocolError(
            "NON_MONOTONIC_PROTOCOL_FREEZE_TIME"
        )
