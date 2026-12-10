
"""
PulseViper Quantum Brain — Phase E.2-C.

Causal cross-timeframe feature fusion.

Produces:
- 140 existing base timeframe features.
- 60 pairwise relationship features.
- 12 global relationship features.
- 8 higher/lower timeframe features.

Total: 220 provisional numerical features.

Missing information is preserved explicitly.
No imputation, fitted scaling, model training,
dataset loading, trading signals or live authorization.

Fusion features describe relationships.
They are not predictive probabilities.
"""

from __future__ import annotations

import hashlib
import importlib
import math

from dataclasses import asdict, dataclass
from itertools import combinations
from statistics import pstdev
from typing import Any, Mapping, Sequence


feature_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.multi_timeframe_features"
)

protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)


SCHEMA = "PV_QB_MTF_FUSION_V1"

FUSION_VERSION = "1.0.0"

TIMEFRAMES = (
    "M1",
    "M5",
    "M15",
    "H1",
    "H4",
)

LOWER_TIMEFRAMES = (
    "M1",
    "M5",
)

HIGHER_TIMEFRAMES = (
    "H1",
    "H4",
)

TIMEFRAME_PAIRS = tuple(
    combinations(
        TIMEFRAMES,
        2,
    )
)


PAIR_FEATURE_NAMES = (
    "direction_agreement",
    "direction_conflict",
    "ema_gap_difference",
    "efficiency_difference",
    "atr_percentile_difference",
    "range_position_difference",
)


GLOBAL_FEATURE_NAMES = (
    "global_direction_balance",
    "global_bullish_fraction",
    "global_bearish_fraction",
    "global_range_fraction",
    "global_directional_unanimity",
    "global_directional_conflict",
    "global_direction_agreement_fraction",
    "global_direction_conflict_fraction",
    "global_mean_trend_efficiency",
    "global_mean_trend_strength",
    "global_mean_atr_percentile",
    "global_atr_percentile_dispersion",
)


HIERARCHY_FEATURE_NAMES = (
    "lower_direction_balance",
    "higher_direction_balance",
    "hierarchy_direction_balance_gap",
    "hierarchy_direction_conflict",
    "hierarchy_trend_strength_gap",
    "hierarchy_trend_efficiency_gap",
    "hierarchy_atr_percentile_gap",
    "hierarchy_range_position_gap",
)


PAIRWISE_FEATURE_NAMES = tuple(
    f"pair_{left.lower()}_{right.lower()}_{name}"

    for left, right in TIMEFRAME_PAIRS

    for name in PAIR_FEATURE_NAMES
)


FUSION_FEATURE_NAMES = (
    PAIRWISE_FEATURE_NAMES
    + GLOBAL_FEATURE_NAMES
    + HIERARCHY_FEATURE_NAMES
)


BASE_FEATURE_NAMES: tuple[str, ...] = tuple(
    feature_module.ORDERED_FEATURE_NAMES
)


ORDERED_FEATURE_NAMES = (
    BASE_FEATURE_NAMES
    + FUSION_FEATURE_NAMES
)


BASE_FEATURE_COUNT = len(
    BASE_FEATURE_NAMES
)

FUSION_FEATURE_COUNT = len(
    FUSION_FEATURE_NAMES
)

TOTAL_FEATURE_COUNT = len(
    ORDERED_FEATURE_NAMES
)


class MultiTimeframeFusionError(ValueError):
    """Invalid fusion input or configuration."""


class FusionUnavailableError(
    MultiTimeframeFusionError
):
    """Complete fusion evidence is unavailable."""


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

    if type(value) not in (
        int,
        float,
    ):

        raise MultiTimeframeFusionError(
            f"INVALID_NUMERICAL_FEATURE:{name}"
        )

    try:

        result = float(value)

    except (
        TypeError,
        ValueError,
        OverflowError,
    ) as exc:

        raise MultiTimeframeFusionError(
            f"INVALID_NUMERICAL_FEATURE:{name}"
        ) from exc

    if not math.isfinite(result):

        raise MultiTimeframeFusionError(
            f"NONFINITE_FEATURE:{name}"
        )

    return result


def _mean(
    values: Sequence[float],
) -> float:

    if not values:

        raise FusionUnavailableError(
            "EMPTY_RELATIONSHIP_VALUES"
        )

    return _finite(
        math.fsum(values)
        / len(values),

        "mean",
    )


def _direction(
    value: Any,
) -> float:

    result = _finite(
        value,

        "regime_trend_direction",
    )

    if result not in (
        -1.0,
        0.0,
        1.0,
    ):

        raise MultiTimeframeFusionError(
            "INVALID_DIRECTION_ENCODING"
        )

    return result


def _unit_interval(
    value: Any,
    name: str,
) -> float:

    result = _finite(
        value,
        name,
    )

    if not 0.0 <= result <= 1.0:

        raise MultiTimeframeFusionError(
            f"FEATURE_OUTSIDE_UNIT_INTERVAL:{name}"
        )

    return result


def _opposite(
    first: float,
    second: float,
) -> float:

    return float(
        (
            first > 0.0
            and second < 0.0
        )
        or
        (
            first < 0.0
            and second > 0.0
        )
    )


def _expected_names_sha256() -> str:

    result: str = (
        protocol_module.ordered_feature_sha256(
            list(
                ORDERED_FEATURE_NAMES
            )
        )
    )

    return result


@dataclass(frozen=True)
class FusionFeatureSnapshot:

    schema: str

    fusion_version: str

    base_feature_version: str

    context_sha256: str

    alignment_policy_sha256: str

    base_feature_policy_sha256: str

    base_feature_snapshot_sha256: str

    alignment_snapshot_sha256: str

    feature_names_sha256: str

    decision_utc_msc: int

    latest_input_available_utc_msc: int | None

    base_feature_names: tuple[str, ...]

    base_values: tuple[
        float | None, ...
    ]

    fusion_feature_names: tuple[str, ...]

    fusion_values: tuple[
        float | None, ...
    ]

    feature_names: tuple[str, ...]

    values: tuple[
        float | None, ...
    ]

    ready_timeframe_count: int

    unavailable_timeframes: tuple[str, ...]

    available_base_feature_count: int

    available_fusion_feature_count: int

    available_feature_count: int

    missing_feature_count: int

    all_timeframes_ready: bool

    complete: bool

    status: str

    snapshot_sha256: str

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

    def to_fusion_dict(
        self,
    ) -> dict[str, float | None]:

        return dict(
            zip(
                self.fusion_feature_names,

                self.fusion_values,

                strict=True,
            )
        )

    def require_complete_vector(
        self,
    ) -> tuple[float, ...]:

        if not self.complete:

            raise FusionUnavailableError(
                "INCOMPLETE_FUSED_FEATURE_VECTOR"
            )

        if (
            self.feature_names
            != ORDERED_FEATURE_NAMES
        ):

            raise MultiTimeframeFusionError(
                "FUSED_FEATURE_ORDER_MISMATCH"
            )

        if len(
            self.values
        ) != TOTAL_FEATURE_COUNT:

            raise MultiTimeframeFusionError(
                "FUSED_FEATURE_LENGTH_MISMATCH"
            )

        result: list[float] = []

        for name, value in zip(
            self.feature_names,

            self.values,

            strict=True,
        ):

            if value is None:

                raise FusionUnavailableError(
                    f"MISSING_FUSION_VALUE:{name}"
                )

            result.append(
                _finite(
                    value,
                    name,
                )
            )

        return tuple(result)


@dataclass(frozen=True)
class RelationshipInputs:
    """Validated inputs for one ready timeframe."""

    direction: float

    ema_gap: float

    efficiency: float

    trend_strength: float

    atr_percentile: float

    range_position: float

    @classmethod
    def from_vector(
        cls,
        vector: Any,
    ) -> RelationshipInputs:

        if vector.ready is not True:

            raise FusionUnavailableError(
                "TIMEFRAME_NOT_READY"
            )

        data = vector.to_feature_dict()

        if data["regime_ready"] != 1.0:

            raise MultiTimeframeFusionError(
                "INCONSISTENT_REGIME_READINESS"
            )

        return cls(
            direction=_direction(
                data["regime_trend_direction"]
            ),

            ema_gap=_finite(
                data["ema20_50_gap"],

                "ema20_50_gap",
            ),

            efficiency=_unit_interval(
                data["trend_efficiency"],

                "trend_efficiency",
            ),

            trend_strength=_unit_interval(
                data["trend_strength"],

                "trend_strength",
            ),

            atr_percentile=_unit_interval(
                data["atr_percentile"],

                "atr_percentile",
            ),

            range_position=_unit_interval(
                data["range_position20"],

                "range_position20",
            ),
        )


def _validate_base_snapshot(
    snapshot: Any,
) -> dict[
    str,
    RelationshipInputs | None,
]:

    if (
        snapshot.schema
        != feature_module.SCHEMA
    ):

        raise MultiTimeframeFusionError(
            "BASE_SCHEMA_MISMATCH"
        )

    if (
        snapshot.feature_version
        != feature_module.FEATURE_VERSION
    ):

        raise MultiTimeframeFusionError(
            "BASE_FEATURE_VERSION_MISMATCH"
        )

    if snapshot.live_authorized is not False:

        raise MultiTimeframeFusionError(
            "UNEXPECTED_LIVE_AUTHORIZATION"
        )

    if (
        snapshot.feature_names
        != BASE_FEATURE_NAMES
    ):

        raise MultiTimeframeFusionError(
            "BASE_FEATURE_ORDER_MISMATCH"
        )

    expected_hash = (
        protocol_module.ordered_feature_sha256(
            list(BASE_FEATURE_NAMES)
        )
    )

    if (
        snapshot.feature_names_sha256
        != expected_hash
    ):

        raise MultiTimeframeFusionError(
            "BASE_FEATURE_NAMES_HASH_MISMATCH"
        )

    if len(
        snapshot.values
    ) != BASE_FEATURE_COUNT:

        raise MultiTimeframeFusionError(
            "BASE_FEATURE_LENGTH_MISMATCH"
        )

    actual_timeframes = tuple(
        vector.timeframe

        for vector in snapshot.timeframe_vectors
    )

    if actual_timeframes != TIMEFRAMES:

        raise MultiTimeframeFusionError(
            "BASE_TIMEFRAME_ORDER_MISMATCH"
        )

    flattened = tuple(
        value

        for vector in snapshot.timeframe_vectors

        for value in vector.values
    )

    if flattened != snapshot.values:

        raise MultiTimeframeFusionError(
            "BASE_VECTOR_ACCOUNTING_MISMATCH"
        )

    ready_count = 0

    available_count = 0

    unavailable: list[str] = []

    result: dict[
        str,
        RelationshipInputs | None,
    ] = {}

    for vector in snapshot.timeframe_vectors:

        timeframe = vector.timeframe

        if vector.live_authorized is not False:

            raise MultiTimeframeFusionError(
                "UNEXPECTED_TIMEFRAME_AUTHORIZATION"
            )

        if (
            vector.feature_names
            != feature_module.FEATURE_NAMES
        ):

            raise MultiTimeframeFusionError(
                "TIMEFRAME_FEATURE_ORDER_MISMATCH"
            )

        if len(vector.values) != (
            feature_module
            .FEATURE_COUNT_PER_TIMEFRAME
        ):

            raise MultiTimeframeFusionError(
                "TIMEFRAME_FEATURE_LENGTH_MISMATCH"
            )

        if type(vector.ready) is not bool:

            raise MultiTimeframeFusionError(
                "INVALID_TIMEFRAME_READY_FLAG"
            )

        if (
            vector.latest_input_available_utc_msc
            is not None

            and vector.latest_input_available_utc_msc
            >= snapshot.decision_utc_msc
        ):

            raise MultiTimeframeFusionError(
                "FUTURE_FEATURE_INPUT"
            )

        if (
            vector.latest_bar_close_utc_msc
            is not None

            and vector.latest_bar_close_utc_msc
            >= snapshot.decision_utc_msc
        ):

            raise MultiTimeframeFusionError(
                "FUTURE_BAR_CLOSE"
            )

        if vector.ready:

            if (
                vector.latest_input_available_utc_msc
                is None

                or vector.latest_bar_close_utc_msc
                is None
            ):

                raise MultiTimeframeFusionError(
                    "READY_TIMEFRAME_MISSING_TIMESTAMPS"
                )

            for name, value in zip(
                vector.feature_names,

                vector.values,

                strict=True,
            ):

                _finite(
                    value,
                    name,
                )

            result[timeframe] = (
                RelationshipInputs.from_vector(
                    vector
                )
            )

            ready_count += 1

            available_count += len(
                vector.values
            )

        else:

            if any(
                value is not None

                for value in vector.values
            ):

                raise MultiTimeframeFusionError(
                    "UNAVAILABLE_TIMEFRAME_HAS_VALUES"
                )

            result[timeframe] = None

            unavailable.append(
                timeframe
            )

    if (
        ready_count
        != snapshot.ready_timeframe_count

        or available_count
        != snapshot.available_feature_count

        or (
            BASE_FEATURE_COUNT
            - available_count
        )
        != snapshot.missing_feature_count

        or tuple(unavailable)
        != snapshot.unavailable_timeframes

        or (
            ready_count == len(TIMEFRAMES)
        )
        != snapshot.all_timeframes_ready
    ):

        raise MultiTimeframeFusionError(
            "BASE_READINESS_ACCOUNTING_MISMATCH"
        )

    expected_available = max(
        (
            vector.latest_input_available_utc_msc

            for vector in snapshot.timeframe_vectors

            if (
                vector.latest_input_available_utc_msc
                is not None
            )
        ),

        default=None,
    )

    if (
        snapshot.latest_input_available_utc_msc
        != expected_available
    ):

        raise MultiTimeframeFusionError(
            "BASE_AVAILABILITY_ACCOUNTING_MISMATCH"
        )

    return result


def _pairwise_features(
    left: RelationshipInputs | None,
    right: RelationshipInputs | None,
) -> tuple[
    float | None, ...
]:

    if left is None or right is None:

        return (
            (None,)
            * len(PAIR_FEATURE_NAMES)
        )

    return (
        _finite(
            left.direction
            * right.direction,

            "direction_agreement",
        ),

        _opposite(
            left.direction,
            right.direction,
        ),

        _finite(
            left.ema_gap
            - right.ema_gap,

            "ema_gap_difference",
        ),

        _finite(
            left.efficiency
            - right.efficiency,

            "efficiency_difference",
        ),

        _finite(
            left.atr_percentile
            - right.atr_percentile,

            "atr_percentile_difference",
        ),

        _finite(
            left.range_position
            - right.range_position,

            "range_position_difference",
        ),
    )


def _global_features(
    inputs: Mapping[
        str,
        RelationshipInputs | None,
    ],
) -> tuple[
    float | None, ...
]:

    selected: list[
        RelationshipInputs
    ] = []

    for timeframe in TIMEFRAMES:

        value = inputs[timeframe]

        if value is None:

            # Do not silently change the denominator
            # from five timeframes to a smaller subset.

            return (
                (None,)
                * len(GLOBAL_FEATURE_NAMES)
            )

        selected.append(
            value
        )

    directions = tuple(
        value.direction

        for value in selected
    )

    count = len(directions)

    bullish = sum(
        value == 1.0

        for value in directions
    )

    bearish = sum(
        value == -1.0

        for value in directions
    )

    ranging = sum(
        value == 0.0

        for value in directions
    )

    pairs = tuple(
        combinations(
            directions,
            2,
        )
    )

    agreement = sum(
        left == right
        and left != 0.0

        for left, right in pairs
    )

    conflict = sum(
        _opposite(
            left,
            right,
        )

        for left, right in pairs
    )

    volatility = tuple(
        value.atr_percentile

        for value in selected
    )

    return (
        _mean(
            directions
        ),

        bullish / count,

        bearish / count,

        ranging / count,

        float(
            bullish == count

            or bearish == count
        ),

        float(
            bullish > 0

            and bearish > 0
        ),

        agreement / len(pairs),

        conflict / len(pairs),

        _mean(
            tuple(
                value.efficiency

                for value in selected
            )
        ),

        _mean(
            tuple(
                value.trend_strength

                for value in selected
            )
        ),

        _mean(
            volatility
        ),

        _finite(
            pstdev(volatility),

            "global_atr_percentile_dispersion",
        ),
    )


def _group_inputs(
    inputs: Mapping[
        str,
        RelationshipInputs | None,
    ],
    timeframes: tuple[str, ...],
) -> tuple[
    RelationshipInputs, ...
] | None:

    selected: list[
        RelationshipInputs
    ] = []

    for timeframe in timeframes:

        value = inputs[timeframe]

        if value is None:

            return None

        selected.append(
            value
        )

    return tuple(
        selected
    )


def _group_mean(
    group: tuple[
        RelationshipInputs, ...
    ],
    field: str,
) -> float:

    return _mean(
        tuple(
            _finite(
                getattr(value, field),

                field,
            )

            for value in group
        )
    )


def _hierarchy_features(
    inputs: Mapping[
        str,
        RelationshipInputs | None,
    ],
) -> tuple[
    float | None, ...
]:

    lower = _group_inputs(
        inputs,

        LOWER_TIMEFRAMES,
    )

    higher = _group_inputs(
        inputs,

        HIGHER_TIMEFRAMES,
    )

    lower_direction = (
        _group_mean(
            lower,

            "direction",
        )

        if lower is not None

        else None
    )

    higher_direction = (
        _group_mean(
            higher,

            "direction",
        )

        if higher is not None

        else None
    )

    if (
        lower is None

        or higher is None

        or lower_direction is None

        or higher_direction is None
    ):

        # Independent group summaries can remain
        # available while their comparisons cannot.

        return (
            lower_direction,

            higher_direction,

            None,

            None,

            None,

            None,

            None,

            None,
        )

    return (
        lower_direction,

        higher_direction,

        lower_direction
        - higher_direction,

        _opposite(
            lower_direction,

            higher_direction,
        ),

        _group_mean(
            lower,

            "trend_strength",
        )
        -
        _group_mean(
            higher,

            "trend_strength",
        ),

        _group_mean(
            lower,

            "efficiency",
        )
        -
        _group_mean(
            higher,

            "efficiency",
        ),

        _group_mean(
            lower,

            "atr_percentile",
        )
        -
        _group_mean(
            higher,

            "atr_percentile",
        ),

        _group_mean(
            lower,

            "range_position",
        )
        -
        _group_mean(
            higher,

            "range_position",
        ),
    )


def _calculate_fusion(
    inputs: Mapping[
        str,
        RelationshipInputs | None,
    ],
) -> tuple[
    float | None, ...
]:

    pairwise = tuple(
        value

        for left, right in TIMEFRAME_PAIRS

        for value in _pairwise_features(
            inputs[left],

            inputs[right],
        )
    )

    global_values = _global_features(
        inputs
    )

    hierarchy = _hierarchy_features(
        inputs
    )

    values = (
        pairwise
        + global_values
        + hierarchy
    )

    if len(values) != FUSION_FEATURE_COUNT:

        raise MultiTimeframeFusionError(
            "FUSION_FEATURE_LENGTH_MISMATCH"
        )

    return tuple(
        None

        if value is None

        else _finite(
            value,
            name,
        )

        for name, value in zip(
            FUSION_FEATURE_NAMES,

            values,

            strict=True,
        )
    )


class MultiTimeframeFusionEngine:
    """Causal base-feature generation plus fusion.

    Raw completed-bar histories are processed
    through the existing feature engine.

    Externally constructed feature snapshots
    are not accepted by the public generate method.
    """

    def __init__(
        self,
        context: Any,
        *,
        alignment_policy: Any = None,
        feature_policy: Any = None,
    ) -> None:

        if (
            tuple(feature_module.TIMEFRAMES)
            != TIMEFRAMES

            or BASE_FEATURE_COUNT != 140

            or FUSION_FEATURE_COUNT != 80

            or TOTAL_FEATURE_COUNT != 220
        ):

            raise MultiTimeframeFusionError(
                "FEATURE_CONTRACT_DIMENSION_MISMATCH"
            )

        if len(
            set(ORDERED_FEATURE_NAMES)
        ) != TOTAL_FEATURE_COUNT:

            raise MultiTimeframeFusionError(
                "DUPLICATE_FUSED_FEATURE_NAMES"
            )

        self._base_engine = (
            feature_module.MultiTimeframeFeatureEngine(
                context,

                alignment_policy=alignment_policy,

                feature_policy=feature_policy,
            )
        )

    def generate(
        self,
        bars_by_timeframe: dict[
            str,
            Sequence[Any],
        ],
        *,
        decision_utc_msc: int,
    ) -> FusionFeatureSnapshot:

        base = self._base_engine.generate(
            bars_by_timeframe,

            decision_utc_msc=decision_utc_msc,
        )

        inputs = _validate_base_snapshot(
            base
        )

        fusion_values = _calculate_fusion(
            inputs
        )

        base_values = tuple(
            base.values
        )

        values = (
            base_values
            + fusion_values
        )

        available_base = sum(
            value is not None

            for value in base_values
        )

        available_fusion = sum(
            value is not None

            for value in fusion_values
        )

        available_total = (
            available_base
            + available_fusion
        )

        missing_total = (
            TOTAL_FEATURE_COUNT
            - available_total
        )

        complete = (
            base.all_timeframes_ready

            and missing_total == 0
        )

        status = (
            "COMPLETE_FUSED_FEATURE_VECTOR"

            if complete

            else "INCOMPLETE_FUSED_FEATURE_VECTOR"
        )

        snapshot = FusionFeatureSnapshot(
            schema=SCHEMA,

            fusion_version=FUSION_VERSION,

            base_feature_version=(
                base.feature_version
            ),

            context_sha256=(
                base.context_sha256
            ),

            alignment_policy_sha256=(
                base.alignment_policy_sha256
            ),

            base_feature_policy_sha256=(
                base.feature_policy_sha256
            ),

            base_feature_snapshot_sha256=(
                base.snapshot_sha256
            ),

            alignment_snapshot_sha256=(
                base.alignment_snapshot_sha256
            ),

            feature_names_sha256=(
                _expected_names_sha256()
            ),

            decision_utc_msc=(
                base.decision_utc_msc
            ),

            latest_input_available_utc_msc=(
                base.latest_input_available_utc_msc
            ),

            base_feature_names=(
                BASE_FEATURE_NAMES
            ),

            base_values=base_values,

            fusion_feature_names=(
                FUSION_FEATURE_NAMES
            ),

            fusion_values=fusion_values,

            feature_names=(
                ORDERED_FEATURE_NAMES
            ),

            values=values,

            ready_timeframe_count=(
                base.ready_timeframe_count
            ),

            unavailable_timeframes=(
                base.unavailable_timeframes
            ),

            available_base_feature_count=(
                available_base
            ),

            available_fusion_feature_count=(
                available_fusion
            ),

            available_feature_count=(
                available_total
            ),

            missing_feature_count=(
                missing_total
            ),

            all_timeframes_ready=(
                base.all_timeframes_ready
            ),

            complete=complete,

            status=status,

            snapshot_sha256="",
        )

        identity = asdict(
            snapshot
        )

        del identity[
            "snapshot_sha256"
        ]

        from dataclasses import replace

        return replace(
            snapshot,

            snapshot_sha256=_fingerprint(
                identity
            ),
        )
