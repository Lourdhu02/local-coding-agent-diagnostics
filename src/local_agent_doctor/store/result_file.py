import json
import re
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from local_agent_doctor.privacy import Scrubber
from local_agent_doctor.store.records import (
    SCHEMA_VERSION,
    ProbeFindingRecord,
    RunRecord,
    SetupRecord,
    TaskOutcomeRecord,
)
from local_agent_doctor.store.sqlite_store import Store, StoreError

MANIFEST = "manifest.json"
RUN_FILE = "run.json"
SETUP_FILE = "setup.json"
OUTCOMES_FILE = "outcomes.jsonl"
FINDINGS_FILE = "findings.jsonl"
EVENTS_FOLDER = "events"


class ResultFileError(ValueError):
    pass


@dataclass(frozen=True)
class ExportResult:
    path: Path
    replaced: Mapping[str, int]


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return cleaned or "unknown"


def result_file_name(run: RunRecord, setup: SetupRecord) -> str:
    data = setup.data
    quant = "-".join(
        str(part) for part in (data.get("quant_format"), data.get("quant_bits")) if part
    )
    parts = (
        run.started_at[:10],
        str(data.get("model_name", "")),
        quant,
        str(data.get("server_kind", "")),
        run.run_id,
    )
    return "_".join(_slug(part) for part in parts) + ".zip"


def _jsonl(rows: list[dict[str, Any]]) -> str:
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)


def _date_time(run: RunRecord) -> tuple[int, int, int, int, int, int]:
    try:
        year, month, day = (int(part) for part in run.started_at[:10].split("-"))
    except ValueError:
        return (1980, 1, 1, 0, 0, 0)
    return (max(year, 1980), month, day, 0, 0, 0)


def export_run(store: Store, run_id: str, destination: Path, scrubber: Scrubber) -> ExportResult:
    run = store.get_run(run_id)
    if run is None:
        raise StoreError(f"unknown run {run_id}")
    setup = store.get_setup(run.setup_id)
    if setup is None:
        raise StoreError(f"run {run_id} has no setup")
    outcomes = store.outcomes(run_id)
    files: dict[str, str] = {
        RUN_FILE: json.dumps(run.to_dict(), indent=2, sort_keys=True),
        SETUP_FILE: json.dumps(
            {
                "setup_id": setup.setup_id,
                "complete": setup.complete,
                "missing": list(setup.missing),
                "data": dict(setup.data),
            },
            indent=2,
            sort_keys=True,
        ),
        FINDINGS_FILE: _jsonl([finding.to_dict() for finding in store.findings(run_id)]),
    }
    outcome_rows: list[dict[str, Any]] = []
    for outcome in outcomes:
        row = outcome.to_dict()
        if outcome.event_log_ref:
            member = f"{EVENTS_FOLDER}/{PurePosixPath(outcome.event_log_ref).name}"
            files[member] = store.read_event_log(outcome.event_log_ref)
            row["event_log_ref"] = member
        outcome_rows.append(row)
    files[OUTCOMES_FILE] = _jsonl(outcome_rows)
    cleaned = {name: scrubber.scrub(text) for name, text in files.items()}
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run.run_id,
        "tool_version": run.tool_version,
        "suite_version": run.suite_version,
        "files": sorted(cleaned),
        "replaced": dict(sorted(scrubber.replaced.items())),
    }
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / result_file_name(run, setup)
    stamp = _date_time(run)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in [MANIFEST, *sorted(cleaned)]:
            text = json.dumps(manifest, indent=2) if name == MANIFEST else cleaned[name]
            info = zipfile.ZipInfo(name, date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, text.encode("utf-8"))
    return ExportResult(path=target, replaced=dict(scrubber.replaced))


def _read(archive: zipfile.ZipFile, name: str) -> str:
    try:
        return archive.read(name).decode("utf-8")
    except KeyError as missing:
        raise ResultFileError(f"result file has no {name}") from missing


def _rows(text: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def import_run(store: Store, source: Path, replace: bool = False) -> RunRecord:
    try:
        archive = zipfile.ZipFile(source)
    except (zipfile.BadZipFile, FileNotFoundError) as error:
        raise ResultFileError(f"{source} is not a result file: {error}") from error
    with archive:
        manifest = json.loads(_read(archive, MANIFEST))
        if manifest.get("schema_version") != SCHEMA_VERSION:
            raise ResultFileError(
                f"result file schema {manifest.get('schema_version')} is not {SCHEMA_VERSION}"
            )
        run = RunRecord.from_dict(json.loads(_read(archive, RUN_FILE)))
        if store.get_run(run.run_id) is not None and not replace:
            raise ResultFileError(f"run {run.run_id} is already in the store")
        setup_data = json.loads(_read(archive, SETUP_FILE))
        store.save_setup(
            SetupRecord(
                setup_id=str(setup_data["setup_id"]),
                data=setup_data.get("data", {}),
                complete=bool(setup_data.get("complete")),
                missing=tuple(setup_data.get("missing", [])),
            )
        )
        store.save_run(run)
        for row in _rows(_read(archive, OUTCOMES_FILE)):
            member = str(row.get("event_log_ref") or "")
            if member:
                name = f"{row['task_id']}_{row['agent']}_{row['repeat']}"
                row["event_log_ref"] = store.write_event_log(
                    run.run_id, name, _read(archive, member)
                )
            store.save_outcome(TaskOutcomeRecord.from_dict(row))
        store.save_findings(
            run.run_id,
            [ProbeFindingRecord.from_dict(row) for row in _rows(_read(archive, FINDINGS_FILE))],
        )
    return run
