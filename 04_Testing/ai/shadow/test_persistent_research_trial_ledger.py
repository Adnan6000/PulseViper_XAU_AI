
"""Synthetic transactional research ledger verification."""

from __future__ import annotations

import hashlib
import importlib
import json
import sqlite3
import sys

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[3]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


ledger_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.persistent_research_trial_ledger"
)

protocol_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.immutable_research_protocol"
)

registry_module: Any = importlib.import_module(
    "02_AI.MarketIntelligence.volume_memory_dataset_registry"
)

protocol_tests: Any = importlib.import_module(
    "04_Testing.ai.shadow.test_immutable_research_protocol"
)


BASE = 1_796_742_000_000


def digest(payload: bytes) -> str:

    return hashlib.sha256(payload).hexdigest()


class FakeClock:

    def __init__(self) -> None:

        self.value = BASE + 10_000

    def __call__(self) -> int:

        return self.value


def make_registry(
    document: dict[str, Any],
    tmp_path: Path,
    **overrides: Any,
) -> Any:

    dataset = document["dataset"]

    fields: dict[str, Any] = {
        "dataset_id": dataset["dataset_id"],

        "classification": (
            "V2_AUTHORIZED_RESEARCH"
        ),

        "schema_version": "PV_MEMORY_V2",

        "symbol": "XAUUSD",

        "timeframe": "PERIOD_M1",

        "sha256": dataset["snapshot_sha256"],

        "size_bytes": 1000,

        "row_count": dataset["row_count"],

        "date_range": (
            "synthetic_start",
            "synthetic_end",
        ),

        "training_authorized": True,

        "calibration_authorized": False,

        "validation_authorized": False,

        "canonical_path": (
            tmp_path / "never_read.csv"
        ),

        "config_fingerprint": (
            dataset["recorder_config_sha256"]
        ),

        "session_id": "synthetic_session",
    }

    fields.update(overrides)

    registry = registry_module.DatasetRegistry()

    registry.register(
        registry_module.DatasetRecord(
            **fields
        )
    )

    return registry


def make_setup(
    tmp_path: Path,
    **registry_overrides: Any,
) -> tuple[Any, dict[str, Any], FakeClock]:

    document = protocol_tests.make_document()

    protocol = (
        protocol_module.freeze_research_protocol(
            document
        )
    )

    approval = ledger_module.build_approval_bytes(
        protocol_sha256=(
            protocol.fingerprint_sha256
        ),

        authority_id="synthetic_reviewer",

        approved_utc_msc=BASE + 1000,

        approval_evidence_sha256=digest(
            b"synthetic approval evidence"
        ),
    )

    clock = FakeClock()

    options: dict[str, Any] = {
        "protocol_payload": (
            protocol.canonical_bytes
        ),

        "expected_protocol_sha256": (
            protocol.fingerprint_sha256
        ),

        "approval_payload": approval,

        "expected_approval_sha256": (
            digest(approval)
        ),

        "registry": make_registry(
            document,
            tmp_path,
            **registry_overrides,
        ),

        "clock_utc_msc": clock,
    }

    ledger = (
        ledger_module.PersistentResearchTrialLedger(
            tmp_path / "research.sqlite",

            **options,
        )
    )

    return ledger, options, clock


def start_first(
    ledger: Any,
) -> tuple[Any, Any]:

    checkpoint = ledger.create()

    scope = ledger.declared_scopes[0]

    checkpoint = ledger.start_trial(
        scope,
        expected=checkpoint,
    )

    return scope, checkpoint


def test_explicit_registration(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    assert not ledger.path.exists()

    checkpoint = ledger.create()

    assert ledger.path.exists()

    assert checkpoint.event_count == 1

    report = ledger.inspect(checkpoint)

    assert report.declared_scope_count == 18

    assert report.not_started_count == 18

    assert report.status == "SEARCH_INCOMPLETE"

    assert report.live_authorized is False


def test_duplicate_registration_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="LEDGER_ALREADY_EXISTS",
    ):
        ledger.create()

    assert (
        ledger.inspect(checkpoint).checkpoint
        == checkpoint
    )


def test_existing_file_never_overwritten(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    ledger.path.write_bytes(
        b"existing evidence"
    )

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="LEDGER_ALREADY_EXISTS",
    ):
        ledger.create()

    assert ledger.path.read_bytes() == (
        b"existing evidence"
    )


def test_missing_database_is_not_created_on_inspection(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger_module.LedgerCheckpoint(
        protocol_sha256=ledger.protocol_sha256,

        approval_sha256=ledger.approval_sha256,

        event_count=1,

        head_sha256="a" * 64,
    )

    with pytest.raises(sqlite3.OperationalError):

        ledger.inspect(checkpoint)

    assert not ledger.path.exists()


def test_complete_trial_lifecycle(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    assert checkpoint.event_count == 2

    report = ledger.inspect(checkpoint)

    assert report.running_count == 1

    evidence = b'{"synthetic_result":true}'

    checkpoint = ledger.finish_trial(
        scope,

        expected=checkpoint,

        status="COMPLETED",

        evidence=evidence,
    )

    report = ledger.inspect(checkpoint)

    assert checkpoint.event_count == 3

    assert report.running_count == 0

    assert report.completed_count == 1

    assert report.records[0].evidence_sha256 == (
        digest(evidence)
    )

    assert ledger.read_evidence(
        scope,
        expected=checkpoint,
    ) == evidence


@pytest.mark.parametrize(
    "status",
    ["FAILED", "ABORTED"],
)
def test_unsuccessful_trials_preserved(
    tmp_path: Path,
    status: str,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    checkpoint = ledger.finish_trial(
        scope,

        expected=checkpoint,

        status=status,

        evidence=b"synthetic terminal evidence",

        reason_code="SYNTHETIC_FAILURE",
    )

    report = ledger.inspect(checkpoint)

    assert report.records[0].status == status

    assert report.records[0].reason_code == (
        "SYNTHETIC_FAILURE"
    )

    assert report.completed_count == 0

    assert (
        report.failed_count + report.aborted_count
        == 1
    )


def test_duplicate_running_trial_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="TRIAL_ALREADY_ATTEMPTED",
    ):
        ledger.start_trial(
            scope,
            expected=checkpoint,
        )

    assert ledger.inspect(
        checkpoint
    ).running_count == 1


def test_failed_trial_cannot_be_retried(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    checkpoint = ledger.finish_trial(
        scope,

        expected=checkpoint,

        status="FAILED",

        reason_code="SYNTHETIC_FAILURE",

        evidence=b"failure evidence",
    )

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="TRIAL_ALREADY_ATTEMPTED",
    ):
        ledger.start_trial(
            scope,
            expected=checkpoint,
        )


def test_finish_without_start_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="TRIAL_NOT_RUNNING",
    ):
        ledger.finish_trial(
            ledger.declared_scopes[0],

            expected=checkpoint,

            status="COMPLETED",

            evidence=b"synthetic result",
        )

    assert ledger.inspect(
        checkpoint
    ).not_started_count == 18


def test_terminal_state_cannot_be_rewritten(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    checkpoint = ledger.finish_trial(
        scope,

        expected=checkpoint,

        status="COMPLETED",

        evidence=b"first result",
    )

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="TRIAL_NOT_RUNNING",
    ):
        ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="COMPLETED",

            evidence=b"replacement result",
        )

    assert ledger.read_evidence(
        scope,

        expected=checkpoint,
    ) == b"first result"


def test_undeclared_candidate_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    scope = ledger_module.TrialScope(
        candidate_id="undeclared",

        horizon_seconds=60,

        cost_scenario_id="BASELINE",
    )

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="UNDECLARED_TRIAL_SCOPE",
    ):
        ledger.start_trial(
            scope,

            expected=checkpoint,
        )


@pytest.mark.parametrize(
    "status",
    ["RUNNING", "PENDING", "SUCCESS", "UNKNOWN"],
)
def test_invalid_terminal_status(
    tmp_path: Path,
    status: str,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="INVALID_TERMINAL_STATUS",
    ):
        ledger.finish_trial(
            scope,

            expected=checkpoint,

            status=status,

            evidence=b"synthetic",
        )


@pytest.mark.parametrize(
    "evidence",
    [b"", "not bytes", None],
)
def test_invalid_evidence_rejected(
    tmp_path: Path,
    evidence: Any,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="INVALID_EVIDENCE_BYTES",
    ):
        ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="COMPLETED",

            evidence=evidence,
        )


def test_evidence_size_limit(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="INVALID_EVIDENCE_BYTES",
    ):
        ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="COMPLETED",

            evidence=(
                b"x"
                * (ledger_module.MAX_EVIDENCE_BYTES + 1)
            ),
        )


def test_failed_trial_requires_reason(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="INVALID_TEXT:reason_code",
    ):
        ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="FAILED",

            evidence=b"synthetic",
        )


def test_completed_trial_rejects_failure_reason(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="COMPLETED_EVENT_HAS_REASON",
    ):
        ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="COMPLETED",

            evidence=b"synthetic",

            reason_code="FAILURE",
        )


def test_reopen_preserves_running_trial(
    tmp_path: Path,
) -> None:

    ledger, options, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    reopened = (
        ledger_module.PersistentResearchTrialLedger(
            ledger.path,

            **options,
        )
    )

    report = reopened.inspect(checkpoint)

    assert report.running_count == 1

    assert report.records[0].scope == scope


def test_interrupted_trial_can_be_aborted(
    tmp_path: Path,
) -> None:

    ledger, options, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    reopened = (
        ledger_module.PersistentResearchTrialLedger(
            ledger.path,

            **options,
        )
    )

    checkpoint = reopened.finish_trial(
        scope,

        expected=checkpoint,

        status="ABORTED",

        reason_code="INTERRUPTED_PROCESS",

        evidence=b"synthetic recovery record",
    )

    assert reopened.inspect(
        checkpoint
    ).aborted_count == 1


def test_stale_checkpoint_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    original = ledger.create()

    current = ledger.start_trial(
        ledger.declared_scopes[0],

        expected=original,
    )

    with pytest.raises(
        ledger_module.LedgerCheckpointError,

        match="STALE_LEDGER_CHECKPOINT",
    ):
        ledger.inspect(original)

    assert ledger.inspect(
        current
    ).running_count == 1


def test_recovery_extension_requires_explicit_inspection(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    original = ledger.create()

    current = ledger.start_trial(
        ledger.declared_scopes[0],

        expected=original,
    )

    recovered = (
        ledger.inspect_recovery_extension(
            original
        )
    )

    assert recovered.checkpoint == current

    assert recovered.running_count == 1

    with pytest.raises(
        ledger_module.LedgerCheckpointError,

        match="STALE_LEDGER_CHECKPOINT",
    ):
        ledger.start_trial(
            ledger.declared_scopes[1],

            expected=original,
        )


def test_wrong_checkpoint_head_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    wrong = replace(
        checkpoint,

        head_sha256="f" * 64,
    )

    with pytest.raises(
        ledger_module.LedgerCheckpointError,

        match="CHECKPOINT_CHAIN_HEAD_MISMATCH",
    ):
        ledger.inspect(wrong)


def test_wrong_checkpoint_authority_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    wrong = replace(
        checkpoint,

        protocol_sha256="f" * 64,
    )

    with pytest.raises(
        ledger_module.LedgerCheckpointError,

        match="CHECKPOINT_AUTHORITY_MISMATCH",
    ):
        ledger.inspect(wrong)


def test_backward_clock_blocks_write(
    tmp_path: Path,
) -> None:

    ledger, _, clock = make_setup(tmp_path)

    checkpoint = ledger.create()

    clock.value -= 1

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="BACKWARD_LEDGER_CLOCK",
    ):
        ledger.start_trial(
            ledger.declared_scopes[0],

            expected=checkpoint,
        )

    assert ledger.inspect(
        checkpoint
    ).not_started_count == 18


def test_registration_before_approval_rejected(
    tmp_path: Path,
) -> None:

    ledger, _, clock = make_setup(tmp_path)

    clock.value = BASE + 500

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="REGISTRATION_PRECEDES_APPROVAL",
    ):
        ledger.create()

    assert not ledger.path.exists()


def test_wrong_protocol_fingerprint(
    tmp_path: Path,
) -> None:

    ledger, options, _ = make_setup(tmp_path)

    options["expected_protocol_sha256"] = (
        "f" * 64
    )

    with pytest.raises(
        protocol_module.ProtocolIntegrityError
    ):
        ledger_module.PersistentResearchTrialLedger(
            ledger.path,

            **options,
        )


def test_wrong_approval_fingerprint(
    tmp_path: Path,
) -> None:

    ledger, options, _ = make_setup(tmp_path)

    options["expected_approval_sha256"] = (
        "f" * 64
    )

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="TRUSTED_APPROVAL_FINGERPRINT_MISMATCH",
    ):
        ledger_module.PersistentResearchTrialLedger(
            ledger.path,

            **options,
        )


def test_approval_for_different_protocol_rejected(
    tmp_path: Path,
) -> None:

    ledger, options, _ = make_setup(tmp_path)

    changed = ledger_module.build_approval_bytes(
        protocol_sha256="f" * 64,

        authority_id="synthetic_reviewer",

        approved_utc_msc=BASE + 1000,

        approval_evidence_sha256="a" * 64,
    )

    options["approval_payload"] = changed

    options["expected_approval_sha256"] = (
        digest(changed)
    )

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="APPROVAL_PROTOCOL_MISMATCH",
    ):
        ledger_module.PersistentResearchTrialLedger(
            ledger.path,

            **options,
        )


def test_approval_before_freeze_rejected(
    tmp_path: Path,
) -> None:

    ledger, options, _ = make_setup(tmp_path)

    changed = ledger_module.build_approval_bytes(
        protocol_sha256=ledger.protocol_sha256,

        authority_id="synthetic_reviewer",

        approved_utc_msc=BASE - 1,

        approval_evidence_sha256="a" * 64,
    )

    options["approval_payload"] = changed

    options["expected_approval_sha256"] = (
        digest(changed)
    )

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="APPROVAL_PRECEDES_PROTOCOL_FREEZE",
    ):
        ledger_module.PersistentResearchTrialLedger(
            ledger.path,

            **options,
        )


def test_unauthorized_dataset_rejected(
    tmp_path: Path,
) -> None:

    with pytest.raises(
        registry_module.DatasetAuthorizationError
    ):
        make_setup(
            tmp_path,

            training_authorized=False,
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("sha256", "f" * 64),

        ("config_fingerprint", "e" * 64),

        ("row_count", 999),
    ],
)
def test_registry_protocol_mismatch(
    tmp_path: Path,
    field: str,
    value: Any,
) -> None:

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match=f"REGISTRY_PROTOCOL_MISMATCH:{field}",
    ):
        make_setup(
            tmp_path,

            **{field: value},
        )


def test_dataset_file_is_not_read(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    assert not (
        tmp_path / "never_read.csv"
    ).exists()

    _, checkpoint = start_first(ledger)

    assert ledger.inspect(
        checkpoint
    ).running_count == 1


def test_sql_update_is_blocked(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    with closing(
        sqlite3.connect(ledger.path)
    ) as connection:

        with pytest.raises(
            sqlite3.IntegrityError,

            match="APPEND_ONLY_LEDGER",
        ):
            connection.execute(
                """
                UPDATE events
                SET event_sha256 = ?
                WHERE sequence = 1
                """,

                ("a" * 64,),
            )

        connection.rollback()

    ledger.inspect(checkpoint)


def test_sql_delete_is_blocked(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    with closing(
        sqlite3.connect(ledger.path)
    ) as connection:

        with pytest.raises(
            sqlite3.IntegrityError,

            match="APPEND_ONLY_LEDGER",
        ):
            connection.execute(
                "DELETE FROM events"
            )

        connection.rollback()

    ledger.inspect(checkpoint)


def test_event_body_tampering_detected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    with closing(
        sqlite3.connect(ledger.path)
    ) as connection:

        connection.execute(
            "DROP TRIGGER events_no_update"
        )

        connection.execute(
            """
            UPDATE events
            SET body = ?
            WHERE sequence = 1
            """,

            (b'{"tampered":true}',),
        )

        connection.commit()

    with pytest.raises(
        ledger_module.LedgerIntegrityError,

        match="EVENT_FINGERPRINT_MISMATCH",
    ):
        ledger.inspect(checkpoint)


def test_evidence_tampering_detected(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    checkpoint = ledger.finish_trial(
        scope,

        expected=checkpoint,

        status="COMPLETED",

        evidence=b"original result",
    )

    with closing(
        sqlite3.connect(ledger.path)
    ) as connection:

        connection.execute(
            "DROP TRIGGER events_no_update"
        )

        connection.execute(
            """
            UPDATE events
            SET evidence = ?
            WHERE sequence = 3
            """,

            (b"modified result",),
        )

        connection.commit()

    with pytest.raises(
        ledger_module.LedgerIntegrityError,

        match="EVIDENCE_FINGERPRINT_MISMATCH",
    ):
        ledger.inspect(checkpoint)


def test_truncation_detected_by_trusted_checkpoint(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    _, checkpoint = start_first(ledger)

    with closing(
        sqlite3.connect(ledger.path)
    ) as connection:

        connection.execute(
            "DROP TRIGGER events_no_delete"
        )

        connection.execute(
            "DELETE FROM events WHERE sequence = 2"
        )

        connection.commit()

    with pytest.raises(
        ledger_module.LedgerCheckpointError,

        match="LEDGER_TRUNCATION_DETECTED",
    ):
        ledger.inspect(checkpoint)


def test_rehashed_event_still_breaks_trusted_head(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    _, checkpoint = start_first(ledger)

    with closing(
        sqlite3.connect(ledger.path)
    ) as connection:

        connection.execute(
            "DROP TRIGGER events_no_update"
        )

        row = connection.execute(
            """
            SELECT body
            FROM events
            WHERE sequence = 2
            """
        ).fetchone()

        assert row is not None

        document = json.loads(row[0])

        document["recorded_utc_msc"] += 1

        payload = (
            protocol_module.canonical_json_bytes(
                document
            )
        )

        connection.execute(
            """
            UPDATE events
            SET body = ?, event_sha256 = ?
            WHERE sequence = 2
            """,

            (
                payload,

                digest(payload),
            ),
        )

        connection.commit()

    with pytest.raises(
        ledger_module.LedgerCheckpointError,

        match="CHECKPOINT_CHAIN_HEAD_MISMATCH",
    ):
        ledger.inspect(checkpoint)


def test_concurrent_writers_cannot_share_checkpoint(
    tmp_path: Path,
) -> None:

    ledger, options, _ = make_setup(tmp_path)

    original = ledger.create()

    def writer(index: int) -> Any:

        instance = (
            ledger_module.PersistentResearchTrialLedger(
                ledger.path,

                **options,
            )
        )

        try:

            return instance.start_trial(
                ledger.declared_scopes[index],

                expected=original,
            )

        except ledger_module.LedgerCheckpointError:

            return None

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        results = list(
            executor.map(
                writer,

                [0, 1],
            )
        )

    winners = [
        result

        for result in results

        if result is not None
    ]

    assert len(winners) == 1

    report = ledger.inspect(winners[0])

    assert report.running_count == 1

    assert report.checkpoint.event_count == 2


def test_transaction_rollback_preserves_checkpoint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    original_append = ledger._append_event

    def interrupted_append(
        *args: Any,
        **kwargs: Any,
    ) -> Any:

        original_append(*args, **kwargs)

        raise RuntimeError(
            "SYNTHETIC_INTERRUPTION"
        )

    monkeypatch.setattr(
        ledger,

        "_append_event",

        interrupted_append,
    )

    with pytest.raises(
        RuntimeError,

        match="SYNTHETIC_INTERRUPTION",
    ):
        ledger.start_trial(
            ledger.declared_scopes[0],

            expected=checkpoint,
        )

    report = ledger.inspect(checkpoint)

    assert report.running_count == 0

    assert report.checkpoint.event_count == 1


def test_all_declared_scopes_completed(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    for scope in ledger.declared_scopes:

        checkpoint = ledger.start_trial(
            scope,

            expected=checkpoint,
        )

        checkpoint = ledger.finish_trial(
            scope,

            expected=checkpoint,

            status="COMPLETED",

            evidence=b"synthetic completed result",
        )

    report = ledger.inspect(checkpoint)

    assert report.completed_count == 18

    assert report.not_started_count == 0

    assert report.running_count == 0

    assert report.all_scopes_accounted_for is True

    assert report.all_scopes_completed is True

    assert report.status == "ALL_SCOPES_COMPLETED"

    assert checkpoint.event_count == 37

    assert report.live_authorized is False


def test_full_accounting_preserves_failed_candidate(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    checkpoint = ledger.create()

    for index, scope in enumerate(
        ledger.declared_scopes
    ):

        checkpoint = ledger.start_trial(
            scope,

            expected=checkpoint,
        )

        checkpoint = ledger.finish_trial(
            scope,

            expected=checkpoint,

            status=(
                "FAILED"
                if index == 0
                else "COMPLETED"
            ),

            reason_code=(
                "SYNTHETIC_FAILURE"
                if index == 0
                else None
            ),

            evidence=b"synthetic trial evidence",
        )

    report = ledger.inspect(checkpoint)

    assert report.completed_count == 17

    assert report.failed_count == 1

    assert report.all_scopes_accounted_for is True

    assert report.all_scopes_completed is False

    assert report.status == (
        "SEARCH_ACCOUNTED_WITH_FAILURES"
    )


def test_running_trial_has_no_terminal_evidence(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    scope, checkpoint = start_first(ledger)

    with pytest.raises(
        ledger_module.TrialLedgerError,

        match="TERMINAL_EVIDENCE_UNAVAILABLE",
    ):
        ledger.read_evidence(
            scope,

            expected=checkpoint,
        )


def test_repeated_inspection_is_deterministic(
    tmp_path: Path,
) -> None:

    ledger, _, _ = make_setup(tmp_path)

    _, checkpoint = start_first(ledger)

    assert ledger.inspect(
        checkpoint
    ) == ledger.inspect(
        checkpoint
    )
