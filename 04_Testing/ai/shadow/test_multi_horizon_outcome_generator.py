
"""Synthetic offline tests for Phase E.1-B."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

import numpy as np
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


engine: Any = importlib.import_module(
    "multi_horizon_outcome_generator"
)

BASE = 1_796_742_500_000


def make_snapshots() -> pd.DataFrame:
    """Create one causal synthetic observation."""

    return pd.DataFrame({
        "tick_event_msc": [BASE],
        "feature_available_utc_msc": [
            BASE + 1000
        ],
        "prediction_available_utc_msc": [
            BASE + 2000
        ],
    })


def make_quotes() -> pd.DataFrame:
    """Create synthetic quotes covering all horizons."""

    return pd.DataFrame({
        "time_msc": [
            BASE + 3000,
            BASE + 4000,
            BASE + 63000,
            BASE + 64000,
            BASE + 304000,
            BASE + 904000,
        ],
        "bid": [
            100.00,
            100.00,
            100.50,
            101.00,
            102.00,
            103.00,
        ],
        "ask": [
            100.10,
            100.10,
            100.60,
            101.10,
            102.10,
            103.10,
        ],
    })


def generate_default(
    snapshots: pd.DataFrame | None = None,
    quotes: pd.DataFrame | None = None,
    **config_kwargs: Any,
) -> pd.DataFrame:
    config = engine.OutcomeConfig(
        **config_kwargs
    )

    generator = (
        engine.MultiHorizonOutcomeGenerator(
            config
        )
    )

    return generator.generate(
        make_snapshots()
        if snapshots is None
        else snapshots,

        make_quotes()
        if quotes is None
        else quotes,
    )


@pytest.mark.parametrize(
    "horizon",
    [60, 300, 900],
)
def test_supported_horizons(
    horizon: int,
) -> None:
    result = generate_default(
        horizon_seconds=horizon
    )

    row = result.iloc[0]

    assert row["outcome_status"] == "MATURED"

    assert (
        row["exit_time_msc"]
        - row["entry_time_msc"]
        == horizon * 1000
    )


def test_unsupported_horizon_rejected() -> None:
    with pytest.raises(
        engine.OutcomeContractError,
        match="UNSUPPORTED_HORIZON",
    ):
        engine.OutcomeConfig(
            horizon_seconds=120
        )


def test_entry_respects_prediction_availability() -> None:
    result = generate_default()

    row = result.iloc[0]

    assert row["entry_target_msc"] == BASE + 4000
    assert row["entry_time_msc"] == BASE + 4000


def test_exit_never_before_target() -> None:
    result = generate_default()

    row = result.iloc[0]

    assert row["exit_time_msc"] == BASE + 64000
    assert row["exit_bid"] == pytest.approx(
        101.00
    )


def test_delayed_entry_moves_exit_target() -> None:
    quotes = make_quotes()

    quotes.loc[1, "time_msc"] = BASE + 5000

    quotes.loc[3, "time_msc"] = BASE + 65000

    result = generate_default(
        quotes=quotes
    )

    row = result.iloc[0]

    assert row["entry_time_msc"] == BASE + 5000

    assert row["exit_target_msc"] == BASE + 65000

    assert row["outcome_status"] == "MATURED"


def test_buy_and_sell_payoff() -> None:
    result = generate_default()

    row = result.iloc[0]

    assert row["R_buy_gross"] == pytest.approx(
        0.90
    )

    assert row["R_sell_gross"] == pytest.approx(
        -1.10
    )


def test_extra_cost_applied_once() -> None:
    result = generate_default(
        extra_cost_price=0.02
    )

    row = result.iloc[0]

    assert row["R_buy_net"] == pytest.approx(
        0.88
    )

    assert row["R_sell_net"] == pytest.approx(
        -1.12
    )


def test_spread_not_subtracted_twice() -> None:
    quotes = make_quotes()

    quotes["bid"] = 100.00
    quotes["ask"] = 100.10

    result = generate_default(
        quotes=quotes,
        extra_cost_price=0.0,
    )

    row = result.iloc[0]

    assert row["R_buy_net"] == pytest.approx(
        -0.10
    )

    assert row["R_sell_net"] == pytest.approx(
        -0.10
    )


def test_missing_entry_preserved() -> None:
    quotes = make_quotes().iloc[2:].copy()

    result = generate_default(
        quotes=quotes
    )

    row = result.iloc[0]

    assert row["outcome_status"] == "MISSING_ENTRY"

    assert pd.isna(row["entry_time_msc"])
    assert pd.isna(row["R_buy_net"])


def test_missing_exit_preserved() -> None:
    quotes = make_quotes().iloc[:3].copy()

    result = generate_default(
        quotes=quotes
    )

    row = result.iloc[0]

    assert row["outcome_status"] == "MISSING_EXIT"

    assert row["entry_time_msc"] == BASE + 4000

    assert pd.isna(row["exit_time_msc"])
    assert pd.isna(row["R_sell_net"])


def test_exit_tolerance_enforced() -> None:
    quotes = make_quotes()

    quotes.loc[3, "time_msc"] = BASE + 68000

    result = generate_default(
        quotes=quotes,
        exit_tolerance_seconds=3,
    )

    assert (
        result.iloc[0]["outcome_status"]
        == "MISSING_EXIT"
    )


def test_entry_tolerance_enforced() -> None:
    quotes = make_quotes()

    quotes.loc[1, "time_msc"] = BASE + 8000

    result = generate_default(
        quotes=quotes,
        entry_tolerance_seconds=3,
    )

    assert (
        result.iloc[0]["outcome_status"]
        == "MISSING_ENTRY"
    )


def test_duplicate_quotes_rejected() -> None:
    quotes = make_quotes()

    quotes.loc[1, "time_msc"] = (
        quotes.loc[0, "time_msc"]
    )

    with pytest.raises(
        engine.OutcomeContractError,
        match="NON_MONOTONIC_QUOTE_TIMESTAMPS",
    ):
        generate_default(quotes=quotes)


def test_invalid_quote_geometry_rejected() -> None:
    quotes = make_quotes()

    quotes.loc[0, "ask"] = 99.00

    with pytest.raises(
        engine.OutcomeContractError,
        match="INVALID_BID_ASK_GEOMETRY",
    ):
        generate_default(quotes=quotes)


def test_nan_quote_rejected() -> None:
    quotes = make_quotes()

    quotes.loc[0, "bid"] = np.nan

    with pytest.raises(
        engine.OutcomeContractError,
        match="INVALID_BID_ASK_GEOMETRY",
    ):
        generate_default(quotes=quotes)


def test_noncausal_feature_rejected() -> None:
    snapshots = make_snapshots()

    snapshots.loc[
        0,
        "feature_available_utc_msc",
    ] = BASE - 1

    with pytest.raises(
        engine.OutcomeContractError,
        match="FEATURE_PRECEDES_TICK",
    ):
        generate_default(
            snapshots=snapshots
        )


def test_noncausal_prediction_rejected() -> None:
    snapshots = make_snapshots()

    snapshots.loc[
        0,
        "prediction_available_utc_msc",
    ] = BASE + 500

    with pytest.raises(
        engine.OutcomeContractError,
        match="PREDICTION_PRECEDES_FEATURE",
    ):
        generate_default(
            snapshots=snapshots
        )


def test_missing_columns_rejected() -> None:
    snapshots = make_snapshots().drop(
        columns=[
            "prediction_available_utc_msc"
        ]
    )

    with pytest.raises(
        engine.OutcomeContractError,
        match="MISSING_COLUMNS",
    ):
        generate_default(
            snapshots=snapshots
        )


def test_negative_cost_rejected() -> None:
    with pytest.raises(
        engine.OutcomeContractError,
        match="INVALID_EXTRA_COST",
    ):
        engine.OutcomeConfig(
            extra_cost_price=-0.01
        )


def test_negative_delay_rejected() -> None:
    with pytest.raises(
        engine.OutcomeContractError,
        match="INVALID_TIME_POLICY",
    ):
        engine.OutcomeConfig(
            entry_delay_seconds=-1
        )


def test_all_horizons_generated() -> None:
    result = engine.generate_all_horizons(
        make_snapshots(),
        make_quotes(),
    )

    assert len(result) == 3

    assert set(
        result["horizon_seconds"]
    ) == {60, 300, 900}

    assert (
        result["outcome_status"]
        == "MATURED"
    ).all()


def test_future_quotes_after_exit_do_not_change_outcome() -> None:
    quotes = make_quotes()

    original = generate_default(
        quotes=quotes
    )

    changed = quotes.copy()

    mask = (
        changed["time_msc"]
        > BASE + 64000
    )

    changed.loc[mask, "bid"] = 999.0
    changed.loc[mask, "ask"] = 999.1

    updated = generate_default(
        quotes=changed
    )

    pd.testing.assert_frame_equal(
        original,
        updated,
    )


def test_empty_quotes_preserve_observation() -> None:
    quotes = make_quotes().iloc[:0].copy()

    result = generate_default(
        quotes=quotes
    )

    assert len(result) == 1

    assert (
        result.iloc[0]["outcome_status"]
        == "MISSING_ENTRY"
    )


def test_empty_snapshots_return_valid_schema() -> None:
    snapshots = (
        make_snapshots().iloc[:0].copy()
    )

    result = generate_default(
        snapshots=snapshots
    )

    assert result.empty

    assert tuple(
        result.columns
    ) == engine.OUTCOME_COLUMNS


def test_coverage_accounting() -> None:
    outcomes = pd.DataFrame({
        "horizon_seconds": [60, 60, 60],
        "outcome_status": [
            "MATURED",
            "MISSING_ENTRY",
            "MISSING_EXIT",
        ],
    })

    summary = engine.summarize_outcomes(
        outcomes
    )

    row = summary.iloc[0]

    assert row["total"] == 3
    assert row["matured"] == 1
    assert row["missing_entry"] == 1
    assert row["missing_exit"] == 1

    assert row["coverage"] == pytest.approx(
        1 / 3
    )


def test_unknown_status_rejected() -> None:
    outcomes = pd.DataFrame({
        "horizon_seconds": [60],
        "outcome_status": ["UNKNOWN"],
    })

    with pytest.raises(
        engine.OutcomeContractError,
        match="UNKNOWN_OUTCOME_STATUS",
    ):
        engine.summarize_outcomes(
            outcomes
        )
