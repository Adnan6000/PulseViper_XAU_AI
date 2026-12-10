
"""Offline synthetic tests for broker metadata adaptation."""

from __future__ import annotations

import importlib
import sys

from pathlib import Path
from typing import Any

import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


adapter: Any = importlib.import_module(
    "02_AI.MarketIntelligence.broker_metadata_adapter"
)

cost: Any = importlib.import_module(
    "02_AI.MarketIntelligence.adaptive_execution_cost"
)


NOW = 1_796_742_500_000


def account_fixture() -> dict[str, Any]:

    return {
        "company": "SYNTHETIC BROKER A",
        "server": "SYNTHETIC-SERVER",
        "currency": "USD",
        "login": 123456,
        "trade_mode": 0,
    }


def symbol_fixture() -> dict[str, Any]:

    return {
        "name": "XAUUSD.synthetic",
        "currency_base": "XAU",
        "currency_profit": "USD",

        "custom": False,

        "digits": 3,
        "point": 0.001,

        "trade_tick_size": 0.001,
        "trade_contract_size": 100.0,

        "volume_min": 0.01,
        "volume_max": 100.0,
        "volume_step": 0.01,

        "trade_calc_mode": 2,

        "trade_mode": 4,
        "trade_exemode": 2,
        "filling_mode": 3,

        "spread_float": True,

        "swap_mode": 1,
        "swap_long": -2.5,
        "swap_short": 1.25,
        "swap_rollover3days": 3,

        "trade_tick_value": 0.1,
        "trade_tick_value_profit": 0.1,
        "trade_tick_value_loss": 0.1,
    }


def tick_fixture() -> dict[str, Any]:

    return {
        "bid": 3784.44,
        "ask": 3784.58,
        "time_msc": NOW - 100,
    }


class FakeMT5:

    def __init__(self) -> None:

        self.account = account_fixture()
        self.symbol = symbol_fixture()
        self.tick = tick_fixture()

        self.account_calls = 0
        self.symbol_calls = 0
        self.tick_calls = 0

        self.account_after: dict[str, Any] | None = None

        self.symbol_after: dict[str, Any] | None = None

    def account_info(self) -> Any:

        self.account_calls += 1

        if (
            self.account_calls >= 2
            and self.account_after is not None
        ):
            return dict(self.account_after)

        return dict(self.account)

    def symbol_info(
        self,
        symbol: str,
    ) -> Any:

        self.symbol_calls += 1

        if symbol != self.symbol["name"]:
            return None

        if (
            self.symbol_calls >= 2
            and self.symbol_after is not None
        ):
            return dict(self.symbol_after)

        return dict(self.symbol)

    def symbol_info_tick(
        self,
        symbol: str,
    ) -> Any:

        self.tick_calls += 1

        if symbol != self.symbol["name"]:
            return None

        return dict(self.tick)


def make_adapter(
    api: FakeMT5,
    **overrides: Any,
) -> Any:

    options: dict[str, Any] = {
        "timestamp_normalizer": lambda value: value,
        "timestamp_authority_id": "SYNTHETIC_UNIX_UTC",
        "clock_utc_msc": lambda: NOW,
    }

    options.update(overrides)

    return adapter.BrokerMetadataAdapter(
        api,
        **options,
    )


def capture(
    api: FakeMT5 | None = None,
    **overrides: Any,
) -> Any:

    actual_api = (
        FakeMT5()
        if api is None
        else api
    )

    return make_adapter(
        actual_api,
        **overrides,
    ).capture(
        actual_api.symbol["name"]
    )


def test_automatic_broker_detection() -> None:

    snapshot = capture()

    assert snapshot.broker_id == (
        "SYNTHETIC BROKER A"
    )

    assert snapshot.server_id == (
        "SYNTHETIC-SERVER"
    )

    assert snapshot.account_currency == "USD"

    assert snapshot.symbol == "XAUUSD.synthetic"

    assert snapshot.contract_size == 100.0

    assert snapshot.calculation_mode_name == "CFD"


def test_actual_bid_ask_spread() -> None:

    snapshot = capture()

    assert snapshot.spread_price == pytest.approx(
        0.14
    )

    assert snapshot.quote_age_msc == 100

    assert snapshot.floating_spread is True


def test_unknown_costs_remain_unknown() -> None:

    snapshot = capture()

    assert snapshot.commission_status == "UNKNOWN"

    assert snapshot.slippage_status == "UNKNOWN"

    assert snapshot.historical_fx_status == "UNKNOWN"

    assert snapshot.holding_charge_status == "UNKNOWN"

    assert snapshot.live_authorized is False


def test_raw_swap_metadata_preserved() -> None:

    snapshot = capture()

    assert snapshot.swap_mode == 1

    assert snapshot.swap_long_raw == -2.5

    assert snapshot.swap_short_raw == 1.25

    assert snapshot.swap_rollover3days == 3


def test_cost_engine_profile_integration() -> None:

    snapshot = capture()

    profile = snapshot.to_cost_profile()

    scenario = cost.CostScenario(
        scenario_id="synthetic",
        commission_per_lot_round_trip=6.0,
        entry_slippage_price=0.01,
        exit_slippage_price=0.01,
        buy_swap_charge_account=0.0,
        sell_swap_charge_account=0.0,
    )

    engine = cost.AdaptiveExecutionCost(
        profile,
        scenario,
    )

    quotes = cost.QuotePair(
        entry_bid=100.0,
        entry_ask=100.1,
        exit_bid=101.0,
        exit_ask=101.1,
    )

    result = engine.evaluate(
        quotes,
        lots=0.1,
    )

    assert result.buy.net_pnl_account == pytest.approx(
        8.2
    )

    assert result.live_authorized is False


def test_alternative_broker_adaptation() -> None:

    api = FakeMT5()

    api.account["company"] = "BROKER B"
    api.account["server"] = "SERVER B"

    api.symbol["name"] = "GOLD.pro"
    api.symbol["digits"] = 2
    api.symbol["point"] = 0.01
    api.symbol["trade_tick_size"] = 0.01
    api.symbol["trade_contract_size"] = 10.0

    snapshot = capture(api)

    assert snapshot.broker_id == "BROKER B"

    assert snapshot.symbol == "GOLD.pro"

    assert snapshot.point_size == 0.01

    assert snapshot.contract_size == 10.0


def test_account_currency_adaptation() -> None:

    api = FakeMT5()

    api.account["currency"] = "EUR"

    snapshot = capture(api)

    profile = snapshot.to_cost_profile()

    assert profile.account_currency == "EUR"

    assert profile.profit_currency == "USD"


def test_specification_fingerprint_is_stable() -> None:

    first = capture()
    second = capture()

    assert (
        first.specification_id
        == second.specification_id
    )

    assert len(first.specification_id) == 64


def test_spread_change_does_not_change_specification() -> None:

    api = FakeMT5()

    first = capture(api)

    api.tick["ask"] += 0.2

    second = capture(api)

    assert (
        first.specification_id
        == second.specification_id
    )

    assert (
        second.spread_price
        > first.spread_price
    )


def test_contract_change_updates_fingerprint() -> None:

    first = capture()

    api = FakeMT5()

    api.symbol["trade_contract_size"] = 10.0

    second = capture(api)

    assert (
        first.specification_id
        != second.specification_id
    )


def test_account_change_updates_context() -> None:

    first = capture()

    api = FakeMT5()

    api.account["login"] = 999999

    second = capture(api)

    assert (
        first.account_context_id
        != second.account_context_id
    )


def test_account_change_during_capture_rejected() -> None:

    api = FakeMT5()

    api.account_after = dict(api.account)

    api.account_after["login"] = 999999

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="ACCOUNT_CHANGED_DURING_CAPTURE",
    ):
        capture(api)


def test_contract_change_during_capture_rejected() -> None:

    api = FakeMT5()

    api.symbol_after = dict(api.symbol)

    api.symbol_after["trade_contract_size"] = 50.0

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="SYMBOL_SPEC_CHANGED_DURING_CAPTURE",
    ):
        capture(api)


def test_dynamic_tick_value_change_allowed() -> None:

    api = FakeMT5()

    api.symbol_after = dict(api.symbol)

    api.symbol_after["trade_tick_value"] = 0.11

    result = capture(api)

    assert result.tick_value_raw == 0.11


def test_invalid_currency_pair_rejected() -> None:

    api = FakeMT5()

    api.symbol["currency_base"] = "EUR"

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="NOT_VERIFIED_XAUUSD_CURRENCY_PAIR",
    ):
        capture(api)


def test_custom_symbol_rejected() -> None:

    api = FakeMT5()

    api.symbol["custom"] = True

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="CUSTOM_SYMBOL_NOT_SUPPORTED",
    ):
        capture(api)


@pytest.mark.parametrize(
    "mode",
    [1, 6, 32, 33, 34, 999],
)
def test_unsupported_calculation_mode_rejected(
    mode: int,
) -> None:

    api = FakeMT5()

    api.symbol["trade_calc_mode"] = mode

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="UNSUPPORTED_PROFIT_CALCULATION_MODE",
    ):
        capture(api)


@pytest.mark.parametrize(
    "mode,expected_name",
    [
        (0, "FOREX"),
        (2, "CFD"),
        (3, "CFDINDEX"),
        (4, "CFDLEVERAGE"),
        (5, "FOREX_NO_LEVERAGE"),
    ],
)
def test_supported_linear_modes(
    mode: int,
    expected_name: str,
) -> None:

    api = FakeMT5()

    api.symbol["trade_calc_mode"] = mode

    snapshot = capture(api)

    assert snapshot.calculation_mode == mode

    assert (
        snapshot.calculation_mode_name
        == expected_name
    )

    assert (
        snapshot.to_cost_profile().calculation_mode
        == "LINEAR"
    )


def test_futures_never_enter_linear_cost_profile() -> None:

    from dataclasses import replace

    snapshot = replace(
        capture(),
        calculation_mode=1,
        calculation_mode_name="FUTURES",
    )

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="UNSUPPORTED_OR_INCONSISTENT_PROFIT_CALCULATION_MODE",
    ):
        snapshot.to_cost_profile()


def test_inconsistent_calculation_name_rejected() -> None:

    from dataclasses import replace

    snapshot = replace(
        capture(),
        calculation_mode=2,
        calculation_mode_name="FOREX",
    )

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="UNSUPPORTED_OR_INCONSISTENT_PROFIT_CALCULATION_MODE",
    ):
        snapshot.to_cost_profile()


@pytest.mark.parametrize(
    "field",
    [
        "point",
        "trade_tick_size",
        "trade_contract_size",
        "volume_min",
        "volume_max",
        "volume_step",
    ],
)
def test_invalid_contract_values_rejected(
    field: str,
) -> None:

    api = FakeMT5()

    api.symbol[field] = 0

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="NON_POSITIVE_FIELD",
    ):
        capture(api)


def test_point_digits_mismatch_rejected() -> None:

    api = FakeMT5()

    api.symbol["point"] = 0.01

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="POINT_DIGITS_MISMATCH",
    ):
        capture(api)


def test_invalid_quote_geometry_rejected() -> None:

    api = FakeMT5()

    api.tick["ask"] = api.tick["bid"] - 1.0

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="INVALID_QUOTE_GEOMETRY",
    ):
        capture(api)


def test_stale_quote_rejected() -> None:

    api = FakeMT5()

    api.tick["time_msc"] = NOW - 181_000

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="STALE_QUOTE",
    ):
        capture(api)


def test_future_quote_rejected() -> None:

    api = FakeMT5()

    api.tick["time_msc"] = NOW + 6000

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="FUTURE_QUOTE",
    ):
        capture(api)


def test_verified_timestamp_offset_injection() -> None:

    api = FakeMT5()

    offset = 7_200_000

    api.tick["time_msc"] += offset

    result = capture(
        api,
        timestamp_normalizer=(
            lambda value: value - offset
        ),
        timestamp_authority_id="SYNTHETIC_OFFSET",
    )

    assert result.normalized_tick_time_msc == (
        NOW - 100
    )

    assert result.quote_age_msc == 100


def test_missing_timestamp_authority_rejected() -> None:

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="MISSING_TIMESTAMP_AUTHORITY",
    ):
        make_adapter(
            FakeMT5(),
            timestamp_authority_id="",
        )


def test_backward_clock_rejected() -> None:

    times = iter([
        NOW,
        NOW - 1,
    ])

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="CAPTURE_CLOCK_MOVED_BACKWARD",
    ):
        capture(
            clock_utc_msc=lambda: next(times),
        )


def test_excessive_capture_duration_rejected() -> None:

    times = iter([
        NOW,
        NOW + 11_000,
    ])

    with pytest.raises(
        adapter.BrokerMetadataError,
        match="CAPTURE_DURATION_EXCEEDED",
    ):
        capture(
            clock_utc_msc=lambda: next(times),
        )


def test_read_only_api_calls() -> None:

    api = FakeMT5()

    result = capture(api)

    assert api.account_calls == 2

    assert api.symbol_calls == 2

    assert api.tick_calls == 1

    assert result.live_authorized is False
