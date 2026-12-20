import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any

from local_agent_doctor.store.records import (
    RunRecord,
    RunStatus,
    SandboxMode,
    SetupRecord,
    TaskOutcomeRecord,
)
from local_agent_doctor.tasks.definition import GROUP_TITLES, Suite, TaskGroup

MIN_ACCEPTED_RUNS = 2
NOT_SUPPORTED = "n/s"


@dataclass(frozen=True)
class RunBundle:
    run: RunRecord
    setup: SetupRecord | None
    outcomes: Sequence[TaskOutcomeRecord]


def rejection_reasons(bundle: RunBundle) -> list[str]:
    reasons: list[str] = []
    if bundle.run.status is not RunStatus.COMPLETE:
        reasons.append("run incomplete")
    if bundle.run.sandbox is not SandboxMode.CONTAINER:
        reasons.append("run unsandboxed")
    if bundle.setup is None or not bundle.setup.complete:
        reasons.append("setup metadata incomplete")
    if any(outcome.outcome == "error" for outcome in bundle.outcomes):
        reasons.append("task runs ended in error")
    if not bundle.outcomes:
        reasons.append("no task runs")
    return reasons


@dataclass
class TableRow:
    setup: SetupRecord
    agent: str
    agent_version: str
    api_surface: str
    runs: list[RunRecord] = field(default_factory=list)
    outcomes: list[TaskOutcomeRecord] = field(default_factory=list)

    @property
    def run_dates(self) -> set[str]:
        return {run.started_at[:10] for run in self.runs}

    @property
    def reproduced(self) -> bool:
        return len(self.runs) >= MIN_ACCEPTED_RUNS and len(self.run_dates) >= MIN_ACCEPTED_RUNS

    def group_cell(self, task_ids: Sequence[str]) -> dict[str, Any]:
        chosen = [outcome for outcome in self.outcomes if outcome.task_id in task_ids]
        judged = [outcome for outcome in chosen if outcome.outcome != "not-supported"]
        if chosen and not judged:
            return {"text": NOT_SUPPORTED, "passed": None, "total": None}
        passed = sum(outcome.outcome == "pass" for outcome in judged)
        return {"text": f"{passed} of {len(judged)}", "passed": passed, "total": len(judged)}

    def main_failure(self) -> str:
        counts = Counter(outcome.category for outcome in self.outcomes if outcome.category)
        return counts.most_common(1)[0][0] if counts else ""

    def likely_fix(self) -> str:
        counts = Counter(outcome.likely_fix for outcome in self.outcomes if outcome.likely_fix)
        return counts.most_common(1)[0][0] if counts else ""


def build_rows(bundles: Sequence[RunBundle]) -> dict[tuple[str, str, str, str], TableRow]:
    rows: dict[tuple[str, str, str, str], TableRow] = {}
    for bundle in bundles:
        if bundle.setup is None:
            continue
        by_agent: dict[tuple[str, str, str], list[TaskOutcomeRecord]] = {}
        for outcome in bundle.outcomes:
            key = (outcome.agent, outcome.agent_version, outcome.api_surface)
            by_agent.setdefault(key, []).append(outcome)
        for (agent, version, surface), outcomes in by_agent.items():
            row_key = (bundle.setup.setup_id, agent, version, surface)
            row = rows.setdefault(row_key, TableRow(bundle.setup, agent, version, surface))
            row.runs.append(bundle.run)
            row.outcomes.extend(outcomes)
    return rows


def _row_data(row: TableRow, groups: Mapping[TaskGroup, Sequence[str]]) -> dict[str, Any]:
    data = row.setup.data
    return {
        "model": data.get("model_name"),
        "model_repo": data.get("model_repo"),
        "model_revision": data.get("model_revision"),
        "quant": " ".join(
            str(data[key])
            for key in ("quant_format", "quant_bits", "quant_producer")
            if data.get(key)
        ),
        "server": f"{data.get('server_kind', '')} {data.get('server_version', '')}".strip(),
        "api_surface": row.api_surface,
        "agent": f"{row.agent} {row.agent_version}".strip(),
        "groups": {group.value: row.group_cell(task_ids) for group, task_ids in groups.items()},
        "main_failure": row.main_failure(),
        "likely_fix": row.likely_fix(),
        "run_date": max(row.run_dates),
        "run_ids": sorted(run.run_id for run in row.runs),
        "submitters": sorted({run.submitter for run in row.runs if run.submitter}),
    }


def build_table(suite: Suite, bundles: Sequence[RunBundle]) -> dict[str, Any]:
    matching = [bundle for bundle in bundles if bundle.run.suite_version == suite.version]
    accepted = [bundle for bundle in matching if not rejection_reasons(bundle)]
    rejected = [
        {"run_id": bundle.run.run_id, "reasons": rejection_reasons(bundle)}
        for bundle in matching
        if rejection_reasons(bundle)
    ]
    groups: dict[TaskGroup, list[str]] = {}
    for task in suite.tasks:
        groups.setdefault(task.group, []).append(task.task_id)
    rows = build_rows(accepted)
    ordered = sorted(
        rows.values(), key=lambda row: (str(row.setup.data.get("model_name")), row.agent)
    )
    return {
        "suite_version": suite.version,
        "groups": [{"id": group.value, "title": GROUP_TITLES[group]} for group in groups],
        "rows": [_row_data(row, groups) for row in ordered if row.reproduced],
        "not_reproduced": [_row_data(row, groups) for row in ordered if not row.reproduced],
        "rejected_runs": rejected,
        "other_suite_versions": sorted(
            {bundle.run.suite_version for bundle in bundles} - {suite.version}
        ),
    }


def _colour(cell: Mapping[str, Any]) -> str:
    if not cell.get("total"):
        return "#e4e4e4"
    hue = round(120 * cell["passed"] / cell["total"])
    return f"hsl({hue}, 60%, 80%)"


def _model_cell(row: Mapping[str, Any]) -> str:
    name = escape(str(row.get("model") or ""))
    repo = row.get("model_repo")
    revision = row.get("model_revision")
    if not repo:
        return name
    url = f"https://huggingface.co/{repo}" + (f"/tree/{revision}" if revision else "")
    return f'<a href="{escape(url, quote=True)}">{name}</a>'


def _table_html(table: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]) -> str:
    headers = ["Model", "Quant", "Server", "API surface", "Tool"]
    headers += [group["title"] for group in table["groups"]]
    headers += ["Main failure", "Likely fix", "Run date", "Raw data"]
    out = [
        "<table><thead><tr>",
        *(f"<th>{escape(h)}</th>" for h in headers),
        "</tr></thead><tbody>",
    ]
    for row in rows:
        out.append("<tr>")
        out.append(f"<td>{_model_cell(row)}</td>")
        for key in ("quant", "server", "api_surface", "agent"):
            out.append(f"<td>{escape(str(row[key]))}</td>")
        for group in table["groups"]:
            cell = row["groups"][group["id"]]
            out.append(f'<td style="background:{_colour(cell)}">{escape(cell["text"])}</td>')
        for key in ("main_failure", "likely_fix", "run_date"):
            out.append(f"<td>{escape(str(row[key]))}</td>")
        out.append(f"<td>{escape(', '.join(row['run_ids']))}</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def render_table_page(table: Mapping[str, Any]) -> str:
    version = escape(str(table["suite_version"]))
    parts = [
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">',
        f"<title>Results for task suite {version}</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem}"
        "table{border-collapse:collapse}th,td{border:1px solid #bbb;padding:.3rem .6rem}"
        "th{background:#eee}</style></head><body>",
        f"<h1>Results for task suite {version}</h1>",
        "<p>Each cell counts passing runs over judged runs. n/s means the tool does not support "
        "the action on this setup. A row is not a model ranking.</p>",
        _table_html(table, table["rows"]),
    ]
    if table["not_reproduced"]:
        parts.append("<h2>Submitted, not reproduced</h2>")
        parts.append(_table_html(table, table["not_reproduced"]))
    parts.append("</body></html>\n")
    return "".join(parts)


def write_table(table: Mapping[str, Any], results_root: Path) -> Path:
    target = results_root / "tables" / str(table["suite_version"])
    target.mkdir(parents=True, exist_ok=True)
    (target / "table.json").write_text(
        json.dumps(table, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    (target / "index.html").write_text(render_table_page(table), encoding="utf-8", newline="\n")
    return target
