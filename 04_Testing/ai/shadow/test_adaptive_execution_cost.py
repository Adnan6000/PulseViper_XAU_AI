
"""Synthetic offline tests for broker-adaptive cost accounting."""

from __future__ import annotations

import importlib
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pandas as pd
import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]

MI_DIR = (
    REPO_ROOT
    / "02_AI"
    / "MarketIntelligence"
)

if str(MI_DIR) not in sys.path:
    sys.path.insert(0, str(MI_DIR))


cost: Any = importlib.import_module(
    "adaptive_execution_cost"
)

outcome_engine: Any = importlib.import_module(
    "multi_horizon_outcome_generator"
)


def make_profile() -> Any:
    """Synthetic linear gold contract."""

    return cost.BrokerProfile(
        broker_id="SYNTHETIC_BROKER_A",
        server_id="SYNTHETIC_SERVER",
        symbol="XAUUSD",
        account_currency="USD",
        profit_currency="USD",
        contract_size=100.0,
        point_size=0.001,
        tick_size=0.001,
        volume_min=0.01,
        volume_max=100.0,
        volume_step=0.01,
        calculation_mode="LINEAR",
        specification_id="synthetic_spec_v1",
    )


def make_scenario() -> Any:
    """Explicit known synthetic execution costs."""

    return cost.CostScenario(
        scenario_id="synthetic_base",
        commission_per_lot_round_trip=6.0,
        entry_slippage_price=0.01,
        exit_slippage_price=0.01,
        buy_swap_charge_account=0.0,
        sell_swap_charge_account=0.0,
    )


def make_quotes() -> Any:

    return cost.QuotePair(
        entry_bid=100.00,
        entry_ask=100.10,
        exit_bid=101.00,
        exit_ask=101.10,
    )


def make_engine() -> Any:

    return cost.AdaptiveExecutionCost(
        make_profile(),
        make_scenario(),
    )


def test_buy_and_sell_accounting() -> None:

    result = make_engine().evaluate(
        make_quotes(),
        lots=0.1,
    )

    assert result.buy.quote_pnl_account == pytest.approx(
        9.0
    )

    assert result.sell.quote_pnl_account == pytest.approx(
        -11.0
    )

    assert result.buy.commission_account == pytest.approx(
        0.6
    )

    assert result.buy.slippage_account == pytest.approx(
        0.2
    )

    assert result.buy.net_pnl_account == pytest.approx(
        8.2
    )

    assert result.sell.net_pnl_account == pytest.approx(
        -11.8
    )


def test_spread_not_deducted_twice() -> None:

    quotes = cost.QuotePair(
        entry_bid=100.0,
        entry_ask=100.1,
        exit_bid=100.0,
        exit_ask=100.1,
    )

    scenario = replace(
        make_scenario(),
        commission_per_lot_round_trip=0.0,
        entry_slippage_price=0.0,
        exit_slippage_price=0.0,
    )

    engine = cost.AdaptiveExecutionCost(
        make_profile(),
        scenario,
    )

    result = engine.evaluate(
        quotes,
        lots=0.1,
    )

    assert result.buy.net_pnl_account == pytest.approx(
        -1.0
    )

    assert result.sell.net_pnl_account == pytest.approx(
        -1.0
    )


def test_dynamic_entry_and_exit_spread() -> None:

    quotes = cost.QuotePair(
        entry_bid=100.0,
        entry_ask=100.1,
        exit_bid=100.8,
        exit_ask=101.1,
    )

    result = make_engine().evaluate(
        quotes,
        lots=0.1,
    )

    assert result.entry_spread_price == pytest.approx(
        0.1
    )

    assert result.exit_spread_price == pytest.approx(
        0.3
    )

    assert result.buy.embedded_spread_price == pytest.approx(
        0.2
    )


def test_different_broker_contract_size() -> None:

    profile = replace(
        make_profile(),
        broker_id="SYNTHETIC_BROKER_B",
        contract_size=10.0,
    )

    engine = cost.AdaptiveExecutionCost(
        profile,
        make_scenario(),
    )

    result = engine.evaluate(
        make_quotes(),
        lots=0.1,
    )

    assert result.broker_id == "SYNTHETIC_BROKER_B"

    assert result.buy.quote_pnl_account == pytest.approx(
        0.9
    )

    assert result.buy.net_pnl_account == pytest.approx(
        0.28
    )


def test_cross_currency_conversion() -> None:

    profile = replace(
        make_profile(),
        account_currency="EUR",
    )

    scenario = replace(
        make_scenario(),
        fx_profit_to_account=0.9,
    )

    engine = cost.AdaptiveExecutionCost(
        profile,
        scenario,
    )

    result = engine.evaluate(
        make_quotes(),
        lots=0.1,
    )

    assert result.account_currency == "EUR"

    assert result.buy.quote_pnl_account == pytest.approx(
        8.1
    )

    assert result.buy.net_pnl_account == pytest.approx(
        7.32
    )


def test_unknown_currency_conversion_rejected() -> None:

    profile = replace(
        make_profile(),
        account_currency="EUR",
    )

    engine = cost.AdaptiveExecutionCost(
        profile,
        make_scenario(),
    )

    with pytest.raises(
        cost.UnknownCostError,
        match="UNKNOWN_FX_CONVERSION",
    ):
        engine.evaluate(
            make_quotes(),
            lots=0.1,
        )


def test_invalid_same_currency_conversion() -> None:

    scenario = replace(
        make_scenario(),
        fx_profit_to_account=0.9,
    )

    engine = cost.AdaptiveExecutionCost(
        make_profile(),
        scenario,
    )

    with pytest.raises(
        cost.CostContractError,
        match="INVALID_SAME_CURRENCY_FX",
    ):
        engine.evaluate(
            make_quotes(),
            lots=0.1,
        )


@pytest.mark.parametrize(
    "field",
    [
        "commission_per_lot_round_trip",
        "entry_slippage_price",
        "exit_slippage_price",
        "buy_swap_charge_account",
        "sell_swap_charge_account",
    ],
)
def test_unknown_cost_not_treated_as_zero(
    field: str,
) -> None:

    scenario = replace(
        make_scenario(),
        **{field: None},
    )

    engine = cost.AdaptiveExecutionCost(
        make_profile(),
        scenario,
    )

    with pytest.raises(
        cost.UnknownCostError,
        match="UNKNOWN_COST",
    ):
        engine.evaluate(
            make_quotes(),
            lots=0.1,
        )


def test_verified_zero_cost_accepted() -> None:

    scenario = cost.CostScenario(
        scenario_id="zero_additional_friction",
        commission_per_lot_round_trip=0.0,
        entry_slippage_price=0.0,
        exit_slippage_price=0.0,
        buy_swap_charge_account=0.0,
        sell_swap_charge_account=0.0,
    )

    engine = cost.AdaptiveExecutionCost(
        make_profile(),
        scenario,
    )

    result = engine.evaluate(
        make_quotes(),
        lots=0.1,
    )

    assert result.buy.additional_cost_account == 0.0

    assert result.buy.net_pnl_account == pytest.approx(
        9.0
    )


def test_swap_charge_and_credit() -> None:

    scenario = replace(
        make_scenario(),
        buy_swap_charge_account=1.0,
        sell_swap_charge_account=-0.5,
    )

    engine = cost.AdaptiveExecutionCost(
        make_profile(),
        scenario,
    )

    result = engine.evaluate(
        make_quotes(),
        lots=0.1,
    )

    assert result.buy.net_pnl_account == pytest.approx(
        7.2
    )

    assert result.sell.net_pnl_account == pytest.approx(
        -11.3
    )


@pytest.mark.parametrize(
    "lots",
    [0.001, 1000.0, 0.015],
)
def test_invalid_volume_rejected(
    lots: float,
) -> None:

    with pytest.raises(
        cost.CostContractError,
    ):
        make_engine().evaluate(
            make_quotes(),
            lots=lots,
        )


def test_unsupported_calculation_mode() -> None:

    with pytest.raises(
        cost.CostContractError,
        match="UNSUPPORTED_PROFIT_CALCULATION_MODE",
    ):
        replace(
            make_profile(),
            calculation_mode="NON_LINEAR",
        )


def test_invalid_quote_geometry() -> None:

    with pytest.raises(
        cost.CostContractError,
        match="INVALID_ENTRY_QUOTE",
    ):
        cost.QuotePair(
            entry_bid=100.1,
            entry_ask=100.0,
            exit_bid=101.0,
            exit_ask=101.1,
        )


def test_negative_slippage_rejected() -> None:

    with pytest.raises(
        cost.CostContractError,
    ):
        replace(
            make_scenario(),
            entry_slippage_price=-0.01,
        )


def test_non_finite_cost_rejected() -> None:

    with pytest.raises(
        cost.CostContractError,
    ):
        replace(
            make_scenario(),
            commission_per_lot_round_trip=float("nan"),
        )


def test_deviation_boundary_accepted() -> None:

    result = cost.evaluate_deviation(
        requested_price=3784.500,
        observed_price=3784.510,
        max_deviation_points=10,
        point_size=0.001,
    )

    assert result.accepted is True

    assert result.allowed_deviation_price == pytest.approx(
        0.01
    )


def test_deviation_limit_exceeded() -> None:

    result = cost.evaluate_deviation(
        requested_price=3784.500,
        observed_price=3784.520,
        max_deviation_points=10,
        point_size=0.001,
    )

    assert result.accepted is False

    assert result.status == (
        "REJECTED_SIMULATED_DEVIATION"
    )


def test_broker_point_size_adaptation() -> None:

    fine = cost.evaluate_deviation(
        requested_price=100.0,
        observed_price=100.05,
        max_deviation_points=10,
        point_size=0.001,
    )

    coarse = cost.evaluate_deviation(
        requested_price=100.0,
        observed_price=100.05,
        max_deviation_points=10,
        point_size=0.01,
    )

    assert fine.accepted is False
    assert coarse.accepted is True


def make_generated_outcome(
    extra_cost_price: float = 0.0,
) -> dict[str, Any]:

    base = 1_796_742_500_000

    snapshots = pd.DataFrame({
        "tick_event_msc": [base],
        "feature_available_utc_msc": [
            base + 1000
        ],
        "prediction_available_utc_msc": [
            base + 2000
        ],
    })

    quotes = pd.DataFrame({
        "time_msc": [
            base + 4000,
            base + 64000,
        ],
        "bid": [
            100.0,
            101.0,
        ],
        "ask": [
            100.1,
            101.1,
        ],
    })

    config = outcome_engine.OutcomeConfig(
        horizon_seconds=60,
        extra_cost_price=extra_cost_price,
    )

    generator = (
        outcome_engine.MultiHorizonOutcomeGenerator(
            config
        )
    )

    result = generator.generate(
        snapshots,
        quotes,
    )

    return dict(
        result.iloc[0].to_dict()
    )


def test_actual_outcome_generator_integration() -> None:

    outcome = make_generated_outcome()

    result = cost.evaluate_outcome_record(
        outcome,
        engine=make_engine(),
        lots=0.1,
    )

    assert result is not None

    assert result.buy.net_return_price == pytest.approx(
        0.82
    )

    assert result.buy.net_pnl_account == pytest.approx(
        8.2
    )

    assert result.live_authorized is False


def test_precharged_outcome_rejected() -> None:

    outcome = make_generated_outcome(
        extra_cost_price=0.02,
    )

    with pytest.raises(
        cost.CostContractError,
        match="OUTCOME_ALREADY_COST_ADJUSTED",
    ):
        cost.evaluate_outcome_record(
            outcome,
            engine=make_engine(),
            lots=0.1,
        )


@pytest.mark.parametrize(
    "status",
    [
        "MISSING_ENTRY",
        "MISSING_EXIT",
    ],
)
def test_missing_outcome_preserved(
    status: str,
) -> None:

    result = cost.evaluate_outcome_record(
        {
            "outcome_status": status,
        },
        engine=make_engine(),
        lots=0.1,
    )

    assert result is None


def test_tampered_outcome_rejected() -> None:

    outcome = make_generated_outcome()

    outcome["R_buy_gross"] = 1000.0

    with pytest.raises(
        cost.CostContractError,
        match="OUTCOME_RETURN_MISMATCH",
    ):
        cost.evaluate_outcome_record(
            outcome,
            engine=make_engine(),
            lots=0.1,
        )


def test_unknown_outcome_status_rejected() -> None:

    with pytest.raises(
        cost.CostContractError,
        match="UNKNOWN_OUTCOME_STATUS",
    ):
        cost.evaluate_outcome_record(
            {
                "outcome_status": "INVALID",
            },
            engine=make_engine(),
            lots=0.1,
        )


def test_cost_stress_reduces_net_outcome() -> None:

    base_result = make_engine().evaluate(
        make_quotes(),
        lots=0.1,
    )

    stress_scenario = replace(
        make_scenario(),
        scenario_id="synthetic_stress",
        commission_per_lot_round_trip=12.0,
        entry_slippage_price=0.03,
        exit_slippage_price=0.03,
    )

    stress_engine = cost.AdaptiveExecutionCost(
        make_profile(),
        stress_scenario,
    )

    stress_result = stress_engine.evaluate(
        make_quotes(),
        lots=0.1,
    )

    assert (
        stress_result.buy.net_pnl_account
        < base_result.buy.net_pnl_account
    )

    assert (
        stress_result.sell.net_pnl_account
        < base_result.sell.net_pnl_account
    )
