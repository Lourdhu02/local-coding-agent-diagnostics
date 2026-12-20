import json
import re
import sqlite3
from collections.abc import Sequence
from pathlib import Path, PurePosixPath
from types import TracebackType

from local_agent_doctor.store.records import (
    ProbeFindingRecord,
    RunRecord,
    RunStatus,
    SetupRecord,
    TaskOutcomeRecord,
)
from local_agent_doctor.store.schema import ensure_schema

SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


class StoreError(RuntimeError):
    pass


def _dumps(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(str(path))
        self._connection.execute("PRAGMA foreign_keys = ON")
        ensure_schema(self._connection)

    @property
    def events_root(self) -> Path:
        return self.path.with_name(self.path.stem + "-events")

    def __enter__(self) -> "Store":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._connection.close()

    def save_setup(self, setup: SetupRecord) -> None:
        self._connection.execute(
            "INSERT OR REPLACE INTO setups VALUES (?, ?, ?, ?, ?, ?)",
            (
                setup.setup_id,
                str(setup.data.get("model_name", "")),
                str(setup.data.get("server_kind", "")),
                int(setup.complete),
                _dumps(list(setup.missing)),
                _dumps(dict(setup.data)),
            ),
        )
        self._connection.commit()

    def get_setup(self, setup_id: str) -> SetupRecord | None:
        row = self._connection.execute(
            "SELECT complete, missing, data FROM setups WHERE setup_id = ?", (setup_id,)
        ).fetchone()
        if row is None:
            return None
        return SetupRecord(
            setup_id=setup_id,
            data=json.loads(row[2]),
            complete=bool(row[0]),
            missing=tuple(json.loads(row[1])),
        )

    def save_run(self, run: RunRecord) -> None:
        self._connection.execute(
            "INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                run.run_id,
                run.setup_id,
                run.started_at,
                run.status.value,
                run.sandbox.value,
                run.suite_version,
                _dumps(run.to_dict()),
            ),
        )
        self._connection.commit()

    def mark_run(self, run_id: str, status: RunStatus, finished_at: str) -> RunRecord:
        run = self.get_run(run_id)
        if run is None:
            raise StoreError(f"unknown run {run_id}")
        data = run.to_dict()
        data.update(status=status.value, finished_at=finished_at)
        updated = RunRecord.from_dict(data)
        self.save_run(updated)
        return updated

    def get_run(self, run_id: str) -> RunRecord | None:
        row = self._connection.execute(
            "SELECT data FROM runs WHERE run_id = ?", (run_id,)
        ).fetchone()
        return RunRecord.from_dict(json.loads(row[0])) if row else None

    def find_run(self, prefix: str) -> RunRecord:
        rows = self._connection.execute(
            "SELECT data FROM runs WHERE run_id LIKE ? ORDER BY started_at", (prefix + "%",)
        ).fetchall()
        if len(rows) != 1:
            raise StoreError(
                f"no run matches {prefix}" if not rows else f"{prefix} matches several runs"
            )
        return RunRecord.from_dict(json.loads(rows[0][0]))

    def list_runs(self) -> list[RunRecord]:
        rows = self._connection.execute("SELECT data FROM runs ORDER BY started_at").fetchall()
        return [RunRecord.from_dict(json.loads(row[0])) for row in rows]

    def latest_run(self) -> RunRecord | None:
        runs = self.list_runs()
        return runs[-1] if runs else None

    def save_outcome(self, outcome: TaskOutcomeRecord) -> None:
        self._connection.execute(
            "INSERT OR REPLACE INTO task_outcomes VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                outcome.run_id,
                outcome.task_id,
                outcome.agent,
                outcome.repeat,
                outcome.api_surface,
                outcome.outcome,
                outcome.category,
                _dumps(outcome.to_dict()),
            ),
        )
        self._connection.commit()

    def outcomes(self, run_id: str) -> list[TaskOutcomeRecord]:
        rows = self._connection.execute(
            "SELECT data FROM task_outcomes WHERE run_id = ? ORDER BY task_id, agent, repeat",
            (run_id,),
        ).fetchall()
        return [TaskOutcomeRecord.from_dict(json.loads(row[0])) for row in rows]

    def save_findings(self, run_id: str, findings: Sequence[ProbeFindingRecord]) -> None:
        self._connection.execute("DELETE FROM probe_findings WHERE run_id = ?", (run_id,))
        self._connection.executemany(
            "INSERT INTO probe_findings VALUES (?, ?, ?, ?, ?)",
            [
                (run_id, position, finding.probe, finding.status, _dumps(finding.to_dict()))
                for position, finding in enumerate(findings)
            ],
        )
        self._connection.commit()

    def findings(self, run_id: str) -> list[ProbeFindingRecord]:
        rows = self._connection.execute(
            "SELECT data FROM probe_findings WHERE run_id = ? ORDER BY position", (run_id,)
        ).fetchall()
        return [ProbeFindingRecord.from_dict(json.loads(row[0])) for row in rows]

    def write_event_log(self, run_id: str, name: str, text: str) -> str:
        reference = PurePosixPath(SAFE_NAME.sub("-", run_id), SAFE_NAME.sub("-", name) + ".jsonl")
        target = self.events_root / reference
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        return reference.as_posix()

    def read_event_log(self, reference: str) -> str:
        target = (self.events_root / reference).resolve()
        if not target.is_relative_to(self.events_root.resolve()):
            raise StoreError(f"event log reference escapes the store: {reference}")
        if not target.is_file():
            return ""
        return target.read_text(encoding="utf-8")
