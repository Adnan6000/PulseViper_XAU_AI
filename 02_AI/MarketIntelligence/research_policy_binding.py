
"""
PulseViper Quantum Brain — Phase E.1-F.3-A.

Strict frozen research policy binding.

Validates existing engine policies, reviewed source
fingerprints, evaluation scopes and acceptance coverage.

Research configuration only. No dataset reading,
model fitting, experiment execution or live authorization.
"""

from __future__ import annotations

import hashlib
import importlib
import math

from dataclasses import dataclass, fields, asdict
from pathlib import Path
from typing import Any, Mapping


protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)


POLICY_BINDINGS = (
    (
        "outcome",
        "multi_horizon_outcome_generator",
        "OutcomeConfig",
    ),
    (
        "execution_cost",
        "empirical_cost_intelligence",
        "EmpiricalCostPolicy",
    ),
    (
        "regime",
        "causal_regime_intelligence",
        "RegimePolicy",
    ),
    (
        "information_coefficient",
        "information_coefficient",
        "ICPolicy",
    ),
    (
        "sharpe",
        "sharpe_research_statistics",
        "SharpeResearchPolicy",
    ),
    (
        "pbo",
        "overfitting_research",
        "CSCVPolicy",
    ),
    (
        "purged_validation",
        "overfitting_research",
        "PurgedValidationPolicy",
    ),
)


REQUIRED_METRICS = (
    "rank_ic",
    "psr",
    "dsr",
    "pbo",
    "outcome_coverage",
    "net_mean_return",
)


HORIZONS = (60, 300, 900)

COST_SCENARIOS = (
    "BASELINE",
    "CONSERVATIVE",
    "STRESS",
)


class PolicyBindingError(ValueError):
    """Invalid or incomplete frozen policy configuration."""


class ImplementationIntegrityError(PolicyBindingError):
    """Reviewed engine source fingerprint mismatch."""


def _sha(payload: bytes) -> str:

    return hashlib.sha256(payload).hexdigest()


def _canonical(document: Mapping[str, Any]) -> bytes:

    result: bytes = (
        protocol_module.canonical_json_bytes(
            document
        )
    )

    return result


def _implementation_path(
    module_name: str,
) -> Path:

    return Path(__file__).resolve().parent / (
        module_name + ".py"
    )


def _source_sha256(
    module_name: str,
) -> str:

    try:

        return _sha(
            _implementation_path(
                module_name
            ).read_bytes()
        )

    except OSError as exc:

        raise ImplementationIntegrityError(
            f"IMPLEMENTATION_SOURCE_UNAVAILABLE:{module_name}"
        ) from exc


def inspect_local_policy_sources() -> dict[str, str]:
    """Inventory local source hashes for independent review.

    Inventory generation is not approval.
    """

    return {
        name: _source_sha256(module_name)

        for name, module_name, _ in POLICY_BINDINGS
    }


def _load_policy_class(
    module_name: str,
    class_name: str,
) -> Any:

    module = importlib.import_module(
        "02_AI.MarketIntelligence."
        + module_name
    )

    return getattr(
        module,
        class_name,
    )


def _validate_scalar(
    value: Any,
    reference: Any,
    *,
    field_name: str,
) -> None:

    expected_type = type(reference)

    if expected_type is int:

        if type(value) is not int:

            raise PolicyBindingError(
                f"INVALID_POLICY_FIELD_TYPE:{field_name}"
            )

    elif expected_type is float:

        if type(value) not in (int, float):

            raise PolicyBindingError(
                f"INVALID_POLICY_FIELD_TYPE:{field_name}"
            )

        try:

            finite = math.isfinite(value)

        except (TypeError, OverflowError) as exc:

            raise PolicyBindingError(
                f"INVALID_POLICY_NUMBER:{field_name}"
            ) from exc

        if not finite:

            raise PolicyBindingError(
                f"NON_FINITE_POLICY_NUMBER:{field_name}"
            )

    elif expected_type is str:

        if type(value) is not str:

            raise PolicyBindingError(
                f"INVALID_POLICY_FIELD_TYPE:{field_name}"
            )

    elif expected_type is bool:

        if type(value) is not bool:

            raise PolicyBindingError(
                f"INVALID_POLICY_FIELD_TYPE:{field_name}"
            )

    else:

        raise PolicyBindingError(
            f"UNSUPPORTED_POLICY_FIELD_TYPE:{field_name}"
        )


def _construct_policy(
    name: str,
    module_name: str,
    class_name: str,
    parameters: Mapping[str, Any],
    *,
    horizon_seconds: int | None = None,
) -> Any:
    """Reconstruct an existing engine policy without defaults."""

    policy_class = _load_policy_class(
        module_name,
        class_name,
    )

    reference = policy_class()

    expected_fields = {
        field.name

        for field in fields(reference)
    }

    supplied = dict(parameters)

    if name == "outcome":

        if "horizon_seconds" in supplied:

            raise PolicyBindingError(
                "OUTCOME_HORIZON_MUST_BE_SCOPE_BOUND"
            )

        if (
            type(horizon_seconds) is not int
            or horizon_seconds not in HORIZONS
        ):

            raise PolicyBindingError(
                "INVALID_OUTCOME_SCOPE_HORIZON"
            )

        supplied["horizon_seconds"] = (
            horizon_seconds
        )

    if set(supplied) != expected_fields:

        missing = sorted(
            expected_fields - set(supplied)
        )

        unexpected = sorted(
            set(supplied) - expected_fields
        )

        raise PolicyBindingError(
            f"POLICY_FIELD_SET_MISMATCH:{name}:"
            f"missing={missing}:"
            f"unexpected={unexpected}"
        )

    for field_name, value in supplied.items():

        _validate_scalar(
            value,

            getattr(reference, field_name),

            field_name=f"{name}.{field_name}",
        )

    try:

        constructed = policy_class(
            **supplied
        )

    except (TypeError, ValueError, OverflowError) as exc:

        raise PolicyBindingError(
            f"ENGINE_POLICY_REJECTED:{name}:{exc}"
        ) from exc

    if name == "outcome":

        if constructed.extra_cost_price != 0.0:

            raise PolicyBindingError(
                "OUTCOME_EXTRA_COST_MUST_BE_ZERO"
            )

    elif name == "purged_validation":

        if constructed.mode != "FORWARD_ONLY":

            raise PolicyBindingError(
                "NON_FORWARD_VALIDATION_PROHIBITED"
            )

    return constructed


@dataclass(frozen=True, order=True)
class EvaluationScope:

    candidate_id: str

    horizon_seconds: int

    cost_scenario_id: str


@dataclass(frozen=True)
class GateDefinition:

    gate_id: str

    metric: str

    operator: str

    threshold: float

    horizon_seconds: int

    cost_scenario_id: str

    min_observations: int


@dataclass(frozen=True)
class BoundPolicy:

    name: str

    implementation_sha256: str

    parameters_sha256: str

    parameters_bytes: bytes


@dataclass(frozen=True)
class BoundResearchConfiguration:

    experiment_id: str

    protocol_sha256: str

    binding_sha256: str

    dataset_id: str

    candidate_ids: tuple[str, ...]

    policies: tuple[BoundPolicy, ...]

    evaluation_scopes: tuple[
        EvaluationScope, ...
    ]

    acceptance_gates: tuple[
        GateDefinition, ...
    ]

    required_gate_count: int

    actual_gate_count: int

    status: str = "VALIDATED_RESEARCH_CONFIGURATION"

    live_authorized: bool = False


def _verify_source(
    name: str,
    module_name: str,
    expected_sha256: str,
) -> None:

    actual = _source_sha256(
        module_name
    )

    if actual != expected_sha256:

        raise ImplementationIntegrityError(
            f"IMPLEMENTATION_FINGERPRINT_MISMATCH:{name}"
        )


def _bind_policies(
    document: dict[str, Any],
) -> tuple[BoundPolicy, ...]:

    result: list[BoundPolicy] = []

    for name, module_name, class_name in POLICY_BINDINGS:

        raw = document["policies"][name]

        implementation_sha256 = raw[
            "implementation_sha256"
        ]

        _verify_source(
            name,
            module_name,
            implementation_sha256,
        )

        parameters = raw["parameters"]

        if name == "outcome":

            for horizon in HORIZONS:

                _construct_policy(
                    name,
                    module_name,
                    class_name,
                    parameters,

                    horizon_seconds=horizon,
                )

        else:

            _construct_policy(
                name,
                module_name,
                class_name,
                parameters,
            )

        parameter_bytes = _canonical(
            parameters
        )

        result.append(
            BoundPolicy(
                name=name,

                implementation_sha256=(
                    implementation_sha256
                ),

                parameters_sha256=(
                    _sha(parameter_bytes)
                ),

                parameters_bytes=parameter_bytes,
            )
        )

    return tuple(result)


def _bind_gates(
    document: dict[str, Any],
) -> tuple[GateDefinition, ...]:

    gates = tuple(
        GateDefinition(
            gate_id=raw["gate_id"],

            metric=raw["metric"],

            operator=raw["operator"],

            threshold=float(raw["threshold"]),

            horizon_seconds=raw["horizon_seconds"],

            cost_scenario_id=raw["cost_scenario_id"],

            min_observations=raw["min_observations"],
        )

        for raw in document["acceptance_gates"]
    )

    expected = {
        (metric, horizon, scenario)

        for metric in REQUIRED_METRICS

        for horizon in HORIZONS

        for scenario in COST_SCENARIOS
    }

    actual = {
        (
            gate.metric,
            gate.horizon_seconds,
            gate.cost_scenario_id,
        )

        for gate in gates
    }

    missing = sorted(
        expected - actual
    )

    if missing:

        raise PolicyBindingError(
            f"INCOMPLETE_ACCEPTANCE_GATE_MATRIX:{missing}"
        )

    # Reject gates whose declared observation
    # requirements are below the corresponding
    # frozen statistical engine's minimum.

    policies = document["policies"]

    ic_minimum = policies[
        "information_coefficient"
    ]["parameters"]["min_samples"]

    sharpe_minimum = policies[
        "sharpe"
    ]["parameters"]["min_samples"]

    pbo_parameters = policies[
        "pbo"
    ]["parameters"]

    pbo_minimum = (
        pbo_parameters["block_count"]

        * pbo_parameters["min_samples_per_block"]
    )

    minimums = {
        "pearson_ic": ic_minimum,

        "rank_ic": ic_minimum,

        "psr": sharpe_minimum,

        "dsr": sharpe_minimum,

        "pbo": pbo_minimum,
    }

    for gate in gates:

        required = minimums.get(
            gate.metric,
            1,
        )

        if gate.min_observations < required:

            raise PolicyBindingError(
                f"GATE_BELOW_ENGINE_MINIMUM:{gate.gate_id}"
            )

    return tuple(
        sorted(
            gates,
            key=lambda gate: gate.gate_id,
        )
    )


def bind_research_configuration(
    protocol_payload: bytes,
    *,
    expected_protocol_sha256: str,
) -> BoundResearchConfiguration:
    """Bind a trusted frozen protocol to current engine sources.

    No approval, dataset access or execution occurs here.
    """

    frozen = protocol_module.verify_frozen_protocol(
        protocol_payload,

        expected_sha256=expected_protocol_sha256,
    )

    document: dict[str, Any] = (
        frozen.to_document()
    )

    policies = _bind_policies(
        document
    )

    gates = _bind_gates(
        document
    )

    candidate_ids = tuple(
        sorted(frozen.candidate_ids)
    )

    scopes = tuple(
        sorted(
            EvaluationScope(
                candidate_id=candidate,

                horizon_seconds=horizon,

                cost_scenario_id=scenario,
            )

            for candidate in candidate_ids

            for horizon in HORIZONS

            for scenario in COST_SCENARIOS
        )
    )

    required_gate_count = (
        len(REQUIRED_METRICS)

        * len(HORIZONS)

        * len(COST_SCENARIOS)
    )

    identity = {
        "schema": "PV_QB_POLICY_BINDING_V1",

        "protocol_sha256": (
            frozen.fingerprint_sha256
        ),

        "policies": [
            {
                "name": policy.name,

                "implementation_sha256": (
                    policy.implementation_sha256
                ),

                "parameters_sha256": (
                    policy.parameters_sha256
                ),
            }

            for policy in policies
        ],

        "evaluation_scopes": [
            asdict(scope)
            for scope in scopes
        ],

        "acceptance_gates": [
            asdict(gate)
            for gate in gates
        ],
    }

    return BoundResearchConfiguration(
        experiment_id=frozen.experiment_id,

        protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        binding_sha256=_sha(
            _canonical(identity)
        ),

        dataset_id=document["dataset"][
            "dataset_id"
        ],

        candidate_ids=candidate_ids,

        policies=policies,

        evaluation_scopes=scopes,

        acceptance_gates=gates,

        required_gate_count=required_gate_count,

        actual_gate_count=len(gates),
    )


def materialize_bound_policy(
    configuration: BoundResearchConfiguration,
    name: str,
    *,
    protocol_payload: bytes,
    expected_protocol_sha256: str,
    horizon_seconds: int | None = None,
) -> Any:
    """Reverify the binding before reconstructing a policy."""

    verified = bind_research_configuration(
        protocol_payload,

        expected_protocol_sha256=(
            expected_protocol_sha256
        ),
    )

    if verified != configuration:

        raise PolicyBindingError(
            "BOUND_CONFIGURATION_MISMATCH"
        )

    document = (
        protocol_module.verify_frozen_protocol(
            protocol_payload,

            expected_sha256=(
                expected_protocol_sha256
            ),
        ).to_document()
    )

    for policy_name, module_name, class_name in POLICY_BINDINGS:

        if policy_name != name:

            continue

        if (
            name != "outcome"
            and horizon_seconds is not None
        ):

            raise PolicyBindingError(
                "UNEXPECTED_POLICY_HORIZON"
            )

        return _construct_policy(
            name,
            module_name,
            class_name,

            document["policies"][name]["parameters"],

            horizon_seconds=horizon_seconds,
        )

    raise PolicyBindingError(
        f"UNKNOWN_POLICY:{name}"
    )
