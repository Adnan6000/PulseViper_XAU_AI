
"""Synthetic strict research policy binding verification."""

from __future__ import annotations

import hashlib
import importlib
import sys

from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[3]

if str(ROOT) not in sys.path:

    sys.path.insert(
        0,
        str(ROOT),
    )


binding: Any = importlib.import_module(
    "02_AI.MarketIntelligence.research_policy_binding"
)

protocol: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

protocol_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_immutable_research_protocol"
)

ledger_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.persistent_research_trial_ledger"
)

ledger_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_persistent_research_trial_ledger"
)


def make_document() -> dict[str, Any]:

    document = protocol_tests.make_document()

    hashes = binding.inspect_local_policy_sources()

    policies: dict[str, Any] = {}

    for name, module_name, class_name in binding.POLICY_BINDINGS:

        module = importlib.import_module(
            "02_AI.MarketIntelligence."
            + module_name
        )

        policy_class = getattr(
            module,
            class_name,
        )

        parameters = asdict(
            policy_class()
        )

        if name == "outcome":

            del parameters["horizon_seconds"]

        policies[name] = {
            "implementation_sha256": hashes[name],

            "parameters": parameters,
        }

    document["policies"] = policies

    original_gates = document[
        "acceptance_gates"
    ]

    document["acceptance_gates"] = [
        {
            **gate,

            "gate_id": (
                f"{gate['metric']}_"
                f"{horizon}_"
                f"{scenario}"
            ),

            "horizon_seconds": horizon,

            "cost_scenario_id": scenario,

            "min_observations": 300,
        }

        for gate in original_gates

        for horizon in binding.HORIZONS

        for scenario in binding.COST_SCENARIOS
    ]

    return document


def freeze(
    document: dict[str, Any] | None = None,
) -> Any:

    return protocol.freeze_research_protocol(
        make_document()
        if document is None
        else document
    )


def bind(
    document: dict[str, Any] | None = None,
) -> Any:

    frozen = freeze(document)

    return binding.bind_research_configuration(
        frozen.canonical_bytes,

        expected_protocol_sha256=(
            frozen.fingerprint_sha256
        ),
    )


def materialize(
    frozen: Any,
    configuration: Any,
    name: str,
    horizon: int | None = None,
) -> Any:

    return binding.materialize_bound_policy(
        configuration,

        name,

        protocol_payload=frozen.canonical_bytes,

        expected_protocol_sha256=(
            frozen.fingerprint_sha256
        ),

        horizon_seconds=horizon,
    )


def test_complete_policy_binding() -> None:

    result = bind()

    assert len(result.policies) == 7

    assert len(result.candidate_ids) == 2

    assert len(result.evaluation_scopes) == 18

    assert result.required_gate_count == 54

    assert result.actual_gate_count == 54

    assert len(result.binding_sha256) == 64

    assert result.live_authorized is False


def test_binding_is_deterministic() -> None:

    assert bind() == bind()


def test_source_hash_matches_hashlib() -> None:

    hashes = binding.inspect_local_policy_sources()

    for name, module_name, _ in binding.POLICY_BINDINGS:

        path = (
            ROOT

            / "02_AI"

            / "MarketIntelligence"

            / f"{module_name}.py"
        )

        expected = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        assert hashes[name] == expected


@pytest.mark.parametrize(
    "policy_name",
    [
        "outcome",
        "execution_cost",
        "regime",
        "information_coefficient",
        "sharpe",
        "pbo",
        "purged_validation",
    ],
)
def test_wrong_source_hash_rejected(
    policy_name: str,
) -> None:

    document = make_document()

    document["policies"][policy_name][
        "implementation_sha256"
    ] = "f" * 64

    with pytest.raises(
        binding.ImplementationIntegrityError,

        match="IMPLEMENTATION_FINGERPRINT_MISMATCH",
    ):

        bind(document)


def test_source_unavailable_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:

    document = make_document()

    monkeypatch.setattr(
        binding,

        "_implementation_path",

        lambda _: tmp_path / "missing.py",
    )

    with pytest.raises(
        binding.ImplementationIntegrityError,

        match="IMPLEMENTATION_SOURCE_UNAVAILABLE",
    ):

        bind(document)


@pytest.mark.parametrize(
    "policy_name,field",
    [
        ("outcome", "entry_delay_seconds"),

        ("execution_cost", "min_spread_samples"),

        ("regime", "atr_period"),

        ("information_coefficient", "min_samples"),

        ("sharpe", "min_samples"),

        ("pbo", "block_count"),

        ("purged_validation", "min_train_samples"),
    ],
)
def test_missing_policy_field_rejected(
    policy_name: str,
    field: str,
) -> None:

    document = make_document()

    del document["policies"][policy_name][
        "parameters"
    ][field]

    with pytest.raises(
        binding.PolicyBindingError,

        match="POLICY_FIELD_SET_MISMATCH",
    ):

        bind(document)


def test_unknown_policy_field_rejected() -> None:

    document = make_document()

    document["policies"]["regime"][
        "parameters"
    ]["unknown_option"] = True

    with pytest.raises(
        binding.PolicyBindingError,

        match="POLICY_FIELD_SET_MISMATCH",
    ):

        bind(document)


@pytest.mark.parametrize(
    "invalid",
    [True, 14.0, "14"],
)
def test_integer_policy_type_rejected(
    invalid: Any,
) -> None:

    document = make_document()

    document["policies"]["regime"][
        "parameters"
    ]["atr_period"] = invalid

    with pytest.raises(
        binding.PolicyBindingError,

        match="INVALID_POLICY_FIELD_TYPE",
    ):

        bind(document)


def test_boolean_float_policy_rejected() -> None:

    document = make_document()

    document["policies"]["sharpe"][
        "parameters"
    ]["benchmark_sharpe_per_period"] = False

    with pytest.raises(
        binding.PolicyBindingError,

        match="INVALID_POLICY_FIELD_TYPE",
    ):

        bind(document)


@pytest.mark.parametrize(
    "policy_name,field,value",
    [
        ("outcome", "entry_delay_seconds", -1),

        ("execution_cost", "min_spread_samples", 0),

        ("regime", "atr_period", 0),

        ("information_coefficient", "min_samples", 2),

        ("sharpe", "min_samples", 2),

        ("pbo", "block_count", 5),

        ("purged_validation", "min_train_samples", 0),
    ],
)
def test_existing_engine_validator_reused(
    policy_name: str,
    field: str,
    value: Any,
) -> None:

    document = make_document()

    document["policies"][policy_name][
        "parameters"
    ][field] = value

    with pytest.raises(
        binding.PolicyBindingError,

        match="ENGINE_POLICY_REJECTED",
    ):

        bind(document)


def test_outcome_double_cost_rejected() -> None:

    document = make_document()

    document["policies"]["outcome"][
        "parameters"
    ]["extra_cost_price"] = 0.15

    with pytest.raises(
        binding.PolicyBindingError,

        match="OUTCOME_EXTRA_COST_MUST_BE_ZERO",
    ):

        bind(document)


def test_fixed_outcome_horizon_rejected() -> None:

    document = make_document()

    document["policies"]["outcome"][
        "parameters"
    ]["horizon_seconds"] = 60

    with pytest.raises(
        binding.PolicyBindingError,

        match="OUTCOME_HORIZON_MUST_BE_SCOPE_BOUND",
    ):

        bind(document)


def test_incomplete_gate_matrix_rejected() -> None:

    document = make_document()

    document["acceptance_gates"].pop()

    with pytest.raises(
        binding.PolicyBindingError,

        match="INCOMPLETE_ACCEPTANCE_GATE_MATRIX",
    ):

        bind(document)


@pytest.mark.parametrize(
    "metric,minimum",
    [
        ("rank_ic", 29),

        ("psr", 29),

        ("dsr", 29),

        ("pbo", 239),
    ],
)
def test_gate_below_engine_minimum_rejected(
    metric: str,
    minimum: int,
) -> None:

    document = make_document()

    for gate in document["acceptance_gates"]:

        if gate["metric"] == metric:

            gate["min_observations"] = minimum

            break

    with pytest.raises(
        binding.PolicyBindingError,

        match="GATE_BELOW_ENGINE_MINIMUM",
    ):

        bind(document)


def test_exact_engine_minimum_accepted() -> None:

    document = make_document()

    for gate in document["acceptance_gates"]:

        if gate["metric"] == "pbo":

            gate["min_observations"] = 240

    assert bind(
        document
    ).actual_gate_count == 54


def test_optional_pearson_gate_supported() -> None:

    document = make_document()

    document["acceptance_gates"].append({
        "gate_id": "optional_pearson",

        "metric": "pearson_ic",

        "operator": "GE",

        "threshold": 0.01,

        "horizon_seconds": 60,

        "cost_scenario_id": "BASELINE",

        "min_observations": 100,
    })

    result = bind(document)

    assert result.required_gate_count == 54

    assert result.actual_gate_count == 55


def test_gate_matrix_covers_every_scope() -> None:

    configuration = bind()

    for horizon in binding.HORIZONS:

        for scenario in binding.COST_SCENARIOS:

            metrics = {
                gate.metric

                for gate

                in configuration.acceptance_gates

                if gate.horizon_seconds == horizon

                and gate.cost_scenario_id == scenario
            }

            assert metrics == set(
                binding.REQUIRED_METRICS
            )


def test_policy_change_alters_binding() -> None:

    document = make_document()

    original = bind(document)

    document["policies"]["regime"][
        "parameters"
    ]["atr_period"] = 21

    changed = bind(document)

    assert (
        original.binding_sha256

        != changed.binding_sha256
    )


def test_wrong_trusted_protocol_hash_rejected() -> None:

    frozen = freeze()

    with pytest.raises(
        protocol.ProtocolIntegrityError
    ):

        binding.bind_research_configuration(
            frozen.canonical_bytes,

            expected_protocol_sha256="f" * 64,
        )


@pytest.mark.parametrize(
    "horizon",
    [60, 300, 900],
)
def test_materialize_scope_outcome_policy(
    horizon: int,
) -> None:

    frozen = freeze()

    configuration = binding.bind_research_configuration(
        frozen.canonical_bytes,

        expected_protocol_sha256=(
            frozen.fingerprint_sha256
        ),
    )

    policy = materialize(
        frozen,
        configuration,
        "outcome",
        horizon,
    )

    assert policy.horizon_seconds == horizon

    assert policy.extra_cost_price == 0.0


@pytest.mark.parametrize(
    "name",
    [
        "execution_cost",
        "regime",
        "information_coefficient",
        "sharpe",
        "pbo",
        "purged_validation",
    ],
)
def test_materialized_policy_matches_frozen_parameters(
    name: str,
) -> None:

    frozen = freeze()

    configuration = binding.bind_research_configuration(
        frozen.canonical_bytes,

        expected_protocol_sha256=(
            frozen.fingerprint_sha256
        ),
    )

    policy = materialize(
        frozen,
        configuration,
        name,
    )

    expected = frozen.to_document()[
        "policies"
    ][name]["parameters"]

    assert asdict(policy) == expected


def test_invalid_materialization_horizon() -> None:

    frozen = freeze()

    configuration = bind()

    with pytest.raises(
        binding.PolicyBindingError,

        match="INVALID_OUTCOME_SCOPE_HORIZON",
    ):

        materialize(
            frozen,
            configuration,
            "outcome",
            120,
        )


def test_unexpected_horizon_rejected() -> None:

    frozen = freeze()

    configuration = bind()

    with pytest.raises(
        binding.PolicyBindingError,

        match="UNEXPECTED_POLICY_HORIZON",
    ):

        materialize(
            frozen,
            configuration,
            "regime",
            60,
        )


def test_unknown_policy_rejected() -> None:

    frozen = freeze()

    configuration = bind()

    with pytest.raises(
        binding.PolicyBindingError,

        match="UNKNOWN_POLICY",
    ):

        materialize(
            frozen,
            configuration,
            "unknown_policy",
        )


def test_modified_binding_rejected() -> None:

    frozen = freeze()

    configuration = bind()

    modified = replace(
        configuration,

        binding_sha256="f" * 64,
    )

    with pytest.raises(
        binding.PolicyBindingError,

        match="BOUND_CONFIGURATION_MISMATCH",
    ):

        materialize(
            frozen,
            modified,
            "regime",
        )


def test_materialization_rechecks_source_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:

    frozen = freeze()

    configuration = bind()

    monkeypatch.setattr(
        binding,

        "_source_sha256",

        lambda _: "f" * 64,
    )

    with pytest.raises(
        binding.ImplementationIntegrityError,

        match="IMPLEMENTATION_FINGERPRINT_MISMATCH",
    ):

        materialize(
            frozen,
            configuration,
            "regime",
        )


def test_ledger_scope_parity(
    tmp_path: Path,
) -> None:

    document = make_document()

    frozen = freeze(document)

    configuration = bind(document)

    approval = ledger_module.build_approval_bytes(
        protocol_sha256=frozen.fingerprint_sha256,

        authority_id="synthetic_reviewer",

        approved_utc_msc=(
            document["frozen_utc_msc"] + 1000
        ),

        approval_evidence_sha256="a" * 64,
    )

    ledger = (
        ledger_module.PersistentResearchTrialLedger(
            tmp_path / "research.sqlite",

            protocol_payload=frozen.canonical_bytes,

            expected_protocol_sha256=(
                frozen.fingerprint_sha256
            ),

            approval_payload=approval,

            expected_approval_sha256=(
                hashlib.sha256(approval).hexdigest()
            ),

            registry=ledger_tests.make_registry(
                document,
                tmp_path,
            ),

            clock_utc_msc=ledger_tests.FakeClock(),
        )
    )

    bound_scopes = {
        (
            scope.candidate_id,

            scope.horizon_seconds,

            scope.cost_scenario_id,
        )

        for scope in configuration.evaluation_scopes
    }

    ledger_scopes = {
        (
            scope.candidate_id,

            scope.horizon_seconds,

            scope.cost_scenario_id,
        )

        for scope in ledger.declared_scopes
    }

    assert bound_scopes == ledger_scopes

    assert not ledger.path.exists()
