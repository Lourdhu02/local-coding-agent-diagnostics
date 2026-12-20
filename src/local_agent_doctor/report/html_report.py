from collections.abc import Sequence
from dataclasses import dataclass
from html import escape

from local_agent_doctor.report.summary import task_lines
from local_agent_doctor.store.records import (
    ProbeFindingRecord,
    RunRecord,
    SetupRecord,
    TaskOutcomeRecord,
)

CONTENT_POLICY = "default-src 'none'; style-src 'unsafe-inline'"
STYLE = """
body { font-family: system-ui, sans-serif; margin: 2rem; color: #1b1b1b; }
table { border-collapse: collapse; margin: 1rem 0; }
th, td { border: 1px solid #bbb; padding: 0.3rem 0.6rem; text-align: left; vertical-align: top; }
th { background: #eee; }
.pass { background: #d9f2d9; }
.fail { background: #f6d5d5; }
.error { background: #f6ecc8; }
.not-supported { background: #e4e4e4; }
details pre { white-space: pre-wrap; max-height: 30rem; overflow: auto; background: #f7f7f7; }
"""


@dataclass(frozen=True)
class RunReportData:
    run: RunRecord
    setup: SetupRecord | None
    findings: Sequence[ProbeFindingRecord]
    outcomes: Sequence[TaskOutcomeRecord]
    event_logs: dict[str, str]


def _cell(value: object) -> str:
    return f"<td>{escape('' if value is None else str(value))}</td>"


def _rows(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    head = "".join(f"<th>{escape(name)}</th>" for name in headers)
    body = "".join("<tr>" + "".join(_cell(value) for value in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _run_section(data: RunReportData) -> str:
    run = data.run
    parts = [f"<h2>Run {escape(run.run_id)}</h2>"]
    facts = [
        ("Status", run.status.value),
        ("Sandbox", run.sandbox.value),
        ("Started", run.started_at),
        ("Finished", run.finished_at),
        ("Tool version", run.tool_version),
        ("Suite version", run.suite_version),
        ("Repeats", run.repeats),
        ("Seed", run.seed),
    ]
    if data.setup is not None:
        facts += [(key, value) for key, value in sorted(data.setup.data.items())]
        if data.setup.missing:
            facts.append(("Missing setup fields", ", ".join(data.setup.missing)))
    parts.append(_rows(("Field", "Value"), facts))
    if data.findings:
        parts.append("<h3>Server checks</h3>")
        parts.append(
            _rows(
                ("Probe", "Surface", "Status", "Evidence", "Likely fix"),
                [(f.probe, f.surface, f.status, f.evidence, f.likely_fix) for f in data.findings],
            )
        )
    lines = task_lines(data.outcomes)
    if lines:
        parts.append("<h3>Summary</h3>")
        parts.append(
            _rows(
                ("Task", "Tool", "Result"),
                [(line.task_id, line.agent, line.text()) for line in lines],
            )
        )
    if data.outcomes:
        parts.append("<h3>Task runs</h3><table><thead><tr>")
        parts.append(
            "".join(
                f"<th>{name}</th>"
                for name in (
                    "Task",
                    "Tool",
                    "Repeat",
                    "Outcome",
                    "Category",
                    "Evidence",
                    "Likely fix",
                )
            )
        )
        parts.append("</tr></thead><tbody>")
        for outcome in data.outcomes:
            parts.append(f'<tr class="{escape(outcome.outcome)}">')
            parts.append(
                "".join(
                    _cell(value)
                    for value in (
                        outcome.task_id,
                        f"{outcome.agent} {outcome.agent_version}",
                        outcome.repeat,
                        outcome.outcome,
                        outcome.category,
                        outcome.category_evidence,
                        outcome.likely_fix,
                    )
                )
            )
            parts.append("</tr>")
        parts.append("</tbody></table>")
        for outcome in data.outcomes:
            log = data.event_logs.get(outcome.event_log_ref)
            if log:
                title = f"{outcome.task_id} {outcome.agent} repeat {outcome.repeat}"
                parts.append(
                    f"<details><summary>Event log: {escape(title)}</summary>"
                    f"<pre>{escape(log)}</pre></details>"
                )
    return "\n".join(parts)


def render_report(runs: Sequence[RunReportData]) -> str:
    sections = "\n".join(_run_section(data) for data in runs)
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        f'<meta http-equiv="Content-Security-Policy" content="{CONTENT_POLICY}">'
        f"<title>local-agent-doctor report</title><style>{STYLE}</style></head><body>"
        f"<h1>local-agent-doctor report</h1>\n{sections}\n</body></html>\n"
    )
