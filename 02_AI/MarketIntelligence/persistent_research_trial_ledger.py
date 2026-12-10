
"""
PulseViper Quantum Brain — Phase E.1-F.2.

Persistent, transactional research trial ledger.

Provides:
- Independently pinned protocol and approval identities.
- Existing DatasetRegistry authorization checks.
- Explicit experiment registration.
- Hash-chained append-only research events.
- Persistent candidate lifecycle tracking.
- Transactional concurrent writer protection.
- Evidence-byte integrity verification.
- Independent checkpoint verification and recovery.

One database represents one research experiment.

Research infrastructure only. No dataset reading, model
fitting, protected partition access, broker connection,
order execution, or live trading authorization.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import sqlite3
import time

from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping


protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

LEDGER_SCHEMA = "PV_QB_TRIAL_LEDGER_V1"

APPROVAL_SCHEMA = "PV_QB_RESEARCH_APPROVAL_V1"

GENESIS_HASH = "0" * 64

MAX_EVIDENCE_BYTES = 8_000_000

TERMINAL_STATES = frozenset({
    "COMPLETED",
    "FAILED",
    "ABORTED",
})


class TrialLedgerError(RuntimeError):
    """Invalid ledger lifecycle or research authority."""


class LedgerIntegrityError(TrialLedgerError):
    """Persistent ledger integrity failure."""


class LedgerCheckpointError(LedgerIntegrityError):
    """Trusted checkpoint does not match ledger history."""


def _sha(payload: bytes) -> str:

    return hashlib.sha256(payload).hexdigest()


def _hash(value: Any, name: str) -> str:

    if (
        not isinstance(value, str)
        or re.fullmatch(r"[0-9a-f]{64}", value) is None
    ):
        raise TrialLedgerError(
            f"INVALID_SHA256:{name}"
        )

    return value


def _text(value: Any, name: str) -> str:

    if (
        not isinstance(value, str)
        or not value.strip()
        or value.strip() != value
    ):
        raise TrialLedgerError(
            f"INVALID_TEXT:{name}"
        )

    return value


def _timestamp(value: Any, name: str) -> int:

    if (
        type(value) is not int
        or not 0 < value < 10**14
    ):
        raise TrialLedgerError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return value


def _canonical(document: Mapping[str, Any]) -> bytes:

    result: bytes = (
        protocol_module.canonical_json_bytes(document)
    )

    return result


def _decode(payload: bytes) -> dict[str, Any]:

    if type(payload) is not bytes:
        raise LedgerIntegrityError(
            "INVALID_EVENT_PAYLOAD_TYPE"
        )

    try:
        value = json.loads(payload.decode("ascii"))

    except (
        UnicodeDecodeError,
        ValueError,
        RecursionError,
    ) as exc:
        raise LedgerIntegrityError(
            "INVALID_EVENT_JSON"
        ) from exc

    if not isinstance(value, dict):
        raise LedgerIntegrityError(
            "INVALID_EVENT_OBJECT"
        )

    try:
        canonical = _canonical(value)

    except ValueError as exc:
        raise LedgerIntegrityError(
            "INVALID_EVENT_CONTENT"
        ) from exc

    if canonical != payload:
        raise LedgerIntegrityError(
            "NON_CANONICAL_EVENT"
        )

    return value


@dataclass(frozen=True, order=True)
class TrialScope:

    candidate_id: str

    horizon_seconds: int

    cost_scenario_id: str

    def __post_init__(self) -> None:

        _text(self.candidate_id, "candidate_id")

        if (
            type(self.horizon_seconds) is not int
            or self.horizon_seconds not in (60, 300, 900)
        ):
            raise TrialLedgerError(
                "INVALID_TRIAL_HORIZON"
            )

        if self.cost_scenario_id not in (
            "BASELINE",
            "CONSERVATIVE",
            "STRESS",
        ):
            raise TrialLedgerError(
                "INVALID_TRIAL_COST_SCENARIO"
            )


@dataclass(frozen=True)
class LedgerCheckpoint:

    protocol_sha256: str

    approval_sha256: str

    event_count: int

    head_sha256: str

    def __post_init__(self) -> None:

        _hash(self.protocol_sha256, "protocol")

        _hash(self.approval_sha256, "approval")

        _hash(self.head_sha256, "head")

        if (
            type(self.event_count) is not int
            or self.event_count < 1
        ):
            raise TrialLedgerError(
                "INVALID_CHECKPOINT_EVENT_COUNT"
            )


@dataclass(frozen=True)
class TrialRecord:

    scope: TrialScope

    status: str

    started_utc_msc: int

    finished_utc_msc: int | None = None

    evidence_sha256: str | None = None

    reason_code: str | None = None


@dataclass(frozen=True)
class LedgerReport:

    experiment_id: str

    checkpoint: LedgerCheckpoint

    declared_scope_count: int

    not_started_count: int

    running_count: int

    completed_count: int

    failed_count: int

    aborted_count: int

    all_scopes_accounted_for: bool

    all_scopes_completed: bool

    records: tuple[TrialRecord, ...]

    status: str

    live_authorized: bool = False


@dataclass
class _ReplayState:

    checkpoint: LedgerCheckpoint

    last_timestamp: int

    registered_utc_msc: int

    records: dict[TrialScope, TrialRecord]

    event_hashes: tuple[str, ...]


def build_approval_bytes(
    *,
    protocol_sha256: str,
    authority_id: str,
    approved_utc_msc: int,
    approval_evidence_sha256: str,
) -> bytes:
    """Build approval content for independent review.

    Generating these bytes is NOT itself approval.
    The approval fingerprint must be independently trusted.
    """

    return _canonical({
        "schema": APPROVAL_SCHEMA,

        "protocol_sha256": _hash(
            protocol_sha256,
            "protocol_sha256",
        ),

        "authority_id": _text(
            authority_id,
            "authority_id",
        ),

        "approved_utc_msc": _timestamp(
            approved_utc_msc,
            "approved_utc_msc",
        ),

        "approval_evidence_sha256": _hash(
            approval_evidence_sha256,
            "approval_evidence_sha256",
        ),
    })


class PersistentResearchTrialLedger:
    """One persistent ledger per frozen research experiment."""

    def __init__(
        self,
        path: Path,
        *,
        protocol_payload: bytes,
        expected_protocol_sha256: str,
        approval_payload: bytes,
        expected_approval_sha256: str,
        registry: Any,
        clock_utc_msc: Callable[[], int] | None = None,
    ) -> None:

        self.path = Path(path).resolve()

        self.protocol_sha256 = _hash(
            expected_protocol_sha256,
            "trusted_protocol",
        )

        self.approval_sha256 = _hash(
            expected_approval_sha256,
            "trusted_approval",
        )

        self._protocol: Any = (
            protocol_module.verify_frozen_protocol(
                protocol_payload,
                expected_sha256=self.protocol_sha256,
            )
        )

        self._document: dict[str, Any] = (
            self._protocol.to_document()
        )

        if (
            type(approval_payload) is not bytes
            or _sha(approval_payload) != self.approval_sha256
        ):
            raise TrialLedgerError(
                "TRUSTED_APPROVAL_FINGERPRINT_MISMATCH"
            )

        approval = _decode(approval_payload)

        expected_keys = {
            "schema",
            "protocol_sha256",
            "authority_id",
            "approved_utc_msc",
            "approval_evidence_sha256",
        }

        if set(approval) != expected_keys:
            raise TrialLedgerError(
                "INVALID_APPROVAL_FIELDS"
            )

        if approval["schema"] != APPROVAL_SCHEMA:
            raise TrialLedgerError(
                "UNSUPPORTED_APPROVAL_SCHEMA"
            )

        if (
            approval["protocol_sha256"]
            != self.protocol_sha256
        ):
            raise TrialLedgerError(
                "APPROVAL_PROTOCOL_MISMATCH"
            )

        _text(
            approval["authority_id"],
            "authority_id",
        )

        _hash(
            approval["approval_evidence_sha256"],
            "approval_evidence",
        )

        self._approved_utc_msc = _timestamp(
            approval["approved_utc_msc"],
            "approved_utc_msc",
        )

        if self._approved_utc_msc < (
            self._document["frozen_utc_msc"]
        ):
            raise TrialLedgerError(
                "APPROVAL_PRECEDES_PROTOCOL_FREEZE"
            )

        self._registry = registry

        self._clock = (
            clock_utc_msc
            if clock_utc_msc is not None
            else lambda: time.time_ns() // 1_000_000
        )

        self._scopes = frozenset(
            TrialScope(
                candidate_id=candidate["candidate_id"],

                horizon_seconds=horizon,

                cost_scenario_id=scenario["scenario_id"],
            )

            for candidate in self._document["candidates"]

            for horizon in self._document["horizons_seconds"]

            for scenario in self._document["broker"][
                "cost_scenarios"
            ]
        )

        self._authorize_dataset()

    @property
    def experiment_id(self) -> str:

        return str(self._document["experiment_id"])

    @property
    def declared_scopes(self) -> tuple[TrialScope, ...]:

        return tuple(sorted(self._scopes))

    def _authorize_dataset(self) -> None:
        """Recheck existing registry metadata only."""

        dataset = self._document["dataset"]

        record = self._registry.authorize_dataset(
            dataset["dataset_id"],
            "TRAINING",
        )

        expected = {
            "dataset_id": dataset["dataset_id"],

            "classification": (
                "V2_AUTHORIZED_RESEARCH"
            ),

            "schema_version": "PV_MEMORY_V2",

            "sha256": dataset["snapshot_sha256"],

            "config_fingerprint": (
                dataset["recorder_config_sha256"]
            ),

            "row_count": dataset["row_count"],
        }

        for field, value in expected.items():

            if getattr(record, field, None) != value:
                raise TrialLedgerError(
                    f"REGISTRY_PROTOCOL_MISMATCH:{field}"
                )

        if record.training_authorized is not True:
            raise TrialLedgerError(
                "TRAINING_NOT_AUTHORIZED"
            )

        if dataset["partition"] != "DEVELOPMENT_TRAIN":
            raise TrialLedgerError(
                "PROTECTED_PARTITION_PROHIBITED"
            )

    def _now(self) -> int:

        return _timestamp(
            self._clock(),
            "ledger_clock",
        )

    @contextmanager
    def _transaction(
        self,
    ) -> Iterator[sqlite3.Connection]:
        """Open an existing DB without implicit creation."""

        uri = self.path.as_uri() + "?mode=rw"

        with closing(
            sqlite3.connect(
                uri,
                uri=True,
                timeout=10.0,
                isolation_level=None,
            )
        ) as connection:

            connection.execute(
                "PRAGMA busy_timeout = 10000"
            )

            connection.execute(
                "PRAGMA synchronous = FULL"
            )

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            try:

                yield connection

                connection.commit()

            except BaseException:

                connection.rollback()

                raise

    def _registration_data(self) -> dict[str, Any]:

        return {
            "schema": LEDGER_SCHEMA,

            "experiment_id": self.experiment_id,

            "protocol_sha256": self.protocol_sha256,

            "approval_sha256": self.approval_sha256,

            "dataset": self._document["dataset"],

            "declared_scopes": [
                asdict(scope)
                for scope in self.declared_scopes
            ],
        }

    def _append_event(
        self,
        connection: sqlite3.Connection,
        *,
        sequence: int,
        previous_hash: str,
        event_type: str,
        timestamp: int,
        data: dict[str, Any],
        evidence: bytes | None = None,
    ) -> str:

        body = _canonical({
            "sequence": sequence,

            "previous_sha256": previous_hash,

            "event_type": event_type,

            "recorded_utc_msc": timestamp,

            "data": data,

            "evidence_sha256": (
                _sha(evidence)
                if evidence is not None
                else None
            ),
        })

        event_hash = _sha(body)

        connection.execute(
            """
            INSERT INTO events (
                sequence,
                body,
                event_sha256,
                evidence
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                sequence,
                body,
                event_hash,
                evidence,
            ),
        )

        return event_hash

    def create(self) -> LedgerCheckpoint:
        """Explicitly register a new experiment.

        Existing files are never overwritten.
        """

        self._authorize_dataset()

        now = self._now()

        if now < self._approved_utc_msc:
            raise TrialLedgerError(
                "REGISTRATION_PRECEDES_APPROVAL"
            )

        if not self.path.parent.is_dir():
            raise TrialLedgerError(
                "LEDGER_PARENT_DIRECTORY_MISSING"
            )

        try:

            descriptor = os.open(
                self.path,

                os.O_CREAT
                | os.O_EXCL
                | os.O_WRONLY,

                0o600,
            )

        except FileExistsError as exc:
            raise TrialLedgerError(
                "LEDGER_ALREADY_EXISTS"
            ) from exc

        os.close(descriptor)

        # If initialization fails, retain the file.
        # Never silently reset a partially created ledger.

        with self._transaction() as connection:

            connection.execute(
                """
                CREATE TABLE events (
                    sequence INTEGER PRIMARY KEY,
                    body BLOB NOT NULL,
                    event_sha256 TEXT NOT NULL UNIQUE,
                    evidence BLOB
                )
                """
            )

            connection.execute(
                """
                CREATE TRIGGER events_no_update
                BEFORE UPDATE ON events
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'APPEND_ONLY_LEDGER'
                    );
                END
                """
            )

            connection.execute(
                """
                CREATE TRIGGER events_no_delete
                BEFORE DELETE ON events
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'APPEND_ONLY_LEDGER'
                    );
                END
                """
            )

            head = self._append_event(
                connection,

                sequence=1,

                previous_hash=GENESIS_HASH,

                event_type="REGISTERED",

                timestamp=now,

                data=self._registration_data(),
            )

            checkpoint = LedgerCheckpoint(
                protocol_sha256=self.protocol_sha256,

                approval_sha256=self.approval_sha256,

                event_count=1,

                head_sha256=head,
            )

        return checkpoint

    def _scope_from_data(
        self,
        value: Any,
    ) -> TrialScope:

        if (
            not isinstance(value, dict)
            or set(value) != {
                "candidate_id",
                "horizon_seconds",
                "cost_scenario_id",
            }
        ):
            raise LedgerIntegrityError(
                "INVALID_EVENT_SCOPE"
            )

        scope = TrialScope(
            candidate_id=value["candidate_id"],

            horizon_seconds=value["horizon_seconds"],

            cost_scenario_id=value["cost_scenario_id"],
        )

        if scope not in self._scopes:
            raise TrialLedgerError(
                "UNDECLARED_TRIAL_SCOPE"
            )

        return scope

    def _replay(
        self,
        connection: sqlite3.Connection,
    ) -> _ReplayState:

        rows = connection.execute(
            """
            SELECT
                sequence,
                body,
                event_sha256,
                evidence
            FROM events
            ORDER BY sequence
            """
        )

        previous_hash = GENESIS_HASH

        previous_time = 0

        registered_time = 0

        hashes: list[str] = []

        records: dict[
            TrialScope,
            TrialRecord,
        ] = {}

        for expected_sequence, row in enumerate(
            rows,
            start=1,
        ):

            sequence, body, event_hash, evidence = row

            if sequence != expected_sequence:
                raise LedgerIntegrityError(
                    "LEDGER_SEQUENCE_GAP"
                )

            if type(body) is not bytes:
                raise LedgerIntegrityError(
                    "INVALID_EVENT_BODY"
                )

            if _sha(body) != event_hash:
                raise LedgerIntegrityError(
                    "EVENT_FINGERPRINT_MISMATCH"
                )

            event = _decode(body)

            if set(event) != {
                "sequence",
                "previous_sha256",
                "event_type",
                "recorded_utc_msc",
                "data",
                "evidence_sha256",
            }:
                raise LedgerIntegrityError(
                    "INVALID_EVENT_FIELDS"
                )

            if (
                type(event["sequence"]) is not int
                or event["sequence"] != sequence
            ):
                raise LedgerIntegrityError(
                    "EVENT_SEQUENCE_MISMATCH"
                )

            if (
                event["previous_sha256"]
                != previous_hash
            ):
                raise LedgerIntegrityError(
                    "EVENT_CHAIN_MISMATCH"
                )

            timestamp = _timestamp(
                event["recorded_utc_msc"],
                "event_time",
            )

            if (
                timestamp < previous_time
                or timestamp < self._approved_utc_msc
            ):
                raise LedgerIntegrityError(
                    "NON_MONOTONIC_LEDGER_TIME"
                )

            event_type = event["event_type"]

            data = event["data"]

            if evidence is not None:

                if (
                    type(evidence) is not bytes
                    or not 0 < len(evidence)
                    <= MAX_EVIDENCE_BYTES
                ):
                    raise LedgerIntegrityError(
                        "INVALID_EVIDENCE_BYTES"
                    )

                if (
                    _sha(evidence)
                    != event["evidence_sha256"]
                ):
                    raise LedgerIntegrityError(
                        "EVIDENCE_FINGERPRINT_MISMATCH"
                    )

            elif event["evidence_sha256"] is not None:

                raise LedgerIntegrityError(
                    "MISSING_EVENT_EVIDENCE"
                )

            if sequence == 1:

                if (
                    event_type != "REGISTERED"
                    or data != self._registration_data()
                    or evidence is not None
                ):
                    raise LedgerIntegrityError(
                        "REGISTRATION_IDENTITY_MISMATCH"
                    )

                registered_time = timestamp

            elif event_type == "STARTED":

                if (
                    not isinstance(data, dict)
                    or set(data) != {"scope"}
                    or evidence is not None
                ):
                    raise LedgerIntegrityError(
                        "INVALID_START_EVENT"
                    )

                scope = self._scope_from_data(
                    data["scope"]
                )

                if scope in records:
                    raise LedgerIntegrityError(
                        "DUPLICATE_TRIAL_START"
                    )

                records[scope] = TrialRecord(
                    scope=scope,

                    status="RUNNING",

                    started_utc_msc=timestamp,
                )

            elif event_type in TERMINAL_STATES:

                if (
                    not isinstance(data, dict)
                    or set(data) != {
                        "scope",
                        "reason_code",
                    }
                    or evidence is None
                ):
                    raise LedgerIntegrityError(
                        "INVALID_TERMINAL_EVENT"
                    )

                scope = self._scope_from_data(
                    data["scope"]
                )

                existing = records.get(scope)

                if (
                    existing is None
                    or existing.status != "RUNNING"
                ):
                    raise LedgerIntegrityError(
                        "INVALID_TERMINAL_TRANSITION"
                    )

                reason = data["reason_code"]

                if event_type == "COMPLETED":

                    if reason is not None:
                        raise LedgerIntegrityError(
                            "COMPLETED_EVENT_HAS_REASON"
                        )

                else:

                    reason = _text(
                        reason,
                        "reason_code",
                    )

                records[scope] = TrialRecord(
                    scope=scope,

                    status=event_type,

                    started_utc_msc=(
                        existing.started_utc_msc
                    ),

                    finished_utc_msc=timestamp,

                    evidence_sha256=(
                        event["evidence_sha256"]
                    ),

                    reason_code=reason,
                )

            else:

                raise LedgerIntegrityError(
                    "UNKNOWN_LEDGER_EVENT"
                )

            hashes.append(event_hash)

            previous_hash = event_hash

            previous_time = timestamp

        if not hashes:
            raise LedgerIntegrityError(
                "EMPTY_OR_UNINITIALIZED_LEDGER"
            )

        return _ReplayState(
            checkpoint=LedgerCheckpoint(
                protocol_sha256=self.protocol_sha256,

                approval_sha256=self.approval_sha256,

                event_count=len(hashes),

                head_sha256=previous_hash,
            ),

            last_timestamp=previous_time,

            registered_utc_msc=registered_time,

            records=records,

            event_hashes=tuple(hashes),
        )

    def _verify_checkpoint(
        self,
        state: _ReplayState,
        expected: LedgerCheckpoint,
        *,
        allow_extension: bool = False,
    ) -> None:

        if (
            expected.protocol_sha256
            != self.protocol_sha256

            or expected.approval_sha256
            != self.approval_sha256
        ):
            raise LedgerCheckpointError(
                "CHECKPOINT_AUTHORITY_MISMATCH"
            )

        if (
            expected.event_count
            > state.checkpoint.event_count
        ):
            raise LedgerCheckpointError(
                "LEDGER_TRUNCATION_DETECTED"
            )

        actual_at_checkpoint = (
            state.event_hashes[
                expected.event_count - 1
            ]
        )

        if (
            actual_at_checkpoint
            != expected.head_sha256
        ):
            raise LedgerCheckpointError(
                "CHECKPOINT_CHAIN_HEAD_MISMATCH"
            )

        if (
            not allow_extension
            and expected != state.checkpoint
        ):
            raise LedgerCheckpointError(
                "STALE_LEDGER_CHECKPOINT"
            )

    def inspect(
        self,
        expected: LedgerCheckpoint,
    ) -> LedgerReport:

        with self._transaction() as connection:

            state = self._replay(connection)

            self._verify_checkpoint(
                state,
                expected,
            )

            report = self._make_report(state)

        return report

    def inspect_recovery_extension(
        self,
        previous_trusted: LedgerCheckpoint,
    ) -> LedgerReport:
        """Verify a prefix and inspect a possible extension.

        Does not automatically trust or approve the extension.
        Independent review is required before adopting its head.
        """

        with self._transaction() as connection:

            state = self._replay(connection)

            self._verify_checkpoint(
                state,

                previous_trusted,

                allow_extension=True,
            )

            report = self._make_report(state)

        return report

    def _make_report(
        self,
        state: _ReplayState,
    ) -> LedgerReport:

        records = tuple(
            state.records[scope]

            for scope in sorted(state.records)
        )

        counts = {
            status: sum(
                record.status == status
                for record in records
            )
            for status in (
                "RUNNING",
                "COMPLETED",
                "FAILED",
                "ABORTED",
            )
        }

        declared = len(self._scopes)

        not_started = declared - len(records)

        accounted = (
            not_started == 0
            and counts["RUNNING"] == 0
        )

        completed = (
            counts["COMPLETED"] == declared
        )

        if completed:

            status = "ALL_SCOPES_COMPLETED"

        elif accounted:

            status = "SEARCH_ACCOUNTED_WITH_FAILURES"

        else:

            status = "SEARCH_INCOMPLETE"

        return LedgerReport(
            experiment_id=self.experiment_id,

            checkpoint=state.checkpoint,

            declared_scope_count=declared,

            not_started_count=not_started,

            running_count=counts["RUNNING"],

            completed_count=counts["COMPLETED"],

            failed_count=counts["FAILED"],

            aborted_count=counts["ABORTED"],

            all_scopes_accounted_for=accounted,

            all_scopes_completed=completed,

            records=records,

            status=status,
        )

    def start_trial(
        self,
        scope: TrialScope,
        *,
        expected: LedgerCheckpoint,
    ) -> LedgerCheckpoint:

        if scope not in self._scopes:
            raise TrialLedgerError(
                "UNDECLARED_TRIAL_SCOPE"
            )

        self._authorize_dataset()

        with self._transaction() as connection:

            state = self._replay(connection)

            self._verify_checkpoint(
                state,
                expected,
            )

            if scope in state.records:
                raise TrialLedgerError(
                    "TRIAL_ALREADY_ATTEMPTED"
                )

            now = self._now()

            if now < state.last_timestamp:
                raise TrialLedgerError(
                    "BACKWARD_LEDGER_CLOCK"
                )

            sequence = (
                state.checkpoint.event_count + 1
            )

            head = self._append_event(
                connection,

                sequence=sequence,

                previous_hash=(
                    state.checkpoint.head_sha256
                ),

                event_type="STARTED",

                timestamp=now,

                data={
                    "scope": asdict(scope),
                },
            )

            result = LedgerCheckpoint(
                protocol_sha256=self.protocol_sha256,

                approval_sha256=self.approval_sha256,

                event_count=sequence,

                head_sha256=head,
            )

        return result

    def finish_trial(
        self,
        scope: TrialScope,
        *,
        expected: LedgerCheckpoint,
        status: str,
        evidence: bytes,
        reason_code: str | None = None,
    ) -> LedgerCheckpoint:

        if status not in TERMINAL_STATES:
            raise TrialLedgerError(
                "INVALID_TERMINAL_STATUS"
            )

        if scope not in self._scopes:
            raise TrialLedgerError(
                "UNDECLARED_TRIAL_SCOPE"
            )

        if (
            type(evidence) is not bytes
            or not 0 < len(evidence)
            <= MAX_EVIDENCE_BYTES
        ):
            raise TrialLedgerError(
                "INVALID_EVIDENCE_BYTES"
            )

        if status == "COMPLETED":

            if reason_code is not None:
                raise TrialLedgerError(
                    "COMPLETED_EVENT_HAS_REASON"
                )

            self._authorize_dataset()

        else:

            _text(reason_code, "reason_code")

        # Failure and abortion remain recordable if
        # training authorization is subsequently revoked.

        with self._transaction() as connection:

            state = self._replay(connection)

            self._verify_checkpoint(
                state,
                expected,
            )

            existing = state.records.get(scope)

            if (
                existing is None
                or existing.status != "RUNNING"
            ):
                raise TrialLedgerError(
                    "TRIAL_NOT_RUNNING"
                )

            now = self._now()

            if now < state.last_timestamp:
                raise TrialLedgerError(
                    "BACKWARD_LEDGER_CLOCK"
                )

            sequence = (
                state.checkpoint.event_count + 1
            )

            head = self._append_event(
                connection,

                sequence=sequence,

                previous_hash=(
                    state.checkpoint.head_sha256
                ),

                event_type=status,

                timestamp=now,

                data={
                    "scope": asdict(scope),

                    "reason_code": reason_code,
                },

                evidence=evidence,
            )

            result = LedgerCheckpoint(
                protocol_sha256=self.protocol_sha256,

                approval_sha256=self.approval_sha256,

                event_count=sequence,

                head_sha256=head,
            )

        return result

    def read_evidence(
        self,
        scope: TrialScope,
        *,
        expected: LedgerCheckpoint,
    ) -> bytes:
        """Return verified terminal evidence from the ledger."""

        with self._transaction() as connection:

            state = self._replay(connection)

            self._verify_checkpoint(
                state,
                expected,
            )

            record = state.records.get(scope)

            if (
                record is None
                or record.evidence_sha256 is None
            ):
                raise TrialLedgerError(
                    "TERMINAL_EVIDENCE_UNAVAILABLE"
                )

            rows = connection.execute(
                """
                SELECT evidence
                FROM events
                WHERE evidence IS NOT NULL
                """
            )

            for (payload,) in rows:

                if (
                    isinstance(payload, bytes)
                    and _sha(payload)
                    == record.evidence_sha256
                ):
                    return payload

            raise LedgerIntegrityError(
                "TERMINAL_EVIDENCE_MISSING"
            )
