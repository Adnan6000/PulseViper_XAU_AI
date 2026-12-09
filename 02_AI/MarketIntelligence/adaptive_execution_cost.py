
"""
PulseViper Quantum Brain — Phase E.1-C.

Broker-adaptive hypothetical execution-cost accounting.

Supports configurable linear instruments such as XAUUSD.
No broker connection, order execution, or model fitting.
Unknown costs must never be silently replaced with zero.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

import numpy as np


class CostContractError(ValueError):
    """Invalid broker specification or execution-cost input."""


class UnknownCostError(CostContractError):
    """Required cost information is unavailable."""


def _number(
    value: Any,
    name: str,
    *,
    minimum: float | None = None,
) -> float:
    """Validate a finite numerical input."""

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(
            value,
            (int, float, np.integer, np.floating),
        )
    ):
        raise CostContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        )

    result = float(value)

    if not math.isfinite(result):
        raise CostContractError(
            f"NON_FINITE_VALUE:{name}"
        )

    if minimum is not None and result < minimum:
        raise CostContractError(
            f"VALUE_BELOW_MINIMUM:{name}"
        )

    return result


def _positive(
    value: Any,
    name: str,
) -> float:
    result = _number(value, name)

    if result <= 0:
        raise CostContractError(
            f"NON_POSITIVE_VALUE:{name}"
        )

    return result


def _required_cost(
    value: float | None,
    name: str,
    *,
    allow_negative: bool = False,
) -> float:
    """Distinguish unknown costs from confirmed zero costs."""

    if value is None:
        raise UnknownCostError(
            f"UNKNOWN_COST:{name}"
        )

    return _number(
        value,
        name,
        minimum=None if allow_negative else 0.0,
    )


@dataclass(frozen=True)
class BrokerProfile:
    """Verified account and instrument specification.

    Contract size is expressed in instrument units per lot.
    Commission and swap inputs are handled separately.

    Only explicitly linear profit calculation is supported.
    """

    broker_id: str
    server_id: str
    symbol: str

    account_currency: str
    profit_currency: str

    contract_size: float
    point_size: float
    tick_size: float

    volume_min: float
    volume_max: float
    volume_step: float

    calculation_mode: str
    specification_id: str

    def __post_init__(self) -> None:

        for field in (
            "broker_id",
            "server_id",
            "symbol",
            "account_currency",
            "profit_currency",
            "specification_id",
        ):
            value = getattr(self, field)

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise CostContractError(
                    f"MISSING_PROFILE_FIELD:{field}"
                )

        if self.calculation_mode != "LINEAR":
            raise CostContractError(
                "UNSUPPORTED_PROFIT_CALCULATION_MODE"
            )

        for field in (
            "contract_size",
            "point_size",
            "tick_size",
            "volume_min",
            "volume_max",
            "volume_step",
        ):
            _positive(
                getattr(self, field),
                field,
            )

        if self.volume_max < self.volume_min:
            raise CostContractError(
                "INVALID_VOLUME_RANGE"
            )

    def validate_volume(
        self,
        lots: float,
    ) -> float:
        """Reject invalid lot sizes."""

        volume = _positive(lots, "lots")

        if not (
            self.volume_min
            <= volume
            <= self.volume_max
        ):
            raise CostContractError(
                "VOLUME_OUTSIDE_BROKER_LIMITS"
            )

        steps = (
            volume - self.volume_min
        ) / self.volume_step

        if not math.isclose(
            steps,
            round(steps),
            rel_tol=0.0,
            abs_tol=1e-7,
        ):
            raise CostContractError(
                "INVALID_VOLUME_STEP"
            )

        return volume


@dataclass(frozen=True)
class QuotePair:
    """Observed entry and exit bid/ask quotes."""

    entry_bid: float
    entry_ask: float
    exit_bid: float
    exit_ask: float

    def __post_init__(self) -> None:

        for field in (
            "entry_bid",
            "entry_ask",
            "exit_bid",
            "exit_ask",
        ):
            _positive(
                getattr(self, field),
                field,
            )

        if self.entry_ask < self.entry_bid:
            raise CostContractError(
                "INVALID_ENTRY_QUOTE"
            )

        if self.exit_ask < self.exit_bid:
            raise CostContractError(
                "INVALID_EXIT_QUOTE"
            )

    @property
    def entry_spread(self) -> float:
        return self.entry_ask - self.entry_bid

    @property
    def exit_spread(self) -> float:
        return self.exit_ask - self.exit_bid

    @property
    def embedded_spread_price(self) -> float:
        """Spread friction relative to midpoint returns."""

        return (
            self.entry_spread
            + self.exit_spread
        ) / 2.0


@dataclass(frozen=True)
class CostScenario:
    """Explicit hypothetical round-trip cost assumptions.

    Commission:
        Account currency per lot, round trip.

    Slippage:
        Adverse price-unit movement at each leg.

    Swap:
        Signed total holding charge in account currency.
        Negative values represent a holding credit.

    FX:
        Account currency units per profit currency unit.
        Required when currencies differ.
    """

    scenario_id: str

    commission_per_lot_round_trip: float | None = None

    entry_slippage_price: float | None = None
    exit_slippage_price: float | None = None

    buy_swap_charge_account: float | None = None
    sell_swap_charge_account: float | None = None

    fx_profit_to_account: float | None = None

    def __post_init__(self) -> None:

        if (
            not isinstance(self.scenario_id, str)
            or not self.scenario_id.strip()
        ):
            raise CostContractError(
                "MISSING_COST_SCENARIO_ID"
            )

        for field in (
            "commission_per_lot_round_trip",
            "entry_slippage_price",
            "exit_slippage_price",
        ):
            value = getattr(self, field)

            if value is not None:
                _number(
                    value,
                    field,
                    minimum=0.0,
                )

        for field in (
            "buy_swap_charge_account",
            "sell_swap_charge_account",
        ):
            value = getattr(self, field)

            if value is not None:
                _number(value, field)

        if self.fx_profit_to_account is not None:
            _positive(
                self.fx_profit_to_account,
                "fx_profit_to_account",
            )


@dataclass(frozen=True)
class SideCostResult:
    """Hypothetical cost-adjusted outcome for one side."""

    side: str
    quote_return_price: float
    net_return_price: float

    embedded_spread_price: float
    embedded_spread_account: float

    quote_pnl_account: float
    commission_account: float
    slippage_account: float
    swap_charge_account: float

    additional_cost_account: float
    total_friction_account: float
    net_pnl_account: float


@dataclass(frozen=True)
class AdaptiveCostResult:
    """Broker-bound hypothetical outcome accounting."""

    broker_id: str
    server_id: str
    symbol: str
    specification_id: str
    scenario_id: str

    account_currency: str
    lots: float

    entry_spread_price: float
    exit_spread_price: float

    buy: SideCostResult
    sell: SideCostResult

    live_authorized: bool = False


@dataclass(frozen=True)
class DeviationResult:
    """A simulated deviation-policy result.

    Passing this check does not establish a real fill.
    """

    accepted: bool
    status: str

    requested_price: float
    observed_price: float

    deviation_price: float
    allowed_deviation_price: float


def evaluate_deviation(
    *,
    requested_price: float,
    observed_price: float,
    max_deviation_points: int,
    point_size: float,
) -> DeviationResult:
    """Evaluate a hypothetical price-deviation constraint."""

    requested = _positive(
        requested_price,
        "requested_price",
    )

    observed = _positive(
        observed_price,
        "observed_price",
    )

    point = _positive(
        point_size,
        "point_size",
    )

    if (
        isinstance(max_deviation_points, bool)
        or not isinstance(max_deviation_points, int)
        or max_deviation_points < 0
    ):
        raise CostContractError(
            "INVALID_DEVIATION_POINTS"
        )

    allowed = _number(
        max_deviation_points * point,
        "allowed_deviation_price",
    )

    deviation = abs(
        observed - requested
    )

    accepted = (
        deviation <= allowed
        or math.isclose(
            deviation,
            allowed,
            rel_tol=0.0,
            abs_tol=1e-9,
        )
    )

    return DeviationResult(
        accepted=accepted,
        status=(
            "WITHIN_SIMULATED_DEVIATION"
            if accepted
            else "REJECTED_SIMULATED_DEVIATION"
        ),
        requested_price=requested,
        observed_price=observed,
        deviation_price=deviation,
        allowed_deviation_price=allowed,
    )


def _resolve_fx(
    profile: BrokerProfile,
    scenario: CostScenario,
) -> float:
    """Resolve explicit profit-to-account currency conversion."""

    if (
        profile.profit_currency.upper()
        == profile.account_currency.upper()
    ):
        if (
            scenario.fx_profit_to_account is not None
            and scenario.fx_profit_to_account != 1.0
        ):
            raise CostContractError(
                "INVALID_SAME_CURRENCY_FX"
            )

        return 1.0

    if scenario.fx_profit_to_account is None:
        raise UnknownCostError(
            "UNKNOWN_FX_CONVERSION"
        )

    return _positive(
        scenario.fx_profit_to_account,
        "fx_profit_to_account",
    )


class AdaptiveExecutionCost:
    """Calculate broker-specific hypothetical execution costs."""

    def __init__(
        self,
        profile: BrokerProfile,
        scenario: CostScenario,
    ) -> None:

        self.profile = profile
        self.scenario = scenario

    def evaluate(
        self,
        quotes: QuotePair,
        *,
        lots: float,
    ) -> AdaptiveCostResult:
        """Calculate both counterfactual BUY and SELL outcomes."""

        profile = self.profile
        scenario = self.scenario

        volume = profile.validate_volume(
            lots
        )

        fx = _resolve_fx(
            profile,
            scenario,
        )

        multiplier = _positive(
            profile.contract_size
            * volume
            * fx,
            "account_price_multiplier",
        )

        commission_per_lot = _required_cost(
            scenario.commission_per_lot_round_trip,
            "commission",
        )

        entry_slippage = _required_cost(
            scenario.entry_slippage_price,
            "entry_slippage",
        )

        exit_slippage = _required_cost(
            scenario.exit_slippage_price,
            "exit_slippage",
        )

        buy_swap = _required_cost(
            scenario.buy_swap_charge_account,
            "buy_swap",
            allow_negative=True,
        )

        sell_swap = _required_cost(
            scenario.sell_swap_charge_account,
            "sell_swap",
            allow_negative=True,
        )

        commission_account = _number(
            commission_per_lot * volume,
            "commission_account",
        )

        slippage_account = _number(
            (entry_slippage + exit_slippage)
            * multiplier,
            "slippage_account",
        )

        spread_account = _number(
            quotes.embedded_spread_price
            * multiplier,
            "embedded_spread_account",
        )

        def calculate_side(
            side: str,
            quote_return: float,
            swap: float,
        ) -> SideCostResult:

            quote_pnl = _number(
                quote_return * multiplier,
                "quote_pnl_account",
            )

            additional_cost = _number(
                commission_account
                + slippage_account
                + swap,
                "additional_cost_account",
            )

            # Spread is already embedded in quote_return.
            # Only additional costs are deducted here.

            net_pnl = _number(
                quote_pnl - additional_cost,
                "net_pnl_account",
            )

            net_return = _number(
                net_pnl / multiplier,
                "net_return_price",
            )

            total_friction = _number(
                spread_account + additional_cost,
                "total_friction_account",
            )

            return SideCostResult(
                side=side,
                quote_return_price=quote_return,
                net_return_price=net_return,
                embedded_spread_price=(
                    quotes.embedded_spread_price
                ),
                embedded_spread_account=spread_account,
                quote_pnl_account=quote_pnl,
                commission_account=commission_account,
                slippage_account=slippage_account,
                swap_charge_account=swap,
                additional_cost_account=additional_cost,
                total_friction_account=total_friction,
                net_pnl_account=net_pnl,
            )

        buy_quote_return = (
            quotes.exit_bid
            - quotes.entry_ask
        )

        sell_quote_return = (
            quotes.entry_bid
            - quotes.exit_ask
        )

        return AdaptiveCostResult(
            broker_id=profile.broker_id,
            server_id=profile.server_id,
            symbol=profile.symbol,
            specification_id=profile.specification_id,
            scenario_id=scenario.scenario_id,
            account_currency=profile.account_currency,
            lots=volume,
            entry_spread_price=quotes.entry_spread,
            exit_spread_price=quotes.exit_spread,
            buy=calculate_side(
                "BUY",
                buy_quote_return,
                buy_swap,
            ),
            sell=calculate_side(
                "SELL",
                sell_quote_return,
                sell_swap,
            ),
        )


def evaluate_outcome_record(
    outcome: Mapping[str, Any],
    *,
    engine: AdaptiveExecutionCost,
    lots: float,
) -> AdaptiveCostResult | None:
    """Bridge the Phase E.1-B outcome generator to this engine.

    Missing outcomes remain missing.

    Existing nonzero extra costs are rejected to prevent
    accidental double accounting.
    """

    status = outcome.get(
        "outcome_status"
    )

    if status in (
        "MISSING_ENTRY",
        "MISSING_EXIT",
    ):
        return None

    if status != "MATURED":
        raise CostContractError(
            "UNKNOWN_OUTCOME_STATUS"
        )

    existing_cost = _number(
        outcome.get("extra_cost_price"),
        "existing_extra_cost_price",
        minimum=0.0,
    )

    if existing_cost != 0.0:
        raise CostContractError(
            "OUTCOME_ALREADY_COST_ADJUSTED"
        )

    quotes = QuotePair(
        entry_bid=_positive(
            outcome.get("entry_bid"),
            "entry_bid",
        ),
        entry_ask=_positive(
            outcome.get("entry_ask"),
            "entry_ask",
        ),
        exit_bid=_positive(
            outcome.get("exit_bid"),
            "exit_bid",
        ),
        exit_ask=_positive(
            outcome.get("exit_ask"),
            "exit_ask",
        ),
    )

    for name, expected in (
        (
            "R_buy_gross",
            quotes.exit_bid - quotes.entry_ask,
        ),
        (
            "R_sell_gross",
            quotes.entry_bid - quotes.exit_ask,
        ),
    ):
        actual = _number(
            outcome.get(name),
            name,
        )

        if not math.isclose(
            actual,
            expected,
            rel_tol=0.0,
            abs_tol=1e-8,
        ):
            raise CostContractError(
                f"OUTCOME_RETURN_MISMATCH:{name}"
            )

    return engine.evaluate(
        quotes,
        lots=lots,
    )
