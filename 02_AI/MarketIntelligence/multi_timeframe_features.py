
"""
PulseViper Quantum Brain — Phase E.2-B.

Causal multi-timeframe feature engineering.

Produces 28 normalized numerical features for each
of M1, M5, M15, H1 and H4.

Reuses:
- MultiTimeframeAlignmentEngine
- Core MarketRegimeEngine
- Existing CandleFeatures
- Existing TrendFeatures

No dataset reading, market acquisition, model fitting,
feature optimization or live trading authorization.

All feature periods are provisional engineering
definitions, not approved predictive parameters.
"""

from __future__ import annotations

import hashlib
import importlib
import math

from dataclasses import asdict, dataclass
from typing import Any, Sequence

import pandas as pd


alignment_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.multi_timeframe_alignment"
)

protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

core_module: Any = importlib.import_module(
    "02_AI.Core.market_regime"
)

candle_module: Any = importlib.import_module(
    "02_AI.Features.candle_features"
)

trend_module: Any = importlib.import_module(
    "02_AI.Features.trend_features"
)


SCHEMA = "PV_QB_MTF_FEATURES_V1"

FEATURE_VERSION = "1.0.0"

TIMEFRAMES = (
    "M1",
    "M5",
    "M15",
    "H1",
    "H4",
)


FEATURE_NAMES = (
    "return_1",
    "return_5",
    "return_10",
    "return_20",
    "momentum_acceleration",

    "ema20_distance",
    "ema50_distance",
    "ema20_slope",
    "ema50_slope",
    "ema20_50_gap",

    "atr_relative",
    "return_std20",
    "range_atr",
    "atr_percentile",

    "range_position20",
    "distance_high20",
    "distance_low20",
    "range_width20",

    "signed_body_ratio",
    "upper_wick_ratio",
    "lower_wick_ratio",
    "close_location",

    "trend_efficiency",
    "directional_move_atr",
    "trend_strength",
    "regime_trend_direction",
    "regime_volatility_level",
    "regime_ready",
)


ORDERED_FEATURE_NAMES = tuple(
    f"{timeframe.lower()}_{name}"

    for timeframe in TIMEFRAMES

    for name in FEATURE_NAMES
)


FEATURE_COUNT_PER_TIMEFRAME = len(
    FEATURE_NAMES
)

TOTAL_FEATURE_COUNT = len(
    ORDERED_FEATURE_NAMES
)


class MultiTimeframeFeatureError(ValueError):
    """Invalid feature configuration or evidence."""


class FeatureUnavailableError(
    MultiTimeframeFeatureError
):
    """A feature is mathematically unavailable."""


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


def _finite(
    value: Any,
    name: str,
) -> float:

    try:

        result = float(value)

    except (
        TypeError,
        ValueError,
        OverflowError,
    ) as exc:

        raise FeatureUnavailableError(
            f"INVALID_FEATURE_VALUE:{name}"
        ) from exc

    if not math.isfinite(result):

        raise FeatureUnavailableError(
            f"NON_FINITE_FEATURE:{name}"
        )

    return result


def _ratio(
    numerator: Any,
    denominator: Any,
    name: str,
) -> float:

    top = _finite(
        numerator,
        name,
    )

    bottom = _finite(
        denominator,
        name,
    )

    if bottom <= 0.0:

        raise FeatureUnavailableError(
            f"INVALID_DENOMINATOR:{name}"
        )

    return _finite(
        top / bottom,
        name,
    )


@dataclass(frozen=True)
class MultiTimeframeFeaturePolicy:
    """Provisional feature warmup and regime policy."""

    minimum_feature_bars: int = 100

    atr_period: int = 14

    volatility_lookback: int = 60

    volatility_min_periods: int = 30

    low_volatility_percentile: float = 33.0

    high_volatility_percentile: float = 67.0

    trend_lookback: int = 20

    min_trend_efficiency: float = 0.35

    min_trend_move_atr: float = 1.0

    strength_move_atr_cap: float = 3.0

    def __post_init__(self) -> None:

        for name in (
            "minimum_feature_bars",
            "atr_period",
            "volatility_lookback",
            "volatility_min_periods",
            "trend_lookback",
        ):

            value = getattr(
                self,
                name,
            )

            if (
                type(value) is not int
                or value <= 0
            ):

                raise MultiTimeframeFeatureError(
                    f"INVALID_POLICY_INTEGER:{name}"
                )

        for name in (
            "low_volatility_percentile",
            "high_volatility_percentile",
            "min_trend_efficiency",
            "min_trend_move_atr",
            "strength_move_atr_cap",
        ):

            value = getattr(
                self,
                name,
            )

            if (
                type(value) not in (int, float)

                or not math.isfinite(value)
            ):

                raise MultiTimeframeFeatureError(
                    f"INVALID_POLICY_NUMBER:{name}"
                )

        if self.volatility_min_periods < 2:

            raise MultiTimeframeFeatureError(
                "INVALID_VOLATILITY_MIN_PERIODS"
            )

        if (
            self.volatility_min_periods
            > self.volatility_lookback
        ):

            raise MultiTimeframeFeatureError(
                "INVALID_VOLATILITY_LOOKBACK"
            )

        if not (
            0.0
            < self.low_volatility_percentile
            < self.high_volatility_percentile
            < 100.0
        ):

            raise MultiTimeframeFeatureError(
                "INVALID_VOLATILITY_PERCENTILES"
            )

        if self.trend_lookback < 2:

            raise MultiTimeframeFeatureError(
                "INVALID_TREND_LOOKBACK"
            )

        if not (
            0.0
            <= self.min_trend_efficiency
            <= 1.0
        ):

            raise MultiTimeframeFeatureError(
                "INVALID_TREND_EFFICIENCY"
            )

        if self.min_trend_move_atr <= 0.0:

            raise MultiTimeframeFeatureError(
                "INVALID_TREND_MOVE"
            )

        if self.strength_move_atr_cap <= 0.0:

            raise MultiTimeframeFeatureError(
                "INVALID_STRENGTH_CAP"
            )

        required = max(
            100,

            self.atr_period
            + self.volatility_lookback,

            self.trend_lookback + 1,
        )

        if self.minimum_feature_bars < required:

            raise MultiTimeframeFeatureError(
                "FEATURE_WARMUP_BELOW_REQUIREMENT"
            )

        if self.minimum_feature_bars > 100_000:

            raise MultiTimeframeFeatureError(
                "FEATURE_WARMUP_LIMIT_EXCEEDED"
            )

    @property
    def fingerprint_sha256(self) -> str:

        return _fingerprint({
            "schema": SCHEMA,

            "feature_version": FEATURE_VERSION,

            "policy": asdict(self),
        })


@dataclass(frozen=True)
class TimeframeFeatureVector:

    timeframe: str

    timeframe_seconds: int

    ready: bool

    status: str

    feature_names: tuple[str, ...]

    values: tuple[
        float | None, ...
    ]

    retained_bar_count: int

    latest_bar_close_utc_msc: int | None

    latest_input_available_utc_msc: int | None

    regime_state: str

    live_authorized: bool = False

    def to_feature_dict(
        self,
    ) -> dict[str, float | None]:

        return dict(
            zip(
                self.feature_names,

                self.values,

                strict=True,
            )
        )


@dataclass(frozen=True)
class MultiTimeframeFeatureSnapshot:

    schema: str

    feature_version: str

    context_sha256: str

    alignment_policy_sha256: str

    feature_policy_sha256: str

    alignment_snapshot_sha256: str

    feature_names_sha256: str

    decision_utc_msc: int

    latest_input_available_utc_msc: int | None

    feature_names: tuple[str, ...]

    values: tuple[
        float | None, ...
    ]

    timeframe_vectors: tuple[
        TimeframeFeatureVector, ...
    ]

    ready_timeframe_count: int

    all_timeframes_ready: bool

    unavailable_timeframes: tuple[str, ...]

    available_feature_count: int

    missing_feature_count: int

    snapshot_sha256: str

    status: str

    live_authorized: bool = False

    def timeframe(
        self,
        name: str,
    ) -> TimeframeFeatureVector:

        for vector in self.timeframe_vectors:

            if vector.timeframe == name:

                return vector

        raise MultiTimeframeFeatureError(
            "UNDECLARED_TIMEFRAME"
        )

    def to_feature_dict(
        self,
    ) -> dict[str, float | None]:

        return dict(
            zip(
                self.feature_names,

                self.values,

                strict=True,
            )
        )

    def require_complete_vector(
        self,
    ) -> tuple[float, ...]:

        if not self.all_timeframes_ready:

            raise FeatureUnavailableError(
                "INCOMPLETE_TIMEFRAME_FEATURES"
            )

        if len(self.values) != TOTAL_FEATURE_COUNT:

            raise MultiTimeframeFeatureError(
                "FEATURE_VECTOR_LENGTH_MISMATCH"
            )

        result: list[float] = []

        for name, value in zip(
            self.feature_names,

            self.values,

            strict=True,
        ):

            if value is None:

                raise FeatureUnavailableError(
                    f"MISSING_FEATURE:{name}"
                )

            result.append(
                _finite(
                    value,
                    name,
                )
            )

        return tuple(result)


def _frame(
    bars: Sequence[Any],
) -> pd.DataFrame:

    return pd.DataFrame(
        {
            "open": [
                bar.open_price

                for bar in bars
            ],

            "high": [
                bar.high_price

                for bar in bars
            ],

            "low": [
                bar.low_price

                for bar in bars
            ],

            "close": [
                bar.close_price

                for bar in bars
            ],
        },

        dtype="float64",
    )


def _relative_return(
    current: float,
    previous: float,
    name: str,
) -> float:

    return _ratio(
        current - previous,

        previous,

        name,
    )


def _core_regime(
    data: pd.DataFrame,
    policy: MultiTimeframeFeaturePolicy,
) -> Any:

    engine = core_module.MarketRegimeEngine(
        atr_period=policy.atr_period,

        volatility_lookback=(
            policy.volatility_lookback
        ),

        volatility_min_periods=(
            policy.volatility_min_periods
        ),

        low_volatility_percentile=(
            policy.low_volatility_percentile
        ),

        high_volatility_percentile=(
            policy.high_volatility_percentile
        ),

        trend_lookback=(
            policy.trend_lookback
        ),

        min_trend_efficiency=(
            policy.min_trend_efficiency
        ),

        min_trend_move_atr=(
            policy.min_trend_move_atr
        ),

        strength_move_atr_cap=(
            policy.strength_move_atr_cap
        ),
    )

    return engine.generate(
        data
    ).iloc[-1]


def _compute_features(
    bars: Sequence[Any],
    policy: MultiTimeframeFeaturePolicy,
) -> tuple[
    tuple[float, ...],
    str,
]:

    data = _frame(
        bars
    )

    close = data["close"]

    current = _finite(
        close.iloc[-1],

        "close",
    )

    previous1 = _finite(
        close.iloc[-2],

        "previous_close_1",
    )

    previous5 = _finite(
        close.iloc[-6],

        "previous_close_5",
    )

    previous10 = _finite(
        close.iloc[-11],

        "previous_close_10",
    )

    previous20 = _finite(
        close.iloc[-21],

        "previous_close_20",
    )

    return1 = _relative_return(
        current,

        previous1,

        "return_1",
    )

    return5 = _relative_return(
        current,

        previous5,

        "return_5",
    )

    return10 = _relative_return(
        current,

        previous10,

        "return_10",
    )

    return20 = _relative_return(
        current,

        previous20,

        "return_20",
    )

    earlier_return5 = _relative_return(
        previous5,

        previous10,

        "earlier_return_5",
    )

    acceleration = (
        return5 - earlier_return5
    )

    # Reuse existing trend EMA implementation.
    # No fitted scaling or future bars are used.

    ema20_series = (
        trend_module.TrendFeatures.ema(
            close,
            20,
        )
    )

    ema50_series = (
        trend_module.TrendFeatures.ema(
            close,
            50,
        )
    )

    ema20 = _finite(
        ema20_series.iloc[-1],

        "ema20",
    )

    ema50 = _finite(
        ema50_series.iloc[-1],

        "ema50",
    )

    ema20_previous = _finite(
        ema20_series.iloc[-2],

        "ema20_previous",
    )

    ema50_previous = _finite(
        ema50_series.iloc[-2],

        "ema50_previous",
    )

    regime = _core_regime(
        data,

        policy,
    )

    if int(regime["regime_ready"]) != 1:

        raise FeatureUnavailableError(
            "REGIME_NOT_READY"
        )

    atr = _finite(
        regime["regime_atr"],

        "atr",
    )

    if atr <= 0.0:

        raise FeatureUnavailableError(
            "ZERO_OR_INVALID_ATR"
        )

    rolling_returns = (
        close.pct_change(
            fill_method=None
        ).iloc[-20:]
    )

    return_std20 = _finite(
        rolling_returns.std(ddof=1),

        "return_std20",
    )

    highest = _finite(
        data["high"].iloc[-20:].max(),

        "highest20",
    )

    lowest = _finite(
        data["low"].iloc[-20:].min(),

        "lowest20",
    )

    range_width = (
        highest - lowest
    )

    if range_width <= 0.0:

        raise FeatureUnavailableError(
            "ZERO_ROLLING_PRICE_RANGE"
        )

    # Reuse existing candle geometry implementation.

    candle = (
        candle_module.CandleFeatures()
        .generate(data)
        .iloc[-1]
    )

    candle_range = _finite(
        candle["range"],

        "candle_range",
    )

    if candle_range <= 0.0:

        raise FeatureUnavailableError(
            "ZERO_CANDLE_RANGE"
        )

    signed_body_ratio = _ratio(
        candle["close"]
        - candle["open"],

        candle_range,

        "signed_body_ratio",
    )

    trend_label = str(
        regime["regime_trend"]
    )

    volatility_label = str(
        regime["regime_volatility"]
    )

    trend_encoding = {
        "BULLISH": 1.0,

        "RANGE": 0.0,

        "BEARISH": -1.0,
    }

    volatility_encoding = {
        "LOW": -1.0,

        "NORMAL": 0.0,

        "HIGH": 1.0,
    }

    if trend_label not in trend_encoding:

        raise FeatureUnavailableError(
            "UNKNOWN_TREND_REGIME"
        )

    if volatility_label not in (
        volatility_encoding
    ):

        raise FeatureUnavailableError(
            "UNKNOWN_VOLATILITY_REGIME"
        )

    features = {
        "return_1": return1,

        "return_5": return5,

        "return_10": return10,

        "return_20": return20,

        "momentum_acceleration": (
            acceleration
        ),

        "ema20_distance": _ratio(
            current - ema20,

            current,

            "ema20_distance",
        ),

        "ema50_distance": _ratio(
            current - ema50,

            current,

            "ema50_distance",
        ),

        "ema20_slope": _relative_return(
            ema20,

            ema20_previous,

            "ema20_slope",
        ),

        "ema50_slope": _relative_return(
            ema50,

            ema50_previous,

            "ema50_slope",
        ),

        "ema20_50_gap": _ratio(
            ema20 - ema50,

            current,

            "ema20_50_gap",
        ),

        "atr_relative": _ratio(
            atr,

            current,

            "atr_relative",
        ),

        "return_std20": return_std20,

        "range_atr": _finite(
            regime["regime_range_atr"],

            "range_atr",
        ),

        "atr_percentile": (
            _finite(
                regime["regime_atr_percentile"],

                "atr_percentile",
            ) / 100.0
        ),

        "range_position20": _ratio(
            current - lowest,

            range_width,

            "range_position20",
        ),

        "distance_high20": _ratio(
            highest - current,

            current,

            "distance_high20",
        ),

        "distance_low20": _ratio(
            current - lowest,

            current,

            "distance_low20",
        ),

        "range_width20": _ratio(
            range_width,

            current,

            "range_width20",
        ),

        "signed_body_ratio": (
            signed_body_ratio
        ),

        "upper_wick_ratio": _finite(
            candle["upper_wick_ratio"],

            "upper_wick_ratio",
        ),

        "lower_wick_ratio": _finite(
            candle["lower_wick_ratio"],

            "lower_wick_ratio",
        ),

        "close_location": _ratio(
            current - candle["low"],

            candle_range,

            "close_location",
        ),

        "trend_efficiency": _finite(
            regime["regime_efficiency"],

            "trend_efficiency",
        ),

        "directional_move_atr": _finite(
            regime["regime_directional_move_atr"],

            "directional_move_atr",
        ),

        "trend_strength": (
            _finite(
                regime["regime_trend_strength"],

                "trend_strength",
            ) / 100.0
        ),

        "regime_trend_direction": (
            trend_encoding[trend_label]
        ),

        "regime_volatility_level": (
            volatility_encoding[
                volatility_label
            ]
        ),

        "regime_ready": 1.0,
    }

    if tuple(features) != FEATURE_NAMES:

        raise MultiTimeframeFeatureError(
            "FEATURE_ORDER_MISMATCH"
        )

    result = tuple(
        _finite(
            features[name],

            name,
        )

        for name in FEATURE_NAMES
    )

    return (
        result,

        str(
            regime["regime_state"]
        ),
    )


def _unavailable_vector(
    history: Any,
    *,
    status: str,
) -> TimeframeFeatureVector:

    latest_available = max(
        (
            bar.available_utc_msc

            for bar in history.bars
        ),

        default=None,
    )

    return TimeframeFeatureVector(
        timeframe=history.timeframe,

        timeframe_seconds=(
            history.timeframe_seconds
        ),

        ready=False,

        status=status,

        feature_names=FEATURE_NAMES,

        values=(
            (None,)
            * FEATURE_COUNT_PER_TIMEFRAME
        ),

        retained_bar_count=(
            history.retained_bar_count
        ),

        latest_bar_close_utc_msc=(
            history.latest_bar_close_utc_msc
        ),

        latest_input_available_utc_msc=(
            latest_available
        ),

        regime_state="UNKNOWN",
    )


def _build_timeframe_vector(
    history: Any,
    policy: MultiTimeframeFeaturePolicy,
) -> TimeframeFeatureVector:

    if not history.ready:

        return _unavailable_vector(
            history,

            status=history.status,
        )

    if (
        len(history.bars)
        < policy.minimum_feature_bars
    ):

        return _unavailable_vector(
            history,

            status="INSUFFICIENT_FEATURE_WARMUP",
        )

    try:

        values, regime_state = (
            _compute_features(
                history.bars,

                policy,
            )
        )

    except FeatureUnavailableError as exc:

        return _unavailable_vector(
            history,

            status=f"FEATURE_UNAVAILABLE:{exc}",
        )

    return TimeframeFeatureVector(
        timeframe=history.timeframe,

        timeframe_seconds=(
            history.timeframe_seconds
        ),

        ready=True,

        status="READY",

        feature_names=FEATURE_NAMES,

        values=values,

        retained_bar_count=(
            history.retained_bar_count
        ),

        latest_bar_close_utc_msc=(
            history.latest_bar_close_utc_msc
        ),

        latest_input_available_utc_msc=max(
            bar.available_utc_msc

            for bar in history.bars
        ),

        regime_state=regime_state,
    )


class MultiTimeframeFeatureEngine:
    """Generate normalized features from causal bars."""

    def __init__(
        self,
        context: Any,
        *,
        alignment_policy: Any = None,
        feature_policy: (
            MultiTimeframeFeaturePolicy | None
        ) = None,
    ) -> None:

        self.feature_policy = (
            feature_policy

            if feature_policy is not None

            else MultiTimeframeFeaturePolicy()
        )

        if not isinstance(
            self.feature_policy,

            MultiTimeframeFeaturePolicy,
        ):

            raise MultiTimeframeFeatureError(
                "INVALID_FEATURE_POLICY"
            )

        self.alignment = (
            alignment_module
            .MultiTimeframeAlignmentEngine(
                context,

                alignment_policy,
            )
        )

        for history_policy in (
            self.alignment.policy.histories
        ):

            if (
                history_policy.maximum_history_bars

                < self.feature_policy
                .minimum_feature_bars
            ):

                raise MultiTimeframeFeatureError(
                    "ALIGNMENT_HISTORY_LIMIT_TOO_SMALL:"
                    + history_policy.timeframe
                )

    def generate(
        self,
        bars_by_timeframe: dict[
            str,
            Sequence[Any],
        ],
        *,
        decision_utc_msc: int,
    ) -> MultiTimeframeFeatureSnapshot:

        aligned = self.alignment.align(
            bars_by_timeframe,

            decision_utc_msc=decision_utc_msc,
        )

        vectors = tuple(
            _build_timeframe_vector(
                history,

                self.feature_policy,
            )

            for history in aligned.histories
        )

        actual_timeframes = tuple(
            vector.timeframe

            for vector in vectors
        )

        if actual_timeframes != TIMEFRAMES:

            raise MultiTimeframeFeatureError(
                "TIMEFRAME_FEATURE_ORDER_MISMATCH"
            )

        values = tuple(
            value

            for vector in vectors

            for value in vector.values
        )

        if len(values) != TOTAL_FEATURE_COUNT:

            raise MultiTimeframeFeatureError(
                "FEATURE_VECTOR_LENGTH_MISMATCH"
            )

        ready_count = sum(
            vector.ready

            for vector in vectors
        )

        unavailable = tuple(
            vector.timeframe

            for vector in vectors

            if not vector.ready
        )

        all_ready = (
            ready_count == len(TIMEFRAMES)
        )

        available_count = sum(
            value is not None

            for value in values
        )

        missing_count = (
            TOTAL_FEATURE_COUNT
            - available_count
        )

        names_sha256 = (
            protocol_module.ordered_feature_sha256(
                list(
                    ORDERED_FEATURE_NAMES
                )
            )
        )

        status = (
            "COMPLETE_FEATURE_VECTOR"

            if all_ready

            else "INCOMPLETE_FEATURE_VECTOR"
        )

        identity = {
            "schema": SCHEMA,

            "feature_version": FEATURE_VERSION,

            "context_sha256": (
                aligned.context_sha256
            ),

            "alignment_policy_sha256": (
                aligned.policy_sha256
            ),

            "feature_policy_sha256": (
                self.feature_policy
                .fingerprint_sha256
            ),

            "alignment_snapshot_sha256": (
                aligned.snapshot_sha256
            ),

            "feature_names_sha256": (
                names_sha256
            ),

            "decision_utc_msc": (
                aligned.decision_utc_msc
            ),

            "latest_input_available_utc_msc": (
                aligned
                .latest_input_available_utc_msc
            ),

            "feature_names": (
                ORDERED_FEATURE_NAMES
            ),

            "values": values,

            "timeframe_vectors": [
                asdict(vector)

                for vector in vectors
            ],

            "ready_timeframe_count": ready_count,

            "all_timeframes_ready": all_ready,

            "unavailable_timeframes": unavailable,

            "available_feature_count": (
                available_count
            ),

            "missing_feature_count": (
                missing_count
            ),

            "status": status,

            "live_authorized": False,
        }

        return MultiTimeframeFeatureSnapshot(
            schema=SCHEMA,

            feature_version=FEATURE_VERSION,

            context_sha256=(
                aligned.context_sha256
            ),

            alignment_policy_sha256=(
                aligned.policy_sha256
            ),

            feature_policy_sha256=(
                self.feature_policy
                .fingerprint_sha256
            ),

            alignment_snapshot_sha256=(
                aligned.snapshot_sha256
            ),

            feature_names_sha256=(
                names_sha256
            ),

            decision_utc_msc=(
                aligned.decision_utc_msc
            ),

            latest_input_available_utc_msc=(
                aligned
                .latest_input_available_utc_msc
            ),

            feature_names=(
                ORDERED_FEATURE_NAMES
            ),

            values=values,

            timeframe_vectors=vectors,

            ready_timeframe_count=ready_count,

            all_timeframes_ready=all_ready,

            unavailable_timeframes=unavailable,

            available_feature_count=(
                available_count
            ),

            missing_feature_count=(
                missing_count
            ),

            snapshot_sha256=_fingerprint(
                identity
            ),

            status=status,
        )
