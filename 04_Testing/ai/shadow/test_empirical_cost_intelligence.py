
"""Synthetic offline empirical execution-cost tests."""

from __future__ import annotations

import importlib
import sys

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(
        0,
        str(REPO_ROOT),
    )


emp: Any = importlib.import_module(
    "02_AI.MarketIntelligence.empirical_cost_intelligence"
)

cost: Any = importlib.import_module(
    "02_AI.MarketIntelligence.adaptive_execution_cost"
)


NOW = 1_796_742_500_000


def make_context() -> Any:

    return emp.BrokerCostContext(
        broker_id="SYNTHETIC_BROKER",
        server_id="SYNTHETIC_SERVER",
        symbol="XAUUSD",
        account_context_id="account_a",
        specification_id="specification_a",
        account_currency="USD",
    )


def make_policy() -> Any:

    return emp.EmpiricalCostPolicy(
        spread_lookback_seconds=3600,
        fill_lookback_seconds=86400,

        min_spread_samples=5,
        min_fill_samples_per_group=3,
        min_commission_samples_per_group=3,

        max_spread_age_seconds=300,
        max_fill_age_seconds=3600,

        max_reference_age_msc=3000,
    )


def make_spreads(
    context: Any = None,
) -> list[Any]:

    if context is None:
        context = make_context()

    observations = []

    for i, spread in enumerate(
        [0.1, 0.2, 0.3, 0.4, 0.5]
    ):
        timestamp = (
            NOW - 10000 + i * 1000
        )

        observations.append(
            emp.SpreadObservation(
                observation_id=f"spread_{i}",
                context=context,

                event_utc_msc=timestamp,

                available_utc_msc=(
                    timestamp + 100
                ),

                bid=100.0,
                ask=100.0 + spread,

                evidence_id=f"quote_evidence_{i}",
            )
        )

    return observations


def make_fills(
    context: Any = None,
) -> list[Any]:

    if context is None:
        context = make_context()

    observations = []

    groups = (
        ("ENTRY", "BUY"),
        ("ENTRY", "SELL"),
        ("EXIT", "BUY"),
        ("EXIT", "SELL"),
    )

    for group_index, (leg, side) in enumerate(
        groups
    ):

        for i, slippage in enumerate(
            [-0.01, 0.02, 0.04]
        ):

            reference_time = (
                NOW
                - 60000
                + group_index * 5000
                + i * 1000
            )

            fill_price = (
                100.0 + slippage
                if side == "BUY"
                else 100.0 - slippage
            )

            observations.append(
                emp.FillObservation(
                    execution_id=(
                        f"{leg}_{side}_{i}"
                    ),

                    context=context,

                    order_side=side,
                    leg=leg,

                    reference_utc_msc=(
                        reference_time
                    ),

                    submitted_utc_msc=(
                        reference_time + 100
                    ),

                    fill_utc_msc=(
                        reference_time + 200
                    ),

                    available_utc_msc=(
                        reference_time + 300
                    ),

                    reference_price=100.0,

                    fill_price=fill_price,

                    lots=0.1,

                    commission_charge_account=0.3,

                    evidence_id=(
                        f"fill_evidence_{leg}_{side}_{i}"
                    ),
                )
            )

    return observations


def make_estimate(
    spreads: list[Any] | None = None,
    fills: list[Any] | None = None,
    context: Any = None,
    as_of: int = NOW,
) -> Any:

    if context is None:
        context = make_context()

    engine = emp.EmpiricalCostIntelligence(
        context,
        make_policy(),
    )

    return engine.estimate(
        spread_observations=(
            make_spreads(context)
            if spreads is None
            else spreads
        ),

        fill_observations=(
            make_fills(context)
            if fills is None
            else fills
        ),

        as_of_utc_msc=as_of,
    )


def make_scenario(
    estimate: Any = None,
    scenario: str = "BASELINE",
    **overrides: Any,
) -> Any:

    if estimate is None:
        estimate = make_estimate()

    options: dict[str, Any] = {
        "expected_context": make_context(),
        "decision_utc_msc": NOW,
        "scenario": scenario,
        "buy_swap_charge_account": 0.0,
        "sell_swap_charge_account": 0.0,
    }

    options.update(overrides)

    return emp.build_cost_scenario(
        estimate,
        **options,
    )


def test_complete_empirical_estimate() -> None:

    result = make_estimate()

    assert result.status == (
        "COMPLETE_EXECUTION_EVIDENCE"
    )

    assert result.spread.sample_count == 5

    assert len(result.groups) == 4

    assert result.missing_groups == ()

    assert result.commission_complete is True

    assert result.live_authorized is False


def test_spread_percentile_distribution() -> None:

    result = make_estimate()

    assert result.spread.p50 == pytest.approx(
        0.3
    )

    assert result.spread.p90 == pytest.approx(
        0.46
    )

    assert result.spread.p95 == pytest.approx(
        0.48
    )

    assert result.spread.p99 == pytest.approx(
        0.496
    )


def test_signed_buy_slippage() -> None:

    observation = make_fills()[0]

    assert observation.order_side == "BUY"

    assert (
        observation.signed_slippage_price
        == pytest.approx(-0.01)
    )


def test_signed_sell_slippage() -> None:

    observation = make_fills()[3]

    assert observation.order_side == "SELL"

    assert (
        observation.signed_slippage_price
        == pytest.approx(-0.01)
    )


def test_favorable_slippage_preserved() -> None:

    group = make_estimate().get_group(
        "ENTRY",
        "BUY",
    )

    assert group.signed_slippage.minimum == pytest.approx(
        -0.01
    )

    assert group.adverse_slippage.minimum == 0.0


def test_commission_normalized_per_lot() -> None:

    observation = make_fills()[0]

    assert observation.commission_per_lot == pytest.approx(
        3.0
    )


def test_round_trip_commission() -> None:

    scenario = make_scenario()

    assert (
        scenario.commission_per_lot_round_trip
        == pytest.approx(6.0)
    )


def test_future_spread_does_not_change_estimate() -> None:

    spreads = make_spreads()

    original = make_estimate(
        spreads=spreads,
    )

    future = replace(
        spreads[0],
        observation_id="future_spread",
        event_utc_msc=NOW + 1000,
        available_utc_msc=NOW + 1100,
        ask=500.0,
    )

    updated = make_estimate(
        spreads=spreads + [future],
    )

    assert (
        original.estimate_id
        == updated.estimate_id
    )


def test_future_fill_availability_excluded() -> None:

    fills = make_fills()

    original = make_estimate(
        fills=fills,
    )

    future = replace(
        fills[0],
        execution_id="future_availability",
        available_utc_msc=NOW + 1000,
        fill_price=500.0,
    )

    updated = make_estimate(
        fills=fills + [future],
    )

    assert (
        original.estimate_id
        == updated.estimate_id
    )


def test_equal_decision_timestamp_excluded() -> None:

    spreads = make_spreads()

    spreads[0] = replace(
        spreads[0],
        available_utc_msc=NOW,
    )

    with pytest.raises(
        emp.InsufficientEvidenceError,
        match="INSUFFICIENT_SPREAD_EVIDENCE",
    ):
        make_estimate(
            spreads=spreads,
        )


def test_old_spread_outside_window_excluded() -> None:

    spreads = make_spreads()

    old = replace(
        spreads[0],
        observation_id="old_spread",
        event_utc_msc=NOW - 4000000,
        available_utc_msc=NOW - 3999000,
        ask=500.0,
    )

    original = make_estimate(
        spreads=spreads,
    )

    updated = make_estimate(
        spreads=spreads + [old],
    )

    assert (
        original.estimate_id
        == updated.estimate_id
    )


def test_insufficient_spread_samples_rejected() -> None:

    with pytest.raises(
        emp.InsufficientEvidenceError,
        match="INSUFFICIENT_SPREAD_EVIDENCE",
    ):
        make_estimate(
            spreads=make_spreads()[:4],
        )


def test_stale_spread_evidence_rejected() -> None:

    spreads = [
        replace(
            item,
            event_utc_msc=(
                item.event_utc_msc - 400000
            ),
            available_utc_msc=(
                item.available_utc_msc - 400000
            ),
        )
        for item in make_spreads()
    ]

    with pytest.raises(
        emp.InsufficientEvidenceError,
        match="STALE_SPREAD_EVIDENCE",
    ):
        make_estimate(
            spreads=spreads,
        )


def test_spread_only_evidence_is_partial() -> None:

    estimate = make_estimate(
        fills=[],
    )

    assert estimate.status == (
        "PARTIAL_EXECUTION_EVIDENCE"
    )

    assert len(estimate.missing_groups) == 4

    assert estimate.commission_complete is False


def test_partial_execution_evidence_blocks_scenario() -> None:

    estimate = make_estimate(
        fills=[],
    )

    with pytest.raises(
        emp.InsufficientEvidenceError,
        match="INCOMPLETE_EXECUTION_COST_EVIDENCE",
    ):
        make_scenario(
            estimate,
        )


def test_unknown_commission_not_zero() -> None:

    fills = make_fills()

    fills[0] = replace(
        fills[0],
        commission_charge_account=None,
    )

    estimate = make_estimate(
        fills=fills,
    )

    assert estimate.commission_complete is False

    with pytest.raises(
        emp.InsufficientEvidenceError,
        match="INCOMPLETE_EXECUTION_COST_EVIDENCE",
    ):
        make_scenario(estimate)


def test_confirmed_zero_commission_supported() -> None:

    fills = [
        replace(
            item,
            commission_charge_account=0.0,
        )
        for item in make_fills()
    ]

    estimate = make_estimate(
        fills=fills,
    )

    scenario = make_scenario(
        estimate,
    )

    assert (
        scenario.commission_per_lot_round_trip
        == 0.0
    )


@pytest.mark.parametrize(
    "field",
    [
        "broker_id",
        "server_id",
        "symbol",
        "account_context_id",
        "specification_id",
        "account_currency",
    ],
)
def test_spread_context_mismatch_rejected(
    field: str,
) -> None:

    spreads = make_spreads()

    different = replace(
        make_context(),
        **{field: "DIFFERENT"},
    )

    spreads[0] = replace(
        spreads[0],
        context=different,
    )

    with pytest.raises(
        emp.EmpiricalCostError,
        match="SPREAD_BROKER_CONTEXT_MISMATCH",
    ):
        make_estimate(
            spreads=spreads,
        )


def test_fill_context_mismatch_rejected() -> None:

    fills = make_fills()

    different = replace(
        make_context(),
        account_context_id="account_b",
    )

    fills[0] = replace(
        fills[0],
        context=different,
    )

    with pytest.raises(
        emp.EmpiricalCostError,
        match="FILL_BROKER_CONTEXT_MISMATCH",
    ):
        make_estimate(
            fills=fills,
        )


def test_duplicate_spread_observation_rejected() -> None:

    spreads = make_spreads()

    with pytest.raises(
        emp.EmpiricalCostError,
        match="DUPLICATE_SPREAD_OBSERVATION",
    ):
        make_estimate(
            spreads=spreads + [spreads[0]],
        )


def test_duplicate_spread_timestamp_rejected() -> None:

    spreads = make_spreads()

    duplicate = replace(
        spreads[0],
        observation_id="duplicate_timestamp",
    )

    with pytest.raises(
        emp.EmpiricalCostError,
        match="DUPLICATE_SPREAD_TIMESTAMP",
    ):
        make_estimate(
            spreads=spreads + [duplicate],
        )


def test_duplicate_fill_rejected() -> None:

    fills = make_fills()

    with pytest.raises(
        emp.EmpiricalCostError,
        match="DUPLICATE_FILL_OBSERVATION",
    ):
        make_estimate(
            fills=fills + [fills[0]],
        )


def test_noncausal_fill_rejected() -> None:

    fill = make_fills()[0]

    with pytest.raises(
        emp.EmpiricalCostError,
        match="NON_CAUSAL_FILL_EVIDENCE",
    ):
        replace(
            fill,
            available_utc_msc=(
                fill.fill_utc_msc - 1
            ),
        )


def test_stale_execution_reference_rejected() -> None:

    fills = make_fills()

    fills[0] = replace(
        fills[0],
        reference_utc_msc=(
            fills[0].submitted_utc_msc - 4000
        ),
    )

    with pytest.raises(
        emp.EmpiricalCostError,
        match="STALE_EXECUTION_REFERENCE",
    ):
        make_estimate(
            fills=fills,
        )


def test_invalid_quote_geometry_rejected() -> None:

    observation = make_spreads()[0]

    with pytest.raises(
        emp.EmpiricalCostError,
        match="INVALID_BID_ASK_GEOMETRY",
    ):
        replace(
            observation,
            ask=99.0,
        )


def test_nonfinite_evidence_rejected() -> None:

    observation = make_fills()[0]

    with pytest.raises(
        emp.EmpiricalCostError,
        match="NON_FINITE_VALUE",
    ):
        replace(
            observation,
            fill_price=float("nan"),
        )


def test_estimate_expiry_enforced() -> None:

    estimate = make_estimate()

    with pytest.raises(
        emp.InsufficientEvidenceError,
        match="COST_ESTIMATE_EXPIRED",
    ):
        make_scenario(
            estimate,
            decision_utc_msc=(
                estimate.expires_utc_msc
            ),
        )


def test_estimate_cannot_be_used_before_creation() -> None:

    estimate = make_estimate()

    with pytest.raises(
        emp.EmpiricalCostError,
        match="ESTIMATE_NOT_YET_AVAILABLE",
    ):
        make_scenario(
            estimate,
            decision_utc_msc=NOW - 1,
        )


def test_estimate_context_binding() -> None:

    different = replace(
        make_context(),
        specification_id="new_specification",
    )

    with pytest.raises(
        emp.EmpiricalCostError,
        match="ESTIMATE_BROKER_CONTEXT_MISMATCH",
    ):
        make_scenario(
            expected_context=different,
        )


def test_unknown_holding_charges_rejected() -> None:

    with pytest.raises(
        emp.InsufficientEvidenceError,
        match="UNKNOWN_HOLDING_CHARGES",
    ):
        make_scenario(
            buy_swap_charge_account=None,
        )


def test_invalid_scenario_rejected() -> None:

    with pytest.raises(
        emp.EmpiricalCostError,
        match="UNKNOWN_COST_SCENARIO",
    ):
        make_scenario(
            scenario="INVALID",
        )


def test_stress_scenarios_are_monotonic() -> None:

    baseline = make_scenario(
        scenario="BASELINE",
    )

    conservative = make_scenario(
        scenario="CONSERVATIVE",
    )

    stress = make_scenario(
        scenario="STRESS",
    )

    assert (
        baseline.entry_slippage_price
        <= conservative.entry_slippage_price
        <= stress.entry_slippage_price
    )

    assert (
        baseline.exit_slippage_price
        <= conservative.exit_slippage_price
        <= stress.exit_slippage_price
    )


def test_estimate_deterministic_under_input_reordering() -> None:

    original = make_estimate()

    updated = make_estimate(
        spreads=list(reversed(make_spreads())),
        fills=list(reversed(make_fills())),
    )

    assert (
        original.estimate_id
        == updated.estimate_id
    )


def test_empirical_scenario_cost_engine_integration() -> None:

    context = make_context()

    profile = cost.BrokerProfile(
        broker_id=context.broker_id,
        server_id=context.server_id,
        symbol=context.symbol,

        account_currency="USD",
        profit_currency="USD",

        contract_size=100.0,
        point_size=0.01,
        tick_size=0.01,

        volume_min=0.01,
        volume_max=100.0,
        volume_step=0.01,

        calculation_mode="LINEAR",

        specification_id=(
            context.specification_id
        ),
    )

    quotes = cost.QuotePair(
        entry_bid=100.0,
        entry_ask=100.1,
        exit_bid=101.0,
        exit_ask=101.1,
    )

    scenario = make_scenario()

    engine = cost.AdaptiveExecutionCost(
        profile,
        scenario,
    )

    result = engine.evaluate(
        quotes,
        lots=0.1,
    )

    assert result.buy.quote_pnl_account == pytest.approx(
        9.0
    )

    assert result.buy.net_pnl_account == pytest.approx(
        8.0
    )

    assert result.sell.net_pnl_account == pytest.approx(
        -12.0
    )

    assert result.live_authorized is False


def test_invalid_policy_rejected() -> None:

    with pytest.raises(
        emp.EmpiricalCostError,
        match="INVALID_POLICY_VALUE",
    ):
        replace(
            make_policy(),
            min_spread_samples=0,
        )


def test_stale_fill_groups_remain_unavailable() -> None:

    fills = [
        replace(
            item,
            reference_utc_msc=(
                item.reference_utc_msc - 4000000
            ),
            submitted_utc_msc=(
                item.submitted_utc_msc - 4000000
            ),
            fill_utc_msc=(
                item.fill_utc_msc - 4000000
            ),
            available_utc_msc=(
                item.available_utc_msc - 4000000
            ),
        )
        for item in make_fills()
    ]

    estimate = make_estimate(
        fills=fills,
    )

    assert len(estimate.missing_groups) == 4

    assert estimate.status == (
        "PARTIAL_EXECUTION_EVIDENCE"
    )
