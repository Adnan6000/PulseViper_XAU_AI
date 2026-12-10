
"""
PulseViper Quantum Brain — Phase E.1-E.

Causal market-regime intelligence.

Reuses the existing Core MarketRegimeEngine and adds:

- Strict completed-bar availability validation.
- Broker/feed context isolation.
- Gap-aware rolling histories.
- Spread-based liquidity proxy.
- Causal regime transition confirmation.
- Regime persistence metadata.
- Explicit unknown and stale evidence states.

Research metadata only.

No broker connection, protected dataset access,
model fitting, order execution, or trade authorization.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math

from dataclasses import asdict, dataclass
from typing import Any, Sequence

import numpy as np
import pandas as pd


core_module: Any = importlib.import_module(
    "02_AI.Core.market_regime"
)


SUPPORTED_TIMEFRAMES = (
    60,
    180,
    300,
    900,
    1800,
    3600,
    14400,
)


class RegimeContractError(ValueError):
    """Invalid market-regime evidence or policy."""


def _number(
    value: Any,
    name: str,
    *,
    positive: bool = False,
) -> float:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(
            value,
            (int, float, np.integer, np.floating),
        )
    ):
        raise RegimeContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        )

    try:
        result = float(value)

    except (ValueError, OverflowError) as exc:

        raise RegimeContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        ) from exc

    if not math.isfinite(result):

        raise RegimeContractError(
            f"NON_FINITE_VALUE:{name}"
        )

    if positive and result <= 0.0:

        raise RegimeContractError(
            f"NON_POSITIVE_VALUE:{name}"
        )

    return result


def _integer(
    value: Any,
    name: str,
    *,
    minimum: int = 1,
) -> int:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, np.integer))
        or value < minimum
    ):
        raise RegimeContractError(
            f"INVALID_INTEGER:{name}"
        )

    return int(value)


def _timestamp(
    value: Any,
    name: str,
) -> int:

    result = _integer(
        value,
        name,
    )

    if result >= 10**14:

        raise RegimeContractError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return result


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise RegimeContractError(
            f"MISSING_TEXT_VALUE:{name}"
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
class RegimeContext:
    """Exact research feed identity."""

    broker_id: str
    server_id: str

    symbol: str

    specification_id: str
    feed_context_id: str

    timestamp_authority_id: str

    timeframe_seconds: int

    def __post_init__(self) -> None:

        for field in (
            "broker_id",
            "server_id",
            "symbol",
            "specification_id",
            "feed_context_id",
            "timestamp_authority_id",
        ):
            _text(
                getattr(self, field),
                field,
            )

        timeframe = _integer(
            self.timeframe_seconds,
            "timeframe_seconds",
        )

        if timeframe not in SUPPORTED_TIMEFRAMES:

            raise RegimeContractError(
                "UNSUPPORTED_TIMEFRAME"
            )


@dataclass(frozen=True)
class CompletedBar:
    """Immutable completed OHLC observation.

    available_utc_msc is when the final bar contents
    became available to the research system.

    This must not be inferred solely from the scheduled
    closing time when actual acquisition timing differs.
    """

    bar_id: str

    context: RegimeContext

    open_utc_msc: int
    close_utc_msc: int

    available_utc_msc: int

    open_price: float
    high_price: float
    low_price: float
    close_price: float

    evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.bar_id,
            "bar_id",
        )

        _text(
            self.evidence_id,
            "evidence_id",
        )

        start = _timestamp(
            self.open_utc_msc,
            "bar_open",
        )

        end = _timestamp(
            self.close_utc_msc,
            "bar_close",
        )

        available = _timestamp(
            self.available_utc_msc,
            "bar_available",
        )

        expected_width = (
            self.context.timeframe_seconds
            * 1000
        )

        if end - start != expected_width:

            raise RegimeContractError(
                "INVALID_BAR_DURATION"
            )

        if available < end:

            raise RegimeContractError(
                "BAR_AVAILABLE_BEFORE_CLOSE"
            )

        open_price = _number(
            self.open_price,
            "open_price",
            positive=True,
        )

        high = _number(
            self.high_price,
            "high_price",
            positive=True,
        )

        low = _number(
            self.low_price,
            "low_price",
            positive=True,
        )

        close = _number(
            self.close_price,
            "close_price",
            positive=True,
        )

        if not (
            low <= min(open_price, close)
            <= max(open_price, close) <= high
        ):
            raise RegimeContractError(
                "INVALID_OHLC_GEOMETRY"
            )


@dataclass(frozen=True)
class RegimeQuote:
    """Quote evidence for a spread-based liquidity proxy."""

    quote_id: str

    context: RegimeContext

    event_utc_msc: int
    available_utc_msc: int

    bid: float
    ask: float

    evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.quote_id,
            "quote_id",
        )

        _text(
            self.evidence_id,
            "evidence_id",
        )

        event = _timestamp(
            self.event_utc_msc,
            "quote_event",
        )

        available = _timestamp(
            self.available_utc_msc,
            "quote_available",
        )

        if available < event:

            raise RegimeContractError(
                "NON_CAUSAL_QUOTE_AVAILABILITY"
            )

        bid = _number(
            self.bid,
            "bid",
            positive=True,
        )

        ask = _number(
            self.ask,
            "ask",
            positive=True,
        )

        if ask < bid:

            raise RegimeContractError(
                "INVALID_BID_ASK_GEOMETRY"
            )

    @property
    def spread_price(self) -> float:

        return self.ask - self.bid


@dataclass(frozen=True)
class RegimePolicy:
    """Provisional engineering policy.

    Thresholds are not fitted or optimized using
    historical economic outcomes.
    """

    atr_period: int = 14

    volatility_lookback: int = 240
    volatility_min_periods: int = 60

    low_volatility_percentile: float = 33.0
    high_volatility_percentile: float = 67.0

    trend_lookback: int = 20

    min_trend_efficiency: float = 0.35
    min_trend_move_atr: float = 1.0

    strength_move_atr_cap: float = 3.0

    transition_confirmation_bars: int = 3

    max_bar_age_periods: int = 2

    spread_lookback_seconds: int = 3600

    min_spread_reference_samples: int = 30

    max_quote_age_seconds: int = 5

    low_spread_ratio: float = 0.75
    high_spread_ratio: float = 1.50

    def __post_init__(self) -> None:

        for field in (
            "atr_period",
            "volatility_lookback",
            "volatility_min_periods",
            "trend_lookback",
            "transition_confirmation_bars",
            "max_bar_age_periods",
            "spread_lookback_seconds",
            "min_spread_reference_samples",
            "max_quote_age_seconds",
        ):
            _integer(
                getattr(self, field),
                field,
            )

        if not (
            2
            <= self.volatility_min_periods
            <= self.volatility_lookback
        ):
            raise RegimeContractError(
                "INVALID_VOLATILITY_LOOKBACK"
            )

        if self.trend_lookback < 2:

            raise RegimeContractError(
                "INVALID_TREND_LOOKBACK"
            )

        low_vol = _number(
            self.low_volatility_percentile,
            "low_volatility_percentile",
        )

        high_vol = _number(
            self.high_volatility_percentile,
            "high_volatility_percentile",
        )

        if not (
            0.0 < low_vol < high_vol < 100.0
        ):
            raise RegimeContractError(
                "INVALID_VOLATILITY_THRESHOLDS"
            )

        efficiency = _number(
            self.min_trend_efficiency,
            "min_trend_efficiency",
        )

        if not 0.0 <= efficiency <= 1.0:

            raise RegimeContractError(
                "INVALID_TREND_EFFICIENCY"
            )

        _number(
            self.min_trend_move_atr,
            "min_trend_move_atr",
            positive=True,
        )

        _number(
            self.strength_move_atr_cap,
            "strength_move_atr_cap",
            positive=True,
        )

        low_spread = _number(
            self.low_spread_ratio,
            "low_spread_ratio",
            positive=True,
        )

        high_spread = _number(
            self.high_spread_ratio,
            "high_spread_ratio",
            positive=True,
        )

        if not (
            low_spread < 1.0 < high_spread
        ):
            raise RegimeContractError(
                "INVALID_SPREAD_THRESHOLDS"
            )

        if (
            self.max_quote_age_seconds
            > self.spread_lookback_seconds
        ):
            raise RegimeContractError(
                "INVALID_QUOTE_FRESHNESS_POLICY"
            )


@dataclass(frozen=True)
class RegimeTransitionState:
    """Descriptive confirmed regime state."""

    raw_state: str

    confirmed_state: str

    candidate_state: str | None

    candidate_run_length: int

    confirmed_age_bars: int

    transition_count: int

    transition_pending: bool


def summarize_transitions(
    states: Sequence[str],
    *,
    confirmation_bars: int,
) -> RegimeTransitionState:
    """Confirm state transitions using completed bars only.

    UNKNOWN resets the confirmed state.

    Confirmation length is a persistence heuristic,
    not a calibrated statistical confidence.
    """

    required = _integer(
        confirmation_bars,
        "confirmation_bars",
    )

    confirmed = "UNKNOWN"

    candidate: str | None = None

    candidate_run = 0

    confirmed_age = 0

    transitions = 0

    raw_state = "UNKNOWN"

    for state in states:

        raw_state = _text(
            state,
            "raw_regime_state",
        )

        if raw_state == "UNKNOWN":

            confirmed = "UNKNOWN"

            candidate = None

            candidate_run = 0

            confirmed_age = 0

            continue

        if confirmed != "UNKNOWN":

            confirmed_age += 1

        if raw_state == confirmed:

            candidate = None

            candidate_run = 0

            continue

        if raw_state == candidate:

            candidate_run += 1

        else:

            candidate = raw_state

            candidate_run = 1

        if candidate_run >= required:

            if confirmed != "UNKNOWN":

                transitions += 1

            confirmed = raw_state

            confirmed_age = 1

            candidate = None

            candidate_run = 0

    return RegimeTransitionState(
        raw_state=raw_state,

        confirmed_state=confirmed,

        candidate_state=candidate,

        candidate_run_length=candidate_run,

        confirmed_age_bars=confirmed_age,

        transition_count=transitions,

        transition_pending=(
            candidate is not None
        ),
    )


@dataclass(frozen=True)
class LiquidityProxy:
    """Spread-based quote-cost conditions, not market depth."""

    state: str

    current_spread_price: float | None

    reference_median_spread: float | None

    spread_ratio: float | None

    spread_to_atr_ratio: float | None

    reference_sample_count: int

    latest_quote_utc_msc: int | None

    status: str


@dataclass(frozen=True)
class RegimeReport:

    context: RegimeContext

    as_of_utc_msc: int

    report_id: str

    core_version: str

    eligible_bar_count: int

    contiguous_bar_count: int

    excluded_pre_gap_bar_count: int

    latest_bar_close_utc_msc: int | None

    bar_age_msc: int | None

    ready: bool

    status: str

    trend: str

    volatility: str

    raw_state: str

    atr_price: float | None

    atr_relative: float | None

    atr_percentile: float | None

    range_atr: float | None

    efficiency: float | None

    directional_move_atr: float | None

    trend_strength: float | None

    utc_time_bucket: str

    transition: RegimeTransitionState

    liquidity: LiquidityProxy

    live_authorized: bool = False


class CausalRegimeIntelligence:
    """Causal completed-bar research wrapper."""

    def __init__(
        self,
        context: RegimeContext,
        policy: RegimePolicy | None = None,
    ) -> None:

        self.context = context

        self.policy = (
            policy
            if policy is not None
            else RegimePolicy()
        )

        self._core: Any = (
            core_module.MarketRegimeEngine(
                atr_period=(
                    self.policy.atr_period
                ),

                volatility_lookback=(
                    self.policy.volatility_lookback
                ),

                volatility_min_periods=(
                    self.policy.volatility_min_periods
                ),

                low_volatility_percentile=(
                    self.policy
                    .low_volatility_percentile
                ),

                high_volatility_percentile=(
                    self.policy
                    .high_volatility_percentile
                ),

                trend_lookback=(
                    self.policy.trend_lookback
                ),

                min_trend_efficiency=(
                    self.policy.min_trend_efficiency
                ),

                min_trend_move_atr=(
                    self.policy.min_trend_move_atr
                ),

                strength_move_atr_cap=(
                    self.policy.strength_move_atr_cap
                ),
            )
        )

    def _eligible_bars(
        self,
        bars: Sequence[CompletedBar],
        as_of: int,
    ) -> list[CompletedBar]:

        eligible: list[
            CompletedBar
        ] = []

        seen_ids: set[str] = set()

        seen_starts: set[int] = set()

        for bar in bars:

            if bar.available_utc_msc >= as_of:

                continue

            if bar.context != self.context:

                raise RegimeContractError(
                    "BAR_CONTEXT_MISMATCH"
                )

            if bar.bar_id in seen_ids:

                raise RegimeContractError(
                    "DUPLICATE_BAR_ID"
                )

            if bar.open_utc_msc in seen_starts:

                raise RegimeContractError(
                    "DUPLICATE_BAR_START"
                )

            seen_ids.add(
                bar.bar_id
            )

            seen_starts.add(
                bar.open_utc_msc
            )

            eligible.append(
                bar
            )

        eligible.sort(
            key=lambda bar: (
                bar.open_utc_msc,
                bar.bar_id,
            )
        )

        for previous, current in zip(
            eligible,
            eligible[1:],
        ):

            if (
                current.open_utc_msc
                < previous.close_utc_msc
            ):
                raise RegimeContractError(
                    "OVERLAPPING_BARS"
                )

        return eligible

    @staticmethod
    def _contiguous_suffix(
        bars: Sequence[CompletedBar],
    ) -> list[CompletedBar]:

        if not bars:

            return []

        start_index = len(bars) - 1

        while start_index > 0:

            previous = bars[
                start_index - 1
            ]

            current = bars[
                start_index
            ]

            if (
                previous.close_utc_msc
                != current.open_utc_msc
            ):

                break

            start_index -= 1

        return list(
            bars[start_index:]
        )

    def _eligible_quotes(
        self,
        quotes: Sequence[RegimeQuote],
        as_of: int,
    ) -> list[RegimeQuote]:

        cutoff = (
            as_of
            - self.policy.spread_lookback_seconds
            * 1000
        )

        eligible: list[
            RegimeQuote
        ] = []

        seen_ids: set[str] = set()

        seen_events: set[int] = set()

        for quote in quotes:

            if quote.available_utc_msc >= as_of:

                continue

            if quote.event_utc_msc < cutoff:

                continue

            if quote.context != self.context:

                raise RegimeContractError(
                    "QUOTE_CONTEXT_MISMATCH"
                )

            if quote.quote_id in seen_ids:

                raise RegimeContractError(
                    "DUPLICATE_QUOTE_ID"
                )

            if quote.event_utc_msc in seen_events:

                raise RegimeContractError(
                    "DUPLICATE_QUOTE_TIMESTAMP"
                )

            seen_ids.add(
                quote.quote_id
            )

            seen_events.add(
                quote.event_utc_msc
            )

            eligible.append(
                quote
            )

        eligible.sort(
            key=lambda quote: (
                quote.event_utc_msc,
                quote.quote_id,
            )
        )

        return eligible

    def _liquidity_proxy(
        self,
        quotes: Sequence[RegimeQuote],
        *,
        as_of: int,
        atr: float | None,
    ) -> LiquidityProxy:

        if not quotes:

            return LiquidityProxy(
                state="UNKNOWN",

                current_spread_price=None,

                reference_median_spread=None,

                spread_ratio=None,

                spread_to_atr_ratio=None,

                reference_sample_count=0,

                latest_quote_utc_msc=None,

                status="QUOTE_EVIDENCE_UNAVAILABLE",
            )

        latest = quotes[-1]

        spread = latest.spread_price

        # Reference excludes the current quote.
        # It must also have been available strictly
        # before the current quote's event time.
        reference = [
            quote.spread_price

            for quote in quotes[:-1]

            if (
                quote.available_utc_msc
                < latest.event_utc_msc
            )
        ]

        count = len(
            reference
        )

        median: float | None = None

        ratio: float | None = None

        spread_atr = (
            spread / atr

            if atr is not None and atr > 0.0

            else None
        )

        state = "UNKNOWN"

        if (
            as_of - latest.event_utc_msc
            > self.policy.max_quote_age_seconds
            * 1000
        ):

            status = "STALE_QUOTE_EVIDENCE"

        elif (
            count
            < self.policy.min_spread_reference_samples
        ):

            status = "INSUFFICIENT_SPREAD_REFERENCE"

        else:

            median = _number(
                float(np.median(reference)),
                "reference_median_spread",
            )

            if median <= 0.0:

                status = "ZERO_REFERENCE_SPREAD"

            else:

                ratio = _number(
                    spread / median,
                    "spread_ratio",
                )

                if ratio <= self.policy.low_spread_ratio:

                    state = "TIGHT"

                elif (
                    ratio
                    >= self.policy.high_spread_ratio
                ):

                    state = "WIDE"

                else:

                    state = "NORMAL"

                status = "DESCRIPTIVE_SPREAD_PROXY"

        return LiquidityProxy(
            state=state,

            current_spread_price=spread,

            reference_median_spread=median,

            spread_ratio=ratio,

            spread_to_atr_ratio=spread_atr,

            reference_sample_count=count,

            latest_quote_utc_msc=(
                latest.event_utc_msc
            ),

            status=status,
        )

    def evaluate(
        self,
        bars: Sequence[CompletedBar],
        quotes: Sequence[RegimeQuote],
        *,
        as_of_utc_msc: int,
    ) -> RegimeReport:

        as_of = _timestamp(
            as_of_utc_msc,
            "as_of",
        )

        eligible_bars = self._eligible_bars(
            bars,
            as_of,
        )

        contiguous = self._contiguous_suffix(
            eligible_bars
        )

        eligible_quotes = self._eligible_quotes(
            quotes,
            as_of,
        )

        ready = False

        status = "BAR_EVIDENCE_UNAVAILABLE"

        trend = "UNKNOWN"

        volatility = "UNKNOWN"

        raw_state = "UNKNOWN"

        atr: float | None = None

        atr_relative: float | None = None

        atr_percentile: float | None = None

        range_atr: float | None = None

        efficiency: float | None = None

        directional_move: float | None = None

        trend_strength: float | None = None

        utc_bucket = "UNKNOWN"

        last_close: int | None = None

        bar_age: int | None = None

        transition = summarize_transitions(
            [],
            confirmation_bars=(
                self.policy
                .transition_confirmation_bars
            ),
        )

        if contiguous:

            latest = contiguous[-1]

            last_close = latest.close_utc_msc

            bar_age = (
                as_of - last_close
            )

            max_age = (
                self.context.timeframe_seconds
                * 1000
                * self.policy.max_bar_age_periods
            )

            if bar_age > max_age:

                status = "STALE_BAR_EVIDENCE"

            else:

                frame = pd.DataFrame({
                    "open": [
                        bar.open_price
                        for bar in contiguous
                    ],

                    "high": [
                        bar.high_price
                        for bar in contiguous
                    ],

                    "low": [
                        bar.low_price
                        for bar in contiguous
                    ],

                    "close": [
                        bar.close_price
                        for bar in contiguous
                    ],

                    "time": pd.to_datetime(
                        [
                            bar.close_utc_msc
                            for bar in contiguous
                        ],
                        unit="ms",
                        utc=True,
                    ),
                })

                # No externally supplied ATR column
                # is permitted through this wrapper.
                generated: Any = (
                    self._core.generate(frame)
                )

                row: Any = generated.iloc[-1]

                if bool(row["regime_ready"]):

                    ready = True

                    status = "CAUSAL_REGIME_METADATA"

                    trend = str(
                        row["regime_trend"]
                    )

                    volatility = str(
                        row["regime_volatility"]
                    )

                    raw_state = str(
                        row["regime_state"]
                    )

                    atr = _number(
                        row["regime_atr"],
                        "atr",
                        positive=True,
                    )

                    atr_relative = _number(
                        atr / latest.close_price,
                        "relative_atr",
                    )

                    atr_percentile = _number(
                        row["regime_atr_percentile"],
                        "atr_percentile",
                    )

                    range_atr = _number(
                        row["regime_range_atr"],
                        "range_atr",
                    )

                    efficiency = _number(
                        row["regime_efficiency"],
                        "efficiency",
                    )

                    directional_move = _number(
                        row[
                            "regime_directional_move_atr"
                        ],
                        "directional_move_atr",
                    )

                    trend_strength = _number(
                        row["regime_trend_strength"],
                        "trend_strength",
                    )

                    utc_bucket = str(
                        row["regime_time_bucket_utc"]
                    )

                    states = [
                        str(state)

                        for state in generated[
                            "regime_state"
                        ].tolist()
                    ]

                    transition = (
                        summarize_transitions(
                            states,

                            confirmation_bars=(
                                self.policy
                                .transition_confirmation_bars
                            ),
                        )
                    )

                else:

                    status = (
                        "INSUFFICIENT_REGIME_HISTORY"
                        "_OR_UNDEFINED_FEATURES"
                    )

        liquidity = self._liquidity_proxy(
            eligible_quotes,

            as_of=as_of,

            atr=atr,
        )

        core_version = str(
            self._core.VERSION
        )

        report_id = _fingerprint({
            "schema": "PV_CAUSAL_REGIME_V1",

            "core_version": core_version,

            "context": asdict(self.context),

            "policy": asdict(self.policy),

            "as_of": as_of,

            "bars": [
                asdict(bar)
                for bar in eligible_bars
            ],

            "quotes": [
                asdict(quote)
                for quote in eligible_quotes
            ],
        })

        return RegimeReport(
            context=self.context,

            as_of_utc_msc=as_of,

            report_id=report_id,

            core_version=core_version,

            eligible_bar_count=len(
                eligible_bars
            ),

            contiguous_bar_count=len(
                contiguous
            ),

            excluded_pre_gap_bar_count=(
                len(eligible_bars)
                - len(contiguous)
            ),

            latest_bar_close_utc_msc=(
                last_close
            ),

            bar_age_msc=bar_age,

            ready=ready,

            status=status,

            trend=trend,

            volatility=volatility,

            raw_state=raw_state,

            atr_price=atr,

            atr_relative=atr_relative,

            atr_percentile=atr_percentile,

            range_atr=range_atr,

            efficiency=efficiency,

            directional_move_atr=(
                directional_move
            ),

            trend_strength=trend_strength,

            utc_time_bucket=utc_bucket,

            transition=transition,

            liquidity=liquidity,
        )
