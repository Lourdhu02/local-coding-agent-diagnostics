import sqlite3
from pathlib import Path

import pytest

from local_agent_doctor.store.records import (
    ProbeFindingRecord,
    RunRecord,
    RunStatus,
    SandboxMode,
    SetupRecord,
    TaskOutcomeRecord,
)
from local_agent_doctor.store.schema import SchemaError, ensure_schema, stored_version
from local_agent_doctor.store.sqlite_store import Store, StoreError

SETUP = SetupRecord(
    "setup-1", {"model_name": "qwen3-coder", "server_kind": "vllm"}, False, ("quant_bits",)
)


def make_run(run_id: str = "run-0001", started_at: str = "2026-12-20T10:00:00+00:00") -> RunRecord:
    return RunRecord(
        run_id=run_id,
        tool_version="0.1.0",
        suite_version="0.1.0",
        started_at=started_at,
        finished_at="",
        status=RunStatus.INCOMPLETE,
        sandbox=SandboxMode.CONTAINER,
        repeats=3,
        time_limit_s=600,
        seed=42,
        setup_id=SETUP.setup_id,
        agents=("opencode",),
        turn_limit=30,
        sampling={"temperature": 0.2},
    )


def test_round_trip_of_every_entity(tmp_path: Path) -> None:
    with Store(tmp_path / "store.sqlite") as store:
        store.save_setup(SETUP)
        store.save_run(make_run())
        outcome = TaskOutcomeRecord(
            run_id="run-0001",
            task_id="t01-edit-constant",
            agent="opencode",
            agent_version="2.6.3",
            api_surface="openai-chat",
            repeat=1,
            outcome="fail",
            category="prose-no-edit",
            category_evidence="text only",
            agent_settings={"permission_mode": "--auto"},
        )
        store.save_outcome(outcome)
        finding = ProbeFindingRecord(
            "run-0001", "slots", "skipped", "not exposed", details={"slots": None}
        )
        store.save_findings("run-0001", [finding])
        assert store.get_setup("setup-1") == SETUP
        assert store.get_run("run-0001") == make_run()
        assert store.outcomes("run-0001") == [outcome]
        assert store.findings("run-0001") == [finding]
        finished = store.mark_run("run-0001", RunStatus.COMPLETE, "2026-12-20T11:00:00+00:00")
        assert finished.status is RunStatus.COMPLETE
        assert store.get_run("run-0001") == finished


def test_run_lookup_by_prefix_and_latest(tmp_path: Path) -> None:
    with Store(tmp_path / "store.sqlite") as store:
        store.save_setup(SETUP)
        store.save_run(make_run("abc111", "2026-12-19T10:00:00+00:00"))
        store.save_run(make_run("abc222", "2026-12-20T10:00:00+00:00"))
        assert store.find_run("abc2").run_id == "abc222"
        latest = store.latest_run()
        assert latest is not None and latest.run_id == "abc222"
        with pytest.raises(StoreError):
            store.find_run("abc")
        with pytest.raises(StoreError):
            store.find_run("zzz")
        with pytest.raises(StoreError):
            store.mark_run("zzz", RunStatus.COMPLETE, "")


def test_event_logs_live_next_to_the_database(tmp_path: Path) -> None:
    with Store(tmp_path / "store.sqlite") as store:
        reference = store.write_event_log("run/1", "t01 opencode 1", '{"kind": "end"}\n')
        assert reference == "run-1/t01-opencode-1.jsonl"
        assert (tmp_path / "store-events" / reference).is_file()
        assert store.read_event_log(reference) == '{"kind": "end"}\n'
        assert store.read_event_log("run-1/absent.jsonl") == ""
        with pytest.raises(StoreError):
            store.read_event_log("../store.sqlite")


def test_schema_version_is_recorded_and_newer_versions_refused(tmp_path: Path) -> None:
    path = tmp_path / "store.sqlite"
    Store(path).close()
    connection = sqlite3.connect(str(path))
    assert stored_version(connection) == "0.1"
    connection.execute("UPDATE schema_meta SET value = '9.9' WHERE key = 'schema_version'")
    connection.commit()
    connection.close()
    with pytest.raises(SchemaError):
        Store(path)


def test_migrations_step_an_old_store_forward(tmp_path: Path) -> None:
    connection = sqlite3.connect(str(tmp_path / "old.sqlite"))
    connection.execute("CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    connection.execute("INSERT INTO schema_meta VALUES ('schema_version', '0.0')")
    applied: list[str] = []

    def migrate(conn: sqlite3.Connection) -> None:
        applied.append("0.0")

    ensure_schema(connection, {"0.0": ("0.1", migrate)})
    assert applied == ["0.0"]
    assert stored_version(connection) == "0.1"
    connection.close()
