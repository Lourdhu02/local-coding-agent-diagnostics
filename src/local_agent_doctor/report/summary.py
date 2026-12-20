from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from local_agent_doctor.store.records import (
    ProbeFindingRecord,
    RunRecord,
    SetupRecord,
    TaskOutcomeRecord,
)

OUTCOME_ORDER = ("pass", "fail", "error", "not-supported")


@dataclass(frozen=True)
class TaskLine:
    task_id: str
    agent: str
    total: int
    counts: dict[str, int]
    categories: dict[str, int]
    likely_fixes: tuple[str, ...]
    evidence: str

    @property
    def short_task(self) -> str:
        return self.task_id.split("-", 1)[0]

    def text(self) -> str:
        if self.counts.get("not-supported") == self.total:
            return f"{self.short_task} {self.agent} not supported: {self.evidence}"
        parts = [f"{self.counts.get('pass', 0)} of {self.total} pass"]
        failed = self.counts.get("fail", 0)
        if failed:
            causes = ", ".join(name for name, _ in Counter(self.categories).most_common())
            parts.append(f"{failed} fail: {causes}" if causes else f"{failed} fail")
        errors = self.counts.get("error", 0)
        if errors:
            parts.append(f"{errors} error")
        return f"{self.short_task} {self.agent} " + ", ".join(parts)


def task_lines(outcomes: Iterable[TaskOutcomeRecord]) -> list[TaskLine]:
    grouped: dict[tuple[str, str], list[TaskOutcomeRecord]] = {}
    for outcome in outcomes:
        grouped.setdefault((outcome.agent, outcome.task_id), []).append(outcome)
    lines: list[TaskLine] = []
    for (agent, task_id), records in sorted(
        grouped.items(), key=lambda item: (item[0][1], item[0][0])
    ):
        categories = Counter(record.category for record in records if record.category)
        fixes = tuple(dict.fromkeys(record.likely_fix for record in records if record.likely_fix))
        evidence = next(
            (record.category_evidence for record in records if record.category_evidence), ""
        )
        lines.append(
            TaskLine(
                task_id=task_id,
                agent=agent,
                total=len(records),
                counts=dict(Counter(record.outcome for record in records)),
                categories=dict(categories),
                likely_fixes=fixes,
                evidence=evidence,
            )
        )
    return lines


def finding_lines(findings: Iterable[ProbeFindingRecord]) -> list[str]:
    lines: list[str] = []
    for finding in findings:
        scope = f" ({finding.surface})" if finding.surface else ""
        line = f"{finding.probe}{scope}: {finding.status}, {finding.evidence}"
        if finding.likely_fix:
            line += f"\n  {finding.likely_fix}"
        lines.append(line)
    return lines


def summary_text(
    run: RunRecord,
    setup: SetupRecord | None,
    findings: Sequence[ProbeFindingRecord],
    outcomes: Sequence[TaskOutcomeRecord],
    verbose: bool = False,
) -> str:
    state = f"{run.status.value}, sandbox {run.sandbox.value}, suite {run.suite_version}"
    out = [f"Run {run.run_id} ({state})"]
    if setup is not None and setup.missing:
        out.append(f"Setup incomplete, missing: {', '.join(setup.missing)}")
    shown = [f for f in findings if verbose or f.status in ("problem", "error")]
    if shown:
        out.append("")
        out.append("Server checks:")
        out.extend(finding_lines(shown))
    lines = task_lines(outcomes)
    if lines:
        out.append("")
        out.append("Tasks:")
        out.extend(line.text() for line in lines)
    fixes = list(dict.fromkeys(fix for line in lines for fix in line.likely_fixes))
    if fixes:
        out.append("")
        out.append("Likely fixes:")
        out.extend(f"- {fix}" for fix in fixes)
    totals = Counter(outcome.outcome for outcome in outcomes)
    if outcomes:
        out.append("")
        out.append(", ".join(f"{totals.get(name, 0)} {name}" for name in OUTCOME_ORDER))
    return "\n".join(out)


def summary_data(
    run: RunRecord,
    setup: SetupRecord | None,
    findings: Sequence[ProbeFindingRecord],
    outcomes: Sequence[TaskOutcomeRecord],
) -> dict[str, Any]:
    return {
        "run": run.to_dict(),
        "setup": None
        if setup is None
        else {
            "setup_id": setup.setup_id,
            "complete": setup.complete,
            "missing": list(setup.missing),
            "data": dict(setup.data),
        },
        "probe_findings": [finding.to_dict() for finding in findings],
        "tasks": [
            {
                "task_id": line.task_id,
                "agent": line.agent,
                "runs": line.total,
                "outcomes": line.counts,
                "categories": line.categories,
                "likely_fixes": list(line.likely_fixes),
                "summary": line.text(),
            }
            for line in task_lines(outcomes)
        ],
        "outcomes": [outcome.to_dict() for outcome in outcomes],
    }
