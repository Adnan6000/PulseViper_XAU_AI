
"""
PulseViper Quantum Brain — Phase E.1-C.2.

Read-only MT5 broker metadata adapter.

Consumes an already initialized MT5-compatible API and a
previously resolved broker symbol.

Does not initialize MT5, select symbols, access trading
history, submit orders, modify positions, or authorize
live execution.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import time

from dataclasses import dataclass
from typing import Any, Callable, Mapping


cost_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.adaptive_execution_cost"
)


# MT5 profit calculation modes supported by the
# linear contract-size research accounting engine.
# Verified against MQL5 ENUM_SYMBOL_CALC_MODE.
# Mode 1 is FUTURES and requires a different
# tick-value-based profit calculation contract.
# It must not enter the linear accounting engine.
LINEAR_CALCULATION_MODES = {
    0: "FOREX",
    2: "CFD",
    3: "CFDINDEX",
    4: "CFDLEVERAGE",
    5: "FOREX_NO_LEVERAGE",
}


class BrokerMetadataError(ValueError):
    """Invalid or inconsistent broker metadata."""


def _field(
    record: Any,
    name: str,
    default: Any = None,
) -> Any:

    if isinstance(record, Mapping):
        return record.get(name, default)

    return getattr(
        record,
        name,
        default,
    )


def _text(
    record: Any,
    name: str,
) -> str:

    value = _field(record, name)

    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise BrokerMetadataError(
            f"MISSING_TEXT_FIELD:{name}"
        )

    return value.strip()


def _number(
    value: Any,
    name: str,
    *,
    positive: bool = False,
) -> float:

    if (
        isinstance(value, bool)
        or value is None
    ):
        raise BrokerMetadataError(
            f"INVALID_NUMERIC_FIELD:{name}"
        )

    try:
        result = float(value)

    except (
        TypeError,
        ValueError,
        OverflowError,
    ) as exc:
        raise BrokerMetadataError(
            f"INVALID_NUMERIC_FIELD:{name}"
        ) from exc

    if not math.isfinite(result):
        raise BrokerMetadataError(
            f"NON_FINITE_FIELD:{name}"
        )

    if positive and result <= 0:
        raise BrokerMetadataError(
            f"NON_POSITIVE_FIELD:{name}"
        )

    return result


def _integer(
    value: Any,
    name: str,
) -> int:

    number = _number(
        value,
        name,
    )

    if number != math.floor(number):
        raise BrokerMetadataError(
            f"NON_INTEGER_FIELD:{name}"
        )

    return int(number)


def _optional_number(
    record: Any,
    name: str,
) -> float | None:

    value = _field(
        record,
        name,
    )

    if value is None:
        return None

    return _number(
        value,
        name,
    )


def _optional_integer(
    record: Any,
    name: str,
) -> int | None:

    value = _field(
        record,
        name,
    )

    if value is None:
        return None

    return _integer(
        value,
        name,
    )


def _fingerprint(
    document: Mapping[str, Any],
) -> str:

    encoded = json.dumps(
        dict(document),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(
        encoded
    ).hexdigest()


def _account_identity(
    account: Any,
) -> dict[str, Any]:

    if account is None:
        raise BrokerMetadataError(
            "ACCOUNT_METADATA_UNAVAILABLE"
        )

    login = _integer(
        _field(account, "login"),
        "login",
    )

    if login <= 0:
        raise BrokerMetadataError(
            "INVALID_ACCOUNT_LOGIN"
        )

    return {
        "company": _text(
            account,
            "company",
        ),
        "server": _text(
            account,
            "server",
        ),
        "currency": _text(
            account,
            "currency",
        ).upper(),
        "login": login,
        "trade_mode": _integer(
            _field(account, "trade_mode"),
            "account_trade_mode",
        ),
    }


def _symbol_document(
    info: Any,
    expected_symbol: str,
) -> dict[str, Any]:

    if info is None:
        raise BrokerMetadataError(
            "SYMBOL_METADATA_UNAVAILABLE"
        )

    name = _text(
        info,
        "name",
    )

    if name != expected_symbol:
        raise BrokerMetadataError(
            "SYMBOL_IDENTITY_MISMATCH"
        )

    base_currency = _text(
        info,
        "currency_base",
    ).upper()

    profit_currency = _text(
        info,
        "currency_profit",
    ).upper()

    if (
        base_currency != "XAU"
        or profit_currency != "USD"
    ):
        raise BrokerMetadataError(
            "NOT_VERIFIED_XAUUSD_CURRENCY_PAIR"
        )

    if _field(info, "custom", False):
        raise BrokerMetadataError(
            "CUSTOM_SYMBOL_NOT_SUPPORTED"
        )

    mode = _integer(
        _field(info, "trade_calc_mode"),
        "trade_calc_mode",
    )

    if mode not in LINEAR_CALCULATION_MODES:
        raise BrokerMetadataError(
            "UNSUPPORTED_PROFIT_CALCULATION_MODE"
        )

    digits = _integer(
        _field(info, "digits"),
        "digits",
    )

    if not 0 <= digits <= 12:
        raise BrokerMetadataError(
            "INVALID_SYMBOL_DIGITS"
        )

    document: dict[str, Any] = {
        "symbol": name,
        "currency_base": base_currency,
        "currency_profit": profit_currency,
        "digits": digits,
        "calculation_mode": mode,
        "calculation_mode_name": (
            LINEAR_CALCULATION_MODES[mode]
        ),
    }

    for field in (
        "point",
        "trade_tick_size",
        "trade_contract_size",
        "volume_min",
        "volume_max",
        "volume_step",
    ):
        document[field] = _number(
            _field(info, field),
            field,
            positive=True,
        )

    if (
        document["volume_max"]
        < document["volume_min"]
    ):
        raise BrokerMetadataError(
            "INVALID_VOLUME_RANGE"
        )

    if not math.isclose(
        document["point"],
        10.0 ** (-digits),
        rel_tol=1e-8,
        abs_tol=1e-14,
    ):
        raise BrokerMetadataError(
            "POINT_DIGITS_MISMATCH"
        )

    for field in (
        "trade_mode",
        "trade_exemode",
        "filling_mode",
        "swap_mode",
        "swap_rollover3days",
    ):
        document[field] = _optional_integer(
            info,
            field,
        )

    for field in (
        "swap_long",
        "swap_short",
        "trade_tick_value",
        "trade_tick_value_profit",
        "trade_tick_value_loss",
    ):
        document[field] = _optional_number(
            info,
            field,
        )

    floating = _field(
        info,
        "spread_float",
    )

    if floating is not None:
        if not isinstance(floating, bool):
            raise BrokerMetadataError(
                "INVALID_SPREAD_FLOAT_FLAG"
            )

    document["spread_float"] = floating

    return document


@dataclass(frozen=True)
class BrokerMetadataSnapshot:
    """Current read-only broker metadata and quote observation."""

    broker_id: str
    server_id: str
    symbol: str

    account_currency: str
    profit_currency: str
    account_trade_mode: int

    specification_id: str
    account_context_id: str

    captured_utc_msc: int

    bid: float
    ask: float
    spread_price: float

    raw_tick_time_msc: int
    normalized_tick_time_msc: int
    quote_age_msc: int

    point_size: float
    tick_size: float
    digits: int
    contract_size: float

    volume_min: float
    volume_max: float
    volume_step: float

    calculation_mode: int
    calculation_mode_name: str

    floating_spread: bool | None

    swap_mode: int | None
    swap_long_raw: float | None
    swap_short_raw: float | None
    swap_rollover3days: int | None

    trade_mode: int | None
    execution_mode: int | None
    filling_mode: int | None

    tick_value_raw: float | None
    tick_value_profit_raw: float | None
    tick_value_loss_raw: float | None

    timestamp_authority_id: str

    commission_status: str = "UNKNOWN"
    slippage_status: str = "UNKNOWN"
    historical_fx_status: str = "UNKNOWN"
    holding_charge_status: str = "UNKNOWN"

    live_authorized: bool = False

    def to_cost_profile(self) -> Any:
        """Build the Phase E.1-C linear research profile."""

        expected_mode = LINEAR_CALCULATION_MODES.get(
            self.calculation_mode
        )

        if (
            expected_mode is None
            or expected_mode != self.calculation_mode_name
        ):
            raise BrokerMetadataError(
                "UNSUPPORTED_OR_INCONSISTENT_PROFIT_CALCULATION_MODE"
            )

        return cost_module.BrokerProfile(
            broker_id=self.broker_id,
            server_id=self.server_id,
            symbol=self.symbol,
            account_currency=self.account_currency,
            profit_currency=self.profit_currency,
            contract_size=self.contract_size,
            point_size=self.point_size,
            tick_size=self.tick_size,
            volume_min=self.volume_min,
            volume_max=self.volume_max,
            volume_step=self.volume_step,
            calculation_mode="LINEAR",
            specification_id=self.specification_id,
        )


class BrokerMetadataAdapter:
    """Read metadata from an existing read-only API session."""

    def __init__(
        self,
        api: Any,
        *,
        timestamp_normalizer: Callable[[int], int],
        timestamp_authority_id: str,
        clock_utc_msc: Callable[[], int] | None = None,
        max_quote_age_msc: int = 180_000,
        max_future_msc: int = 5_000,
        max_capture_duration_msc: int = 10_000,
    ) -> None:

        if api is None:
            raise BrokerMetadataError(
                "MISSING_MT5_API"
            )

        if not callable(timestamp_normalizer):
            raise BrokerMetadataError(
                "MISSING_TIMESTAMP_NORMALIZER"
            )

        if (
            not isinstance(
                timestamp_authority_id,
                str,
            )
            or not timestamp_authority_id.strip()
        ):
            raise BrokerMetadataError(
                "MISSING_TIMESTAMP_AUTHORITY"
            )

        for name, value in (
            (
                "max_quote_age_msc",
                max_quote_age_msc,
            ),
            (
                "max_future_msc",
                max_future_msc,
            ),
            (
                "max_capture_duration_msc",
                max_capture_duration_msc,
            ),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                raise BrokerMetadataError(
                    f"INVALID_CAPTURE_POLICY:{name}"
                )

        self.api = api

        self.timestamp_normalizer = (
            timestamp_normalizer
        )

        self.timestamp_authority_id = (
            timestamp_authority_id
        )

        self.clock_utc_msc = (
            clock_utc_msc
            if clock_utc_msc is not None
            else lambda: time.time_ns() // 1_000_000
        )

        self.max_quote_age_msc = max_quote_age_msc

        self.max_future_msc = max_future_msc

        self.max_capture_duration_msc = (
            max_capture_duration_msc
        )

    def capture(
        self,
        resolved_symbol: str,
    ) -> BrokerMetadataSnapshot:
        """Capture broker metadata and a fresh quote.

        The symbol must have been resolved using the
        existing trusted gold-symbol resolution layer.

        Timestamp normalization must come from a separately
        verified timestamp authority.
        """

        if (
            not isinstance(resolved_symbol, str)
            or not resolved_symbol.strip()
        ):
            raise BrokerMetadataError(
                "MISSING_RESOLVED_SYMBOL"
            )

        started = _integer(
            self.clock_utc_msc(),
            "capture_started",
        )

        account_before = _account_identity(
            self.api.account_info()
        )

        symbol_before = _symbol_document(
            self.api.symbol_info(
                resolved_symbol
            ),
            resolved_symbol,
        )

        tick = self.api.symbol_info_tick(
            resolved_symbol
        )

        if tick is None:
            raise BrokerMetadataError(
                "QUOTE_UNAVAILABLE"
            )

        bid = _number(
            _field(tick, "bid"),
            "bid",
            positive=True,
        )

        ask = _number(
            _field(tick, "ask"),
            "ask",
            positive=True,
        )

        if ask < bid:
            raise BrokerMetadataError(
                "INVALID_QUOTE_GEOMETRY"
            )

        raw_tick_msc = _integer(
            _field(tick, "time_msc"),
            "raw_tick_time_msc",
        )

        if raw_tick_msc <= 0:
            raise BrokerMetadataError(
                "INVALID_RAW_TICK_TIME"
            )

        normalized_tick_msc = _integer(
            self.timestamp_normalizer(
                raw_tick_msc
            ),
            "normalized_tick_time_msc",
        )

        if normalized_tick_msc <= 0:
            raise BrokerMetadataError(
                "INVALID_NORMALIZED_TICK_TIME"
            )

        symbol_after = _symbol_document(
            self.api.symbol_info(
                resolved_symbol
            ),
            resolved_symbol,
        )

        account_after = _account_identity(
            self.api.account_info()
        )

        finished = _integer(
            self.clock_utc_msc(),
            "capture_finished",
        )

        if finished < started:
            raise BrokerMetadataError(
                "CAPTURE_CLOCK_MOVED_BACKWARD"
            )

        if (
            finished - started
            > self.max_capture_duration_msc
        ):
            raise BrokerMetadataError(
                "CAPTURE_DURATION_EXCEEDED"
            )

        if account_before != account_after:
            raise BrokerMetadataError(
                "ACCOUNT_CHANGED_DURING_CAPTURE"
            )

        # Tick values may move with prices and currency
        # conversion. They are telemetry, not stable
        # contract identity fields.
        dynamic_fields = {
            "trade_tick_value",
            "trade_tick_value_profit",
            "trade_tick_value_loss",
        }

        before_spec = {
            key: value
            for key, value in symbol_before.items()
            if key not in dynamic_fields
        }

        after_spec = {
            key: value
            for key, value in symbol_after.items()
            if key not in dynamic_fields
        }

        if before_spec != after_spec:
            raise BrokerMetadataError(
                "SYMBOL_SPEC_CHANGED_DURING_CAPTURE"
            )

        quote_age = (
            finished - normalized_tick_msc
        )

        if quote_age > self.max_quote_age_msc:
            raise BrokerMetadataError(
                "STALE_QUOTE"
            )

        if quote_age < -self.max_future_msc:
            raise BrokerMetadataError(
                "FUTURE_QUOTE"
            )

        specification_id = _fingerprint({
            "schema": "PV_BROKER_SPEC_V2",
            "broker": account_after["company"],
            "server": account_after["server"],
            "account_currency": (
                account_after["currency"]
            ),
            "account_trade_mode": (
                account_after["trade_mode"]
            ),
            "specification": after_spec,
        })

        account_context_id = _fingerprint({
            "schema": "PV_ACCOUNT_CONTEXT_V1",
            "identity": account_after,
        })

        snapshot = BrokerMetadataSnapshot(
            broker_id=account_after["company"],
            server_id=account_after["server"],
            symbol=resolved_symbol,

            account_currency=(
                account_after["currency"]
            ),

            profit_currency=(
                symbol_after["currency_profit"]
            ),

            account_trade_mode=(
                account_after["trade_mode"]
            ),

            specification_id=specification_id,
            account_context_id=account_context_id,

            captured_utc_msc=finished,

            bid=bid,
            ask=ask,
            spread_price=ask - bid,

            raw_tick_time_msc=raw_tick_msc,
            normalized_tick_time_msc=(
                normalized_tick_msc
            ),
            quote_age_msc=quote_age,

            point_size=symbol_after["point"],
            tick_size=(
                symbol_after["trade_tick_size"]
            ),
            digits=symbol_after["digits"],

            contract_size=(
                symbol_after["trade_contract_size"]
            ),

            volume_min=symbol_after["volume_min"],
            volume_max=symbol_after["volume_max"],
            volume_step=symbol_after["volume_step"],

            calculation_mode=(
                symbol_after["calculation_mode"]
            ),

            calculation_mode_name=(
                symbol_after["calculation_mode_name"]
            ),

            floating_spread=(
                symbol_after["spread_float"]
            ),

            swap_mode=symbol_after["swap_mode"],

            swap_long_raw=symbol_after["swap_long"],

            swap_short_raw=symbol_after["swap_short"],

            swap_rollover3days=(
                symbol_after["swap_rollover3days"]
            ),

            trade_mode=symbol_after["trade_mode"],

            execution_mode=(
                symbol_after["trade_exemode"]
            ),

            filling_mode=(
                symbol_after["filling_mode"]
            ),

            tick_value_raw=(
                symbol_after["trade_tick_value"]
            ),

            tick_value_profit_raw=(
                symbol_after["trade_tick_value_profit"]
            ),

            tick_value_loss_raw=(
                symbol_after["trade_tick_value_loss"]
            ),

            timestamp_authority_id=(
                self.timestamp_authority_id
            ),
        )

        # Validate compatibility before returning metadata.
        snapshot.to_cost_profile()

        return snapshot
