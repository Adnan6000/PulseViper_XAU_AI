
"""
PulseViper Quantum Brain — Phase E.2-A.

Causal multi-timeframe data alignment.

Reuses the existing RegimeContext and CompletedBar
contracts from causal_regime_intelligence.

Provides:
- Explicit M1/M5/M15/H1/H4 feed identities.
- Strict information availability cutoffs.
- Gap-aware completed-bar histories.
- Staleness and warmup diagnostics.
- Deterministic aligned snapshot fingerprints.

Does not acquire market data, aggregate candles,
load research datasets, fit models or authorize trading.
"""

from __future__ import annotations

import hashlib
import importlib
import math

from dataclasses import asdict, dataclass
from typing import Any, Sequence


regime_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.causal_regime_intelligence"
)

protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)


SCHEMA = "PV_QB_MTF_ALIGNMENT_V1"


TIMEFRAMES = (
    ("M1", 60),
    ("M5", 300),
    ("M15", 900),
    ("H1", 3600),
    ("H4", 14400),
)


TIMEFRAME_SECONDS = dict(TIMEFRAMES)


class MultiTimeframeContractError(ValueError):
    """Invalid multi-timeframe data or configuration."""


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        type(value) is not str
        or not value.strip()
        or value != value.strip()
    ):
        raise MultiTimeframeContractError(
            f"INVALID_TEXT:{name}"
        )

    return value


def _integer(
    value: Any,
    name: str,
    *,
    minimum: int = 1,
) -> int:

    if (
        type(value) is not int
        or value < minimum
    ):
        raise MultiTimeframeContractError(
            f"INVALID_INTEGER:{name}"
        )

    return value


def _timestamp(
    value: Any,
    name: str,
) -> int:

    result = _integer(
        value,
        name,
    )

    if result >= 10**14:

        raise MultiTimeframeContractError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return result


def _price(
    value: Any,
    name: str,
) -> float:

    if type(value) not in (int, float):

        raise MultiTimeframeContractError(
            f"INVALID_PRICE:{name}"
        )

    try:

        result = float(value)

    except (
        ValueError,
        TypeError,
        OverflowError,
    ) as exc:

        raise MultiTimeframeContractError(
            f"INVALID_PRICE:{name}"
        ) from exc

    if (
        not math.isfinite(result)
        or result <= 0.0
    ):
        raise MultiTimeframeContractError(
            f"INVALID_PRICE:{name}"
        )

    return result


def _fingerprint(
    document: dict[str, Any],
) -> str:

    payload: bytes = (
        protocol_module.canonical_json_bytes(
            document
        )
    )

    return hashlib.sha256(
        payload
    ).hexdigest()


@dataclass(frozen=True)
class TimeframeFeed:

    timeframe: str

    feed_context_id: str

    def __post_init__(self) -> None:

        if self.timeframe not in TIMEFRAME_SECONDS:

            raise MultiTimeframeContractError(
                "UNSUPPORTED_TIMEFRAME"
            )

        _text(
            self.feed_context_id,
            "feed_context_id",
        )


@dataclass(frozen=True)
class MultiTimeframeContext:
    """Shared broker identity with independently
    declared native timeframe feed identities.
    """

    broker_id: str

    server_id: str

    symbol: str

    specification_id: str

    timestamp_authority_id: str

    feeds: tuple[
        TimeframeFeed, ...
    ]

    def __post_init__(self) -> None:

        for name in (
            "broker_id",
            "server_id",
            "symbol",
            "specification_id",
            "timestamp_authority_id",
        ):

            _text(
                getattr(self, name),
                name,
            )

        if type(self.feeds) is not tuple:

            raise MultiTimeframeContractError(
                "FEEDS_MUST_BE_IMMUTABLE_TUPLE"
            )

        for feed in self.feeds:

            if not isinstance(
                feed,
                TimeframeFeed,
            ):

                raise MultiTimeframeContractError(
                    "INVALID_TIMEFRAME_FEED"
                )

        actual = tuple(
            feed.timeframe

            for feed in self.feeds
        )

        expected = tuple(
            name

            for name, _ in TIMEFRAMES
        )

        if actual != expected:

            raise MultiTimeframeContractError(
                "INCOMPLETE_OR_UNORDERED_TIMEFRAME_FEEDS"
            )

    def regime_context(
        self,
        timeframe: str,
    ) -> Any:

        for feed in self.feeds:

            if feed.timeframe != timeframe:

                continue

            return regime_module.RegimeContext(
                broker_id=self.broker_id,

                server_id=self.server_id,

                symbol=self.symbol,

                specification_id=(
                    self.specification_id
                ),

                feed_context_id=(
                    feed.feed_context_id
                ),

                timestamp_authority_id=(
                    self.timestamp_authority_id
                ),

                timeframe_seconds=(
                    TIMEFRAME_SECONDS[timeframe]
                ),
            )

        raise MultiTimeframeContractError(
            "UNDECLARED_TIMEFRAME"
        )

    @property
    def fingerprint_sha256(self) -> str:

        return _fingerprint({
            "schema": SCHEMA,

            "context": asdict(self),
        })


@dataclass(frozen=True)
class TimeframeHistoryPolicy:

    timeframe: str

    minimum_contiguous_bars: int

    maximum_history_bars: int

    maximum_bar_age_periods: int

    def __post_init__(self) -> None:

        if self.timeframe not in TIMEFRAME_SECONDS:

            raise MultiTimeframeContractError(
                "UNSUPPORTED_TIMEFRAME"
            )

        for name in (
            "minimum_contiguous_bars",
            "maximum_history_bars",
            "maximum_bar_age_periods",
        ):

            _integer(
                getattr(self, name),

                name,
            )

        if (
            self.minimum_contiguous_bars
            > self.maximum_history_bars
        ):

            raise MultiTimeframeContractError(
                "MINIMUM_EXCEEDS_HISTORY_LIMIT"
            )

        if self.maximum_history_bars > 100_000:

            raise MultiTimeframeContractError(
                "HISTORY_LIMIT_EXCEEDED"
            )


def default_history_policies() -> tuple[
    TimeframeHistoryPolicy, ...
]:
    """Provisional engineering defaults.

    These are not optimized research parameters
    or guarantees of model feature sufficiency.
    """

    return tuple(
        TimeframeHistoryPolicy(
            timeframe=name,

            minimum_contiguous_bars=60,

            maximum_history_bars=256,

            maximum_bar_age_periods=2,
        )

        for name, _ in TIMEFRAMES
    )


@dataclass(frozen=True)
class MultiTimeframeAlignmentPolicy:

    histories: tuple[
        TimeframeHistoryPolicy, ...
    ]

    def __post_init__(self) -> None:

        if type(self.histories) is not tuple:

            raise MultiTimeframeContractError(
                "HISTORY_POLICIES_MUST_BE_TUPLE"
            )

        for item in self.histories:

            if not isinstance(
                item,
                TimeframeHistoryPolicy,
            ):

                raise MultiTimeframeContractError(
                    "INVALID_HISTORY_POLICY"
                )

        actual = tuple(
            item.timeframe

            for item in self.histories
        )

        expected = tuple(
            name

            for name, _ in TIMEFRAMES
        )

        if actual != expected:

            raise MultiTimeframeContractError(
                "INCOMPLETE_OR_UNORDERED_HISTORY_POLICIES"
            )

    @property
    def fingerprint_sha256(self) -> str:

        return _fingerprint({
            "schema": SCHEMA,

            "policy": asdict(self),
        })


@dataclass(frozen=True)
class AlignedTimeframeHistory:

    timeframe: str

    timeframe_seconds: int

    eligible_bar_count: int

    contiguous_bar_count: int

    excluded_pre_gap_bar_count: int

    retained_bar_count: int

    latest_bar_close_utc_msc: int | None

    latest_bar_available_utc_msc: int | None

    bar_age_msc: int | None

    maximum_bar_age_msc: int

    minimum_contiguous_bars: int

    ready: bool

    status: str

    bars: tuple[Any, ...]


@dataclass(frozen=True)
class AlignedMultiTimeframeSnapshot:

    schema: str

    context_sha256: str

    policy_sha256: str

    decision_utc_msc: int

    histories: tuple[
        AlignedTimeframeHistory, ...
    ]

    ready_timeframe_count: int

    all_timeframes_ready: bool

    unavailable_timeframes: tuple[
        str, ...
    ]

    latest_input_available_utc_msc: int | None

    snapshot_sha256: str

    status: str

    live_authorized: bool = False

    def history(
        self,
        timeframe: str,
    ) -> AlignedTimeframeHistory:

        for history in self.histories:

            if history.timeframe == timeframe:

                return history

        raise MultiTimeframeContractError(
            "UNDECLARED_TIMEFRAME"
        )


def _normalize_completed_bar(
    bar: Any,
    expected_context: Any,
) -> Any:
    """Reconstruct and revalidate a completed bar.

    Normalizes supported Python scalar values
    for deterministic canonical serialization.
    """

    if not isinstance(
        bar,
        regime_module.CompletedBar,
    ):

        raise MultiTimeframeContractError(
            "COMPLETED_BAR_REQUIRED"
        )

    if bar.context != expected_context:

        raise MultiTimeframeContractError(
            "BAR_CONTEXT_MISMATCH"
        )

    return regime_module.CompletedBar(
        bar_id=_text(
            bar.bar_id,
            "bar_id",
        ),

        context=expected_context,

        open_utc_msc=_timestamp(
            bar.open_utc_msc,
            "bar_open",
        ),

        close_utc_msc=_timestamp(
            bar.close_utc_msc,
            "bar_close",
        ),

        available_utc_msc=_timestamp(
            bar.available_utc_msc,
            "bar_available",
        ),

        open_price=_price(
            bar.open_price,
            "open_price",
        ),

        high_price=_price(
            bar.high_price,
            "high_price",
        ),

        low_price=_price(
            bar.low_price,
            "low_price",
        ),

        close_price=_price(
            bar.close_price,
            "close_price",
        ),

        evidence_id=_text(
            bar.evidence_id,
            "bar_evidence_id",
        ),
    )


def _eligible_history(
    bars: Sequence[Any],
    *,
    expected_context: Any,
    decision_utc_msc: int,
) -> tuple[Any, ...]:

    eligible: list[Any] = []

    seen_ids: set[str] = set()

    seen_starts: set[int] = set()

    for raw_bar in bars:

        if not isinstance(
            raw_bar,
            regime_module.CompletedBar,
        ):

            raise MultiTimeframeContractError(
                "COMPLETED_BAR_REQUIRED"
            )

        available = _timestamp(
            raw_bar.available_utc_msc,

            "bar_available",
        )

        # A bar becoming available exactly at the
        # decision boundary is not eligible.
        #
        # Future observations do not influence
        # the historical snapshot identity.

        if available >= decision_utc_msc:

            continue

        bar = _normalize_completed_bar(
            raw_bar,

            expected_context,
        )

        if bar.close_utc_msc >= decision_utc_msc:

            raise MultiTimeframeContractError(
                "UNCOMPLETED_BAR_AT_DECISION"
            )

        if bar.bar_id in seen_ids:

            raise MultiTimeframeContractError(
                "DUPLICATE_BAR_ID"
            )

        if bar.open_utc_msc in seen_starts:

            raise MultiTimeframeContractError(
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

            raise MultiTimeframeContractError(
                "OVERLAPPING_COMPLETED_BARS"
            )

    return tuple(
        eligible
    )


def _contiguous_suffix(
    bars: tuple[Any, ...],
) -> tuple[Any, ...]:

    if not bars:

        return ()

    start = len(bars) - 1

    while start > 0:

        if (
            bars[start - 1].close_utc_msc

            != bars[start].open_utc_msc
        ):

            break

        start -= 1

    return bars[start:]


def _align_history(
    bars: Sequence[Any],
    *,
    expected_context: Any,
    policy: TimeframeHistoryPolicy,
    decision_utc_msc: int,
) -> AlignedTimeframeHistory:

    eligible = _eligible_history(
        bars,

        expected_context=expected_context,

        decision_utc_msc=decision_utc_msc,
    )

    width = (
        TIMEFRAME_SECONDS[policy.timeframe]
        * 1000
    )

    maximum_age = (
        width
        * policy.maximum_bar_age_periods
    )

    if not eligible:

        return AlignedTimeframeHistory(
            timeframe=policy.timeframe,

            timeframe_seconds=(
                TIMEFRAME_SECONDS[
                    policy.timeframe
                ]
            ),

            eligible_bar_count=0,

            contiguous_bar_count=0,

            excluded_pre_gap_bar_count=0,

            retained_bar_count=0,

            latest_bar_close_utc_msc=None,

            latest_bar_available_utc_msc=None,

            bar_age_msc=None,

            maximum_bar_age_msc=maximum_age,

            minimum_contiguous_bars=(
                policy.minimum_contiguous_bars
            ),

            ready=False,

            status="NO_AVAILABLE_BARS",

            bars=(),
        )

    contiguous = _contiguous_suffix(
        eligible
    )

    retained = contiguous[
        -policy.maximum_history_bars:
    ]

    latest = retained[-1]

    age = (
        decision_utc_msc

        - latest.close_utc_msc
    )

    if age > maximum_age:

        status = "STALE_TIMEFRAME"

        ready = False

    elif (
        len(retained)
        < policy.minimum_contiguous_bars
    ):

        status = (
            "INSUFFICIENT_CONTIGUOUS_HISTORY"
        )

        ready = False

    else:

        status = "READY"

        ready = True

    return AlignedTimeframeHistory(
        timeframe=policy.timeframe,

        timeframe_seconds=(
            TIMEFRAME_SECONDS[
                policy.timeframe
            ]
        ),

        eligible_bar_count=len(
            eligible
        ),

        contiguous_bar_count=len(
            contiguous
        ),

        excluded_pre_gap_bar_count=(
            len(eligible)
            - len(contiguous)
        ),

        retained_bar_count=len(
            retained
        ),

        latest_bar_close_utc_msc=(
            latest.close_utc_msc
        ),

        latest_bar_available_utc_msc=(
            latest.available_utc_msc
        ),

        bar_age_msc=age,

        maximum_bar_age_msc=maximum_age,

        minimum_contiguous_bars=(
            policy.minimum_contiguous_bars
        ),

        ready=ready,

        status=status,

        bars=retained,
    )


class MultiTimeframeAlignmentEngine:
    """Build causal snapshots from supplied bar histories."""

    def __init__(
        self,
        context: MultiTimeframeContext,
        policy: (
            MultiTimeframeAlignmentPolicy | None
        ) = None,
    ) -> None:

        if not isinstance(
            context,
            MultiTimeframeContext,
        ):

            raise MultiTimeframeContractError(
                "INVALID_MTF_CONTEXT"
            )

        self.context = context

        self.policy = (
            policy

            if policy is not None

            else MultiTimeframeAlignmentPolicy(
                histories=(
                    default_history_policies()
                )
            )
        )

        if not isinstance(
            self.policy,
            MultiTimeframeAlignmentPolicy,
        ):

            raise MultiTimeframeContractError(
                "INVALID_MTF_POLICY"
            )

    def align(
        self,
        bars_by_timeframe: dict[
            str,
            Sequence[Any],
        ],
        *,
        decision_utc_msc: int,
    ) -> AlignedMultiTimeframeSnapshot:

        decision = _timestamp(
            decision_utc_msc,

            "decision_utc_msc",
        )

        if not isinstance(
            bars_by_timeframe,
            dict,
        ):

            raise MultiTimeframeContractError(
                "TIMEFRAME_HISTORY_MAPPING_REQUIRED"
            )

        unknown = (
            set(bars_by_timeframe)

            - set(TIMEFRAME_SECONDS)
        )

        if unknown:

            raise MultiTimeframeContractError(
                "UNDECLARED_INPUT_TIMEFRAME"
            )

        histories: list[
            AlignedTimeframeHistory
        ] = []

        for policy in self.policy.histories:

            timeframe = policy.timeframe

            supplied = bars_by_timeframe.get(
                timeframe,

                (),
            )

            if (
                not isinstance(
                    supplied,
                    Sequence,
                )

                or isinstance(
                    supplied,
                    (str, bytes),
                )
            ):

                raise MultiTimeframeContractError(
                    "INVALID_TIMEFRAME_HISTORY_SEQUENCE"
                )

            history = _align_history(
                supplied,

                expected_context=(
                    self.context.regime_context(
                        timeframe
                    )
                ),

                policy=policy,

                decision_utc_msc=decision,
            )

            histories.append(
                history
            )

        result = tuple(
            histories
        )

        ready_count = sum(
            item.ready

            for item in result
        )

        unavailable = tuple(
            item.timeframe

            for item in result

            if not item.ready
        )

        input_available = max(
            (
                bar.available_utc_msc

                for history in result

                for bar in history.bars
            ),

            default=None,
        )

        all_ready = (
            ready_count == len(TIMEFRAMES)
        )

        status = (
            "ALL_TIMEFRAMES_READY"

            if all_ready

            else "INCOMPLETE_TIMEFRAME_CONTEXT"
        )

        context_hash = (
            self.context.fingerprint_sha256
        )

        policy_hash = (
            self.policy.fingerprint_sha256
        )

        identity = {
            "schema": SCHEMA,

            "context_sha256": context_hash,

            "policy_sha256": policy_hash,

            "decision_utc_msc": decision,

            "histories": [
                asdict(history)

                for history in result
            ],

            "ready_timeframe_count": ready_count,

            "all_timeframes_ready": all_ready,

            "unavailable_timeframes": unavailable,

            "latest_input_available_utc_msc": (
                input_available
            ),

            "status": status,

            "live_authorized": False,
        }

        return AlignedMultiTimeframeSnapshot(
            schema=SCHEMA,

            context_sha256=context_hash,

            policy_sha256=policy_hash,

            decision_utc_msc=decision,

            histories=result,

            ready_timeframe_count=ready_count,

            all_timeframes_ready=all_ready,

            unavailable_timeframes=unavailable,

            latest_input_available_utc_msc=(
                input_available
            ),

            snapshot_sha256=_fingerprint(
                identity
            ),

            status=status,
        )

    def align_many(
        self,
        bars_by_timeframe: dict[
            str,
            Sequence[Any],
        ],
        *,
        decision_times_utc_msc: Sequence[int],
    ) -> tuple[
        AlignedMultiTimeframeSnapshot, ...
    ]:
        """Deterministic reference batch implementation.

        Each decision independently applies its
        own historical information cutoff.
        """

        previous = 0

        snapshots: list[
            AlignedMultiTimeframeSnapshot
        ] = []

        for raw_time in decision_times_utc_msc:

            decision = _timestamp(
                raw_time,

                "decision_utc_msc",
            )

            if decision <= previous:

                raise MultiTimeframeContractError(
                    "DECISIONS_NOT_STRICTLY_ORDERED"
                )

            previous = decision

            snapshots.append(
                self.align(
                    bars_by_timeframe,

                    decision_utc_msc=decision,
                )
            )

        return tuple(
            snapshots
        )
