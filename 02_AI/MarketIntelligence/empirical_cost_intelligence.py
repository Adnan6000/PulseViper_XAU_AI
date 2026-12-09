
"""
PulseViper Quantum Brain — Phase E.1-C.3.

Broker-bound empirical execution-cost intelligence.

Research infrastructure only.

Consumes externally authorized quote and execution evidence.
Does not connect to MT5, submit orders, fit models, or
access protected datasets.

Statistical estimates are descriptive and do not guarantee
future execution quality.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math

from dataclasses import asdict, dataclass
from typing import Any, Sequence

import numpy as np


cost_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.adaptive_execution_cost"
)


class EmpiricalCostError(ValueError):
    """Invalid empirical cost evidence or configuration."""


class InsufficientEvidenceError(EmpiricalCostError):
    """Insufficient evidence for the requested estimate."""


def _number(
    value: Any,
    name: str,
    *,
    minimum: float | None = None,
) -> float:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(
            value,
            (int, float, np.integer, np.floating),
        )
    ):
        raise EmpiricalCostError(
            f"INVALID_NUMERIC_VALUE:{name}"
        )

    result = float(value)

    if not math.isfinite(result):
        raise EmpiricalCostError(
            f"NON_FINITE_VALUE:{name}"
        )

    if minimum is not None and result < minimum:
        raise EmpiricalCostError(
            f"VALUE_BELOW_MINIMUM:{name}"
        )

    return result


def _positive(
    value: Any,
    name: str,
) -> float:

    result = _number(value, name)

    if result <= 0:
        raise EmpiricalCostError(
            f"NON_POSITIVE_VALUE:{name}"
        )

    return result


def _timestamp(
    value: Any,
    name: str,
) -> int:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, np.integer))
        or value <= 0
        or value >= 10**14
    ):
        raise EmpiricalCostError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return int(value)


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise EmpiricalCostError(
            f"MISSING_TEXT_FIELD:{name}"
        )

    return value


def _fingerprint(
    document: Any,
) -> str:

    encoded = json.dumps(
        document,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(
        encoded
    ).hexdigest()


@dataclass(frozen=True)
class BrokerCostContext:
    """Identity boundary for all empirical cost observations."""

    broker_id: str
    server_id: str
    symbol: str
    account_context_id: str
    specification_id: str
    account_currency: str

    def __post_init__(self) -> None:

        for field in (
            "broker_id",
            "server_id",
            "symbol",
            "account_context_id",
            "specification_id",
            "account_currency",
        ):
            _text(
                getattr(self, field),
                field,
            )

    @property
    def fingerprint(self) -> str:

        return _fingerprint(
            asdict(self)
        )


@dataclass(frozen=True)
class SpreadObservation:
    """One historical executable-side quote observation."""

    observation_id: str
    context: BrokerCostContext

    event_utc_msc: int
    available_utc_msc: int

    bid: float
    ask: float

    evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.observation_id,
            "observation_id",
        )

        _text(
            self.evidence_id,
            "evidence_id",
        )

        event = _timestamp(
            self.event_utc_msc,
            "event_utc_msc",
        )

        available = _timestamp(
            self.available_utc_msc,
            "available_utc_msc",
        )

        if available < event:
            raise EmpiricalCostError(
                "OBSERVATION_PRECEDES_EVENT"
            )

        bid = _positive(
            self.bid,
            "bid",
        )

        ask = _positive(
            self.ask,
            "ask",
        )

        if ask < bid:
            raise EmpiricalCostError(
                "INVALID_BID_ASK_GEOMETRY"
            )

    @property
    def spread_price(self) -> float:

        return self.ask - self.bid


@dataclass(frozen=True)
class FillObservation:
    """Completed execution evidence for one transaction leg.

    order_side is the actual transaction side:
        BUY or SELL.

    leg identifies whether this transaction opens or closes
    the hypothetical strategy position.

    reference_price must be an executable-side quote
    preserved before the order was submitted.

    Commission is the confirmed monetary charge for
    this leg in account currency, including applicable
    execution fees when supported by the evidence.
    """

    execution_id: str
    context: BrokerCostContext

    order_side: str
    leg: str

    reference_utc_msc: int
    submitted_utc_msc: int
    fill_utc_msc: int
    available_utc_msc: int

    reference_price: float
    fill_price: float

    lots: float

    commission_charge_account: float | None

    evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.execution_id,
            "execution_id",
        )

        _text(
            self.evidence_id,
            "evidence_id",
        )

        if self.order_side not in (
            "BUY",
            "SELL",
        ):
            raise EmpiricalCostError(
                "INVALID_ORDER_SIDE"
            )

        if self.leg not in (
            "ENTRY",
            "EXIT",
        ):
            raise EmpiricalCostError(
                "INVALID_EXECUTION_LEG"
            )

        reference = _timestamp(
            self.reference_utc_msc,
            "reference_utc_msc",
        )

        submitted = _timestamp(
            self.submitted_utc_msc,
            "submitted_utc_msc",
        )

        filled = _timestamp(
            self.fill_utc_msc,
            "fill_utc_msc",
        )

        available = _timestamp(
            self.available_utc_msc,
            "available_utc_msc",
        )

        if not (
            reference
            <= submitted
            <= filled
            <= available
        ):
            raise EmpiricalCostError(
                "NON_CAUSAL_FILL_EVIDENCE"
            )

        _positive(
            self.reference_price,
            "reference_price",
        )

        _positive(
            self.fill_price,
            "fill_price",
        )

        _positive(
            self.lots,
            "lots",
        )

        if self.commission_charge_account is not None:

            _number(
                self.commission_charge_account,
                "commission_charge_account",
                minimum=0.0,
            )

    @property
    def signed_slippage_price(self) -> float:
        """Positive is adverse; negative is favorable."""

        if self.order_side == "BUY":
            return (
                self.fill_price
                - self.reference_price
            )

        return (
            self.reference_price
            - self.fill_price
        )

    @property
    def adverse_slippage_price(self) -> float:

        return max(
            0.0,
            self.signed_slippage_price,
        )

    @property
    def commission_per_lot(self) -> float | None:

        if self.commission_charge_account is None:
            return None

        return _number(
            self.commission_charge_account
            / self.lots,
            "commission_per_lot",
            minimum=0.0,
        )


@dataclass(frozen=True)
class EmpiricalCostPolicy:
    """Explicit research sampling and freshness policy.

    Defaults are provisional engineering requirements.
    They are not statistical sufficiency guarantees.
    """

    spread_lookback_seconds: int = 86_400
    fill_lookback_seconds: int = 2_592_000

    min_spread_samples: int = 100
    min_fill_samples_per_group: int = 30
    min_commission_samples_per_group: int = 30

    max_spread_age_seconds: int = 300
    max_fill_age_seconds: int = 604_800

    max_reference_age_msc: int = 3_000

    def __post_init__(self) -> None:

        for field, value in asdict(self).items():

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value <= 0
            ):
                raise EmpiricalCostError(
                    f"INVALID_POLICY_VALUE:{field}"
                )

        if (
            self.max_spread_age_seconds
            > self.spread_lookback_seconds
        ):
            raise EmpiricalCostError(
                "SPREAD_FRESHNESS_EXCEEDS_LOOKBACK"
            )

        if (
            self.max_fill_age_seconds
            > self.fill_lookback_seconds
        ):
            raise EmpiricalCostError(
                "FILL_FRESHNESS_EXCEEDS_LOOKBACK"
            )


@dataclass(frozen=True)
class CostDistribution:
    """Descriptive empirical distribution."""

    sample_count: int

    mean: float
    std: float

    minimum: float
    p50: float
    p90: float
    p95: float
    p99: float
    maximum: float


def summarize_distribution(
    values: Sequence[float],
) -> CostDistribution:

    if len(values) == 0:
        raise InsufficientEvidenceError(
            "EMPTY_DISTRIBUTION"
        )

    validated = [
        _number(value, "distribution_value")
        for value in values
    ]

    array = np.asarray(
        validated,
        dtype=np.float64,
    )

    return CostDistribution(
        sample_count=len(validated),

        mean=_number(
            float(np.mean(array)),
            "distribution_mean",
        ),

        std=_number(
            float(np.std(array, ddof=0)),
            "distribution_std",
        ),

        minimum=float(np.min(array)),

        p50=float(np.quantile(array, 0.50)),
        p90=float(np.quantile(array, 0.90)),
        p95=float(np.quantile(array, 0.95)),
        p99=float(np.quantile(array, 0.99)),

        maximum=float(np.max(array)),
    )


@dataclass(frozen=True)
class FillCostGroup:
    """Separate evidence for one leg and transaction side."""

    leg: str
    order_side: str

    signed_slippage: CostDistribution

    adverse_slippage: CostDistribution

    commission_per_lot: CostDistribution | None

    latest_fill_utc_msc: int


@dataclass(frozen=True)
class EmpiricalCostEstimate:
    """Causal cost estimate for one broker/account context."""

    context: BrokerCostContext

    as_of_utc_msc: int
    expires_utc_msc: int

    estimate_id: str

    spread: CostDistribution

    groups: tuple[FillCostGroup, ...]

    missing_groups: tuple[str, ...]

    commission_complete: bool

    status: str

    live_authorized: bool = False

    def get_group(
        self,
        leg: str,
        order_side: str,
    ) -> FillCostGroup:

        for group in self.groups:

            if (
                group.leg == leg
                and group.order_side == order_side
            ):
                return group

        raise InsufficientEvidenceError(
            f"MISSING_FILL_GROUP:{leg}:{order_side}"
        )


class EmpiricalCostIntelligence:
    """Generate causal empirical execution-cost estimates."""

    REQUIRED_GROUPS = (
        ("ENTRY", "BUY"),
        ("ENTRY", "SELL"),
        ("EXIT", "BUY"),
        ("EXIT", "SELL"),
    )

    def __init__(
        self,
        context: BrokerCostContext,
        policy: EmpiricalCostPolicy | None = None,
    ) -> None:

        self.context = context

        self.policy = (
            policy
            if policy is not None
            else EmpiricalCostPolicy()
        )

    def estimate(
        self,
        *,
        spread_observations: Sequence[SpreadObservation],
        fill_observations: Sequence[FillObservation],
        as_of_utc_msc: int,
    ) -> EmpiricalCostEstimate:

        as_of = _timestamp(
            as_of_utc_msc,
            "as_of_utc_msc",
        )

        policy = self.policy

        spread_cutoff = (
            as_of
            - policy.spread_lookback_seconds * 1000
        )

        fill_cutoff = (
            as_of
            - policy.fill_lookback_seconds * 1000
        )

        eligible_spreads: list[
            SpreadObservation
        ] = []

        spread_ids: set[str] = set()
        spread_times: set[int] = set()

        for observation in spread_observations:

            # Strictly prior availability avoids ambiguous
            # same-millisecond decision ordering.
            if observation.available_utc_msc >= as_of:
                continue

            if observation.event_utc_msc < spread_cutoff:
                continue

            if observation.context != self.context:
                raise EmpiricalCostError(
                    "SPREAD_BROKER_CONTEXT_MISMATCH"
                )

            if observation.observation_id in spread_ids:
                raise EmpiricalCostError(
                    "DUPLICATE_SPREAD_OBSERVATION"
                )

            if observation.event_utc_msc in spread_times:
                raise EmpiricalCostError(
                    "DUPLICATE_SPREAD_TIMESTAMP"
                )

            spread_ids.add(
                observation.observation_id
            )

            spread_times.add(
                observation.event_utc_msc
            )

            eligible_spreads.append(
                observation
            )

        if (
            len(eligible_spreads)
            < policy.min_spread_samples
        ):
            raise InsufficientEvidenceError(
                "INSUFFICIENT_SPREAD_EVIDENCE"
            )

        eligible_spreads.sort(
            key=lambda item: (
                item.event_utc_msc,
                item.observation_id,
            )
        )

        latest_spread = (
            eligible_spreads[-1].event_utc_msc
        )

        spread_expiry = (
            latest_spread
            + policy.max_spread_age_seconds * 1000
        )

        if as_of >= spread_expiry:
            raise InsufficientEvidenceError(
                "STALE_SPREAD_EVIDENCE"
            )

        spread_distribution = summarize_distribution([
            observation.spread_price
            for observation in eligible_spreads
        ])

        grouped: dict[
            tuple[str, str],
            list[FillObservation],
        ] = {
            key: []
            for key in self.REQUIRED_GROUPS
        }

        fill_ids: set[str] = set()

        for observation in fill_observations:

            if observation.available_utc_msc >= as_of:
                continue

            if observation.fill_utc_msc < fill_cutoff:
                continue

            if observation.context != self.context:
                raise EmpiricalCostError(
                    "FILL_BROKER_CONTEXT_MISMATCH"
                )

            if observation.execution_id in fill_ids:
                raise EmpiricalCostError(
                    "DUPLICATE_FILL_OBSERVATION"
                )

            fill_ids.add(
                observation.execution_id
            )

            reference_age = (
                observation.submitted_utc_msc
                - observation.reference_utc_msc
            )

            if (
                reference_age
                > policy.max_reference_age_msc
            ):
                raise EmpiricalCostError(
                    "STALE_EXECUTION_REFERENCE"
                )

            key = (
                observation.leg,
                observation.order_side,
            )

            grouped[key].append(
                observation
            )

        groups: list[FillCostGroup] = []

        missing_groups: list[str] = []

        commission_complete = True

        expiry = spread_expiry

        accepted_fills: list[
            FillObservation
        ] = []

        for leg, side in self.REQUIRED_GROUPS:

            observations = grouped[
                (leg, side)
            ]

            group_name = f"{leg}:{side}"

            if (
                len(observations)
                < policy.min_fill_samples_per_group
            ):
                missing_groups.append(
                    group_name
                )

                commission_complete = False

                continue

            observations.sort(
                key=lambda item: (
                    item.fill_utc_msc,
                    item.execution_id,
                )
            )

            latest_fill = (
                observations[-1].fill_utc_msc
            )

            group_expiry = (
                latest_fill
                + policy.max_fill_age_seconds * 1000
            )

            if as_of >= group_expiry:

                missing_groups.append(
                    group_name
                )

                commission_complete = False

                continue

            # The estimate must expire if rolling-window
            # membership changes.
            group_window_expiry = (
                observations[0].fill_utc_msc
                + policy.fill_lookback_seconds * 1000
                + 1
            )

            expiry = min(
                expiry,
                group_expiry,
                group_window_expiry,
            )

            commission_values: list[float] = []

            latest_commission: int | None = None

            for observation in observations:

                commission = (
                    observation.commission_per_lot
                )

                if commission is not None:

                    commission_values.append(
                        commission
                    )

                    latest_commission = (
                        observation.fill_utc_msc
                    )

            commission_distribution = None

            if (
                len(commission_values)
                >= policy.min_commission_samples_per_group
                and latest_commission is not None
                and as_of < (
                    latest_commission
                    + policy.max_fill_age_seconds * 1000
                )
            ):
                commission_distribution = (
                    summarize_distribution(
                        commission_values
                    )
                )

                expiry = min(
                    expiry,
                    latest_commission
                    + policy.max_fill_age_seconds * 1000,
                )

            else:
                commission_complete = False

            group = FillCostGroup(
                leg=leg,
                order_side=side,

                signed_slippage=summarize_distribution([
                    observation.signed_slippage_price
                    for observation in observations
                ]),

                adverse_slippage=summarize_distribution([
                    observation.adverse_slippage_price
                    for observation in observations
                ]),

                commission_per_lot=(
                    commission_distribution
                ),

                latest_fill_utc_msc=latest_fill,
            )

            groups.append(group)

            accepted_fills.extend(
                observations
            )

        spread_window_expiry = (
            eligible_spreads[0].event_utc_msc
            + policy.spread_lookback_seconds * 1000
            + 1
        )

        expiry = min(
            expiry,
            spread_window_expiry,
        )

        status = (
            "COMPLETE_EXECUTION_EVIDENCE"
            if (
                not missing_groups
                and commission_complete
            )
            else "PARTIAL_EXECUTION_EVIDENCE"
        )

        estimate_id = _fingerprint({
            "schema": "PV_EMPIRICAL_COST_V1",
            "context": asdict(self.context),
            "policy": asdict(policy),
            "as_of": as_of,
            "spread_evidence": [
                asdict(item)
                for item in eligible_spreads
            ],
            "fill_evidence": [
                asdict(item)
                for item in accepted_fills
            ],
            "missing_groups": missing_groups,
            "expires": expiry,
        })

        return EmpiricalCostEstimate(
            context=self.context,

            as_of_utc_msc=as_of,

            expires_utc_msc=expiry,

            estimate_id=estimate_id,

            spread=spread_distribution,

            groups=tuple(groups),

            missing_groups=tuple(
                missing_groups
            ),

            commission_complete=(
                commission_complete
            ),

            status=status,
        )


def _select_percentile(
    distribution: CostDistribution,
    scenario: str,
) -> float:

    if scenario == "BASELINE":
        return distribution.p50

    if scenario == "CONSERVATIVE":
        return distribution.p90

    if scenario == "STRESS":
        return distribution.p95

    raise EmpiricalCostError(
        "UNKNOWN_COST_SCENARIO"
    )


def build_cost_scenario(
    estimate: EmpiricalCostEstimate,
    *,
    expected_context: BrokerCostContext,
    decision_utc_msc: int,
    scenario: str,
    buy_swap_charge_account: float | None,
    sell_swap_charge_account: float | None,
    fx_profit_to_account: float | None = None,
) -> Any:
    """Build a conservative side-independent cost scenario.

    The existing adaptive engine accepts a single entry
    and exit slippage assumption for both strategy sides.

    Therefore use the higher estimate across BUY and SELL
    for each transaction leg.

    Spread estimates are not charged again because the
    outcome generator already incorporates bid/ask spread.
    """

    decision = _timestamp(
        decision_utc_msc,
        "decision_utc_msc",
    )

    if scenario not in (
        "BASELINE",
        "CONSERVATIVE",
        "STRESS",
    ):
        raise EmpiricalCostError(
            "UNKNOWN_COST_SCENARIO"
        )

    if estimate.context != expected_context:
        raise EmpiricalCostError(
            "ESTIMATE_BROKER_CONTEXT_MISMATCH"
        )

    if decision < estimate.as_of_utc_msc:
        raise EmpiricalCostError(
            "ESTIMATE_NOT_YET_AVAILABLE"
        )

    if decision >= estimate.expires_utc_msc:
        raise InsufficientEvidenceError(
            "COST_ESTIMATE_EXPIRED"
        )

    if (
        estimate.status
        != "COMPLETE_EXECUTION_EVIDENCE"
        or estimate.missing_groups
        or not estimate.commission_complete
    ):
        raise InsufficientEvidenceError(
            "INCOMPLETE_EXECUTION_COST_EVIDENCE"
        )

    if (
        buy_swap_charge_account is None
        or sell_swap_charge_account is None
    ):
        raise InsufficientEvidenceError(
            "UNKNOWN_HOLDING_CHARGES"
        )

    entry_buy = estimate.get_group(
        "ENTRY",
        "BUY",
    )

    entry_sell = estimate.get_group(
        "ENTRY",
        "SELL",
    )

    exit_buy = estimate.get_group(
        "EXIT",
        "BUY",
    )

    exit_sell = estimate.get_group(
        "EXIT",
        "SELL",
    )

    entry_slippage = max(
        _select_percentile(
            entry_buy.adverse_slippage,
            scenario,
        ),
        _select_percentile(
            entry_sell.adverse_slippage,
            scenario,
        ),
    )

    exit_slippage = max(
        _select_percentile(
            exit_buy.adverse_slippage,
            scenario,
        ),
        _select_percentile(
            exit_sell.adverse_slippage,
            scenario,
        ),
    )

    def commission_for(
        group: FillCostGroup,
    ) -> float:

        distribution = group.commission_per_lot

        if distribution is None:
            raise InsufficientEvidenceError(
                "UNKNOWN_COMMISSION_DISTRIBUTION"
            )

        return _select_percentile(
            distribution,
            scenario,
        )

    buy_round_trip_commission = (
        commission_for(entry_buy)
        + commission_for(exit_sell)
    )

    sell_round_trip_commission = (
        commission_for(entry_sell)
        + commission_for(exit_buy)
    )

    commission = max(
        buy_round_trip_commission,
        sell_round_trip_commission,
    )

    return cost_module.CostScenario(
        scenario_id=(
            f"{estimate.estimate_id}:{scenario}"
        ),

        commission_per_lot_round_trip=commission,

        entry_slippage_price=entry_slippage,

        exit_slippage_price=exit_slippage,

        buy_swap_charge_account=(
            buy_swap_charge_account
        ),

        sell_swap_charge_account=(
            sell_swap_charge_account
        ),

        fx_profit_to_account=(
            fx_profit_to_account
        ),
    )
