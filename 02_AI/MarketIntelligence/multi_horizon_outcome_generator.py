
"""
PulseViper Quantum Brain — Phase E.1-B.

Deterministic multi-horizon hypothetical outcome generation.
Research infrastructure only.
No broker execution, model fitting, or live trading.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.typing import NDArray


SUPPORTED_HORIZONS = (60, 300, 900)

SNAPSHOT_COLUMNS = (
    "tick_event_msc",
    "feature_available_utc_msc",
    "prediction_available_utc_msc",
)

QUOTE_COLUMNS = (
    "time_msc",
    "bid",
    "ask",
)

OUTCOME_COLUMNS = (
    "tick_event_msc",
    "feature_available_utc_msc",
    "prediction_available_utc_msc",
    "horizon_seconds",
    "entry_target_msc",
    "entry_time_msc",
    "exit_target_msc",
    "exit_time_msc",
    "entry_bid",
    "entry_ask",
    "exit_bid",
    "exit_ask",
    "R_buy_gross",
    "R_sell_gross",
    "R_buy_net",
    "R_sell_net",
    "extra_cost_price",
    "outcome_status",
)

TIMESTAMP_COLUMNS = (
    "tick_event_msc",
    "feature_available_utc_msc",
    "prediction_available_utc_msc",
    "entry_target_msc",
    "entry_time_msc",
    "exit_target_msc",
    "exit_time_msc",
)

SUMMARY_COLUMNS = (
    "horizon_seconds",
    "total",
    "matured",
    "missing_entry",
    "missing_exit",
    "coverage",
)


class OutcomeContractError(ValueError):
    """Raised when outcome inputs violate the research contract."""


@dataclass(frozen=True)
class OutcomeConfig:
    """Immutable hypothetical outcome policy."""

    horizon_seconds: int = 60
    entry_delay_seconds: int = 2
    entry_tolerance_seconds: int = 3
    exit_tolerance_seconds: int = 3
    extra_cost_price: float = 0.0

    def __post_init__(self) -> None:

        if (
            isinstance(self.horizon_seconds, bool)
            or not isinstance(self.horizon_seconds, int)
            or self.horizon_seconds not in SUPPORTED_HORIZONS
        ):
            raise OutcomeContractError(
                "UNSUPPORTED_HORIZON"
            )

        for name in (
            "entry_delay_seconds",
            "entry_tolerance_seconds",
            "exit_tolerance_seconds",
        ):
            value = getattr(self, name)

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
                or value > 86400
            ):
                raise OutcomeContractError(
                    f"INVALID_TIME_POLICY:{name}"
                )

        if (
            isinstance(self.extra_cost_price, bool)
            or not math.isfinite(self.extra_cost_price)
            or self.extra_cost_price < 0
        ):
            raise OutcomeContractError(
                "INVALID_EXTRA_COST"
            )


def _require_columns(
    dataframe: pd.DataFrame,
    required: tuple[str, ...],
) -> None:
    """Require all declared input columns."""

    if not dataframe.columns.is_unique:
        raise OutcomeContractError(
            "DUPLICATE_INPUT_COLUMNS"
        )

    missing = [
        name
        for name in required
        if name not in dataframe.columns
    ]

    if missing:
        raise OutcomeContractError(
            f"MISSING_COLUMNS:{','.join(missing)}"
        )


def _get_series(
    dataframe: pd.DataFrame,
    name: str,
) -> pd.Series:
    """Return an explicitly validated DataFrame column."""

    column = dataframe[name]

    if not isinstance(column, pd.Series):
        raise OutcomeContractError(
            f"INVALID_INPUT_COLUMN:{name}"
        )

    return column


def _numeric_array(
    values: pd.Series,
    error_code: str,
) -> NDArray[np.float64]:
    """Convert numeric values without ambiguous pandas typing."""

    converted: list[float] = []

    try:
        for value in values.tolist():

            if isinstance(value, (bool, np.bool_)):
                raise ValueError(
                    "Boolean is not a valid numeric input"
                )

            converted.append(float(value))

        result: NDArray[np.float64] = np.asarray(
            converted,
            dtype=np.float64,
        )

    except (
        TypeError,
        ValueError,
        OverflowError,
    ) as exc:
        raise OutcomeContractError(
            error_code
        ) from exc

    return result


def _timestamp_array(
    values: pd.Series,
    name: str,
) -> NDArray[np.int64]:
    """Convert valid integer millisecond timestamps."""

    numeric = _numeric_array(
        values,
        f"INVALID_TIMESTAMP:{name}",
    )

    if (
        not np.isfinite(numeric).all()
        or np.any(numeric <= 0)
        or np.any(numeric != np.floor(numeric))
        or np.any(numeric >= 10**14)
    ):
        raise OutcomeContractError(
            f"INVALID_TIMESTAMP:{name}"
        )

    result: NDArray[np.int64] = np.asarray(
        numeric,
        dtype=np.int64,
    )

    return result


def _validate_snapshots(
    snapshots: pd.DataFrame,
) -> tuple[
    NDArray[np.int64],
    NDArray[np.int64],
    NDArray[np.int64],
]:
    """Validate causal snapshot and prediction timestamps."""

    _require_columns(
        snapshots,
        SNAPSHOT_COLUMNS,
    )

    tick = _timestamp_array(
        _get_series(
            snapshots,
            "tick_event_msc",
        ),
        "tick_event_msc",
    )

    feature = _timestamp_array(
        _get_series(
            snapshots,
            "feature_available_utc_msc",
        ),
        "feature_available_utc_msc",
    )

    prediction = _timestamp_array(
        _get_series(
            snapshots,
            "prediction_available_utc_msc",
        ),
        "prediction_available_utc_msc",
    )

    if np.any(feature < tick):
        raise OutcomeContractError(
            "FEATURE_PRECEDES_TICK"
        )

    if np.any(prediction < feature):
        raise OutcomeContractError(
            "PREDICTION_PRECEDES_FEATURE"
        )

    if np.any(np.diff(tick) <= 0):
        raise OutcomeContractError(
            "NON_MONOTONIC_SNAPSHOT_TIMESTAMPS"
        )

    if np.any(np.diff(feature) < 0):
        raise OutcomeContractError(
            "NON_MONOTONIC_FEATURE_AVAILABILITY"
        )

    if np.any(np.diff(prediction) < 0):
        raise OutcomeContractError(
            "NON_MONOTONIC_PREDICTION_AVAILABILITY"
        )

    return tick, feature, prediction


def _validate_quotes(
    quotes: pd.DataFrame,
) -> tuple[
    NDArray[np.int64],
    NDArray[np.float64],
    NDArray[np.float64],
]:
    """Validate chronological hypothetical execution quotes."""

    _require_columns(
        quotes,
        QUOTE_COLUMNS,
    )

    times = _timestamp_array(
        _get_series(
            quotes,
            "time_msc",
        ),
        "time_msc",
    )

    bids = _numeric_array(
        _get_series(
            quotes,
            "bid",
        ),
        "INVALID_QUOTE_PRICE",
    )

    asks = _numeric_array(
        _get_series(
            quotes,
            "ask",
        ),
        "INVALID_QUOTE_PRICE",
    )

    if np.any(np.diff(times) <= 0):
        raise OutcomeContractError(
            "NON_MONOTONIC_QUOTE_TIMESTAMPS"
        )

    if (
        not np.isfinite(bids).all()
        or not np.isfinite(asks).all()
        or np.any(bids <= 0)
        or np.any(asks <= 0)
        or np.any(asks < bids)
    ):
        raise OutcomeContractError(
            "INVALID_BID_ASK_GEOMETRY"
        )

    return times, bids, asks


def first_quote_at_or_after(
    quote_times: NDArray[np.int64],
    target_msc: int,
    tolerance_msc: int,
) -> int | None:
    """Find the first quote at or after a target.

    The caller supplies validated chronological timestamps.
    Never select a quote before the target.
    """

    if tolerance_msc < 0:
        raise OutcomeContractError(
            "INVALID_QUOTE_TOLERANCE"
        )

    index = int(
        np.searchsorted(
            quote_times,
            target_msc,
            side="left",
        )
    )

    if index >= len(quote_times):
        return None

    if (
        int(quote_times[index]) - target_msc
        > tolerance_msc
    ):
        return None

    return index


class MultiHorizonOutcomeGenerator:
    """Generate hypothetical bid/ask research outcomes."""

    def __init__(
        self,
        config: OutcomeConfig | None = None,
    ) -> None:

        self.config = (
            config
            if config is not None
            else OutcomeConfig()
        )

    def generate(
        self,
        snapshots: pd.DataFrame,
        quotes: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate one outcome record per observation."""

        tick, feature, prediction = (
            _validate_snapshots(snapshots)
        )

        quote_times, bids, asks = (
            _validate_quotes(quotes)
        )

        cfg = self.config

        records: list[dict[str, object]] = []

        for i in range(len(tick)):

            entry_target = (
                int(prediction[i])
                + cfg.entry_delay_seconds * 1000
            )

            record: dict[str, object] = {
                "tick_event_msc": int(tick[i]),
                "feature_available_utc_msc": int(
                    feature[i]
                ),
                "prediction_available_utc_msc": int(
                    prediction[i]
                ),
                "horizon_seconds": cfg.horizon_seconds,
                "entry_target_msc": entry_target,
                "entry_time_msc": None,
                "exit_target_msc": None,
                "exit_time_msc": None,
                "entry_bid": None,
                "entry_ask": None,
                "exit_bid": None,
                "exit_ask": None,
                "R_buy_gross": None,
                "R_sell_gross": None,
                "R_buy_net": None,
                "R_sell_net": None,
                "extra_cost_price": cfg.extra_cost_price,
                "outcome_status": "MISSING_ENTRY",
            }

            entry_index = first_quote_at_or_after(
                quote_times,
                entry_target,
                cfg.entry_tolerance_seconds * 1000,
            )

            if entry_index is None:
                records.append(record)
                continue

            entry_time = int(
                quote_times[entry_index]
            )

            entry_bid = float(
                bids[entry_index]
            )

            entry_ask = float(
                asks[entry_index]
            )

            exit_target = (
                entry_time
                + cfg.horizon_seconds * 1000
            )

            record.update({
                "entry_time_msc": entry_time,
                "entry_bid": entry_bid,
                "entry_ask": entry_ask,
                "exit_target_msc": exit_target,
                "outcome_status": "MISSING_EXIT",
            })

            exit_index = first_quote_at_or_after(
                quote_times,
                exit_target,
                cfg.exit_tolerance_seconds * 1000,
            )

            if exit_index is None:
                records.append(record)
                continue

            exit_time = int(
                quote_times[exit_index]
            )

            exit_bid = float(
                bids[exit_index]
            )

            exit_ask = float(
                asks[exit_index]
            )

            # Bid/ask pricing already incorporates spread.
            # Additional friction is deducted exactly once.

            buy_gross = (
                exit_bid - entry_ask
            )

            sell_gross = (
                entry_bid - exit_ask
            )

            record.update({
                "exit_time_msc": exit_time,
                "exit_bid": exit_bid,
                "exit_ask": exit_ask,
                "R_buy_gross": buy_gross,
                "R_sell_gross": sell_gross,
                "R_buy_net": (
                    buy_gross
                    - cfg.extra_cost_price
                ),
                "R_sell_net": (
                    sell_gross
                    - cfg.extra_cost_price
                ),
                "outcome_status": "MATURED",
            })

            records.append(record)

        result = pd.DataFrame.from_records(
            records,
            columns=list(OUTCOME_COLUMNS),
        )

        for column in TIMESTAMP_COLUMNS:

            result[column] = _get_series(
                result,
                column,
            ).astype("Int64")

        return result


def generate_all_horizons(
    snapshots: pd.DataFrame,
    quotes: pd.DataFrame,
    *,
    entry_delay_seconds: int = 2,
    entry_tolerance_seconds: int = 3,
    exit_tolerance_seconds: int = 3,
    extra_cost_price: float = 0.0,
) -> pd.DataFrame:
    """Generate all predefined research horizons."""

    frames: list[pd.DataFrame] = []

    for horizon in SUPPORTED_HORIZONS:

        config = OutcomeConfig(
            horizon_seconds=horizon,
            entry_delay_seconds=entry_delay_seconds,
            entry_tolerance_seconds=(
                entry_tolerance_seconds
            ),
            exit_tolerance_seconds=(
                exit_tolerance_seconds
            ),
            extra_cost_price=extra_cost_price,
        )

        generator = MultiHorizonOutcomeGenerator(
            config
        )

        frames.append(
            generator.generate(
                snapshots,
                quotes,
            )
        )

    return pd.concat(
        frames,
        ignore_index=True,
    )


def summarize_outcomes(
    outcomes: pd.DataFrame,
) -> pd.DataFrame:
    """Report coverage without hiding missing outcomes."""

    _require_columns(
        outcomes,
        (
            "horizon_seconds",
            "outcome_status",
        ),
    )

    allowed = (
        "MATURED",
        "MISSING_ENTRY",
        "MISSING_EXIT",
    )

    horizon_values = _get_series(
        outcomes,
        "horizon_seconds",
    ).tolist()

    status_values = _get_series(
        outcomes,
        "outcome_status",
    ).tolist()

    counts: dict[int, dict[str, int]] = {}

    for horizon, status in zip(
        horizon_values,
        status_values,
        strict=True,
    ):

        if (
            not isinstance(status, str)
            or status not in allowed
        ):
            raise OutcomeContractError(
                "UNKNOWN_OUTCOME_STATUS"
            )

        try:
            numeric_horizon = float(horizon)

        except (
            TypeError,
            ValueError,
            OverflowError,
        ) as exc:
            raise OutcomeContractError(
                "UNSUPPORTED_HORIZON"
            ) from exc

        if (
            isinstance(horizon, (bool, np.bool_))
            or not math.isfinite(numeric_horizon)
            or numeric_horizon not in SUPPORTED_HORIZONS
        ):
            raise OutcomeContractError(
                "UNSUPPORTED_HORIZON"
            )

        horizon_key = int(numeric_horizon)

        if horizon_key not in counts:

            counts[horizon_key] = {
                "MATURED": 0,
                "MISSING_ENTRY": 0,
                "MISSING_EXIT": 0,
            }

        counts[horizon_key][status] += 1

    rows: list[dict[str, object]] = []

    for horizon in sorted(counts):

        group = counts[horizon]

        matured = group["MATURED"]

        missing_entry = group["MISSING_ENTRY"]

        missing_exit = group["MISSING_EXIT"]

        total = (
            matured
            + missing_entry
            + missing_exit
        )

        rows.append({
            "horizon_seconds": horizon,
            "total": total,
            "matured": matured,
            "missing_entry": missing_entry,
            "missing_exit": missing_exit,
            "coverage": (
                matured / total
                if total
                else 0.0
            ),
        })

    return pd.DataFrame(
        rows,
        columns=list(SUMMARY_COLUMNS),
    )
