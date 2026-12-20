import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from string import Template
from typing import Any

import yaml

from local_agent_doctor.agents.events import EventLog
from local_agent_doctor.process import ProcessResult, SubprocessRunner
from local_agent_doctor.sandbox.workspace import PreparedWorkspace, create_workspace
from local_agent_doctor.scoring.context import CheckContext, McpCall
from local_agent_doctor.tasks.definition import Suite, TaskDefinition
from local_agent_doctor.tasks.loader import load_suite
from local_agent_doctor.tasks.locate import default_tasks_root

FIXTURE_SEED = 7


@dataclass(frozen=True)
class ExpectedCase:
    task: TaskDefinition
    name: str
    data: Mapping[str, Any]

    @property
    def passes(self) -> bool:
        return bool(self.data["passes"])

    @property
    def category(self) -> str | None:
        value = self.data.get("category")
        return str(value) if value is not None else None


def load_default_suite() -> Suite:
    return load_suite(default_tasks_root())


def iter_cases(suite: Suite) -> Iterator[ExpectedCase]:
    for task in suite.tasks:
        for path in sorted(task.expected.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            yield ExpectedCase(task=task, name=path.stem, data=data)


def _render(value: Any, facts: Mapping[str, str]) -> Any:
    if isinstance(value, str):
        return Template(value).safe_substitute(facts)
    if isinstance(value, list):
        return [_render(item, facts) for item in value]
    if isinstance(value, dict):
        return {key: _render(item, facts) for key, item in value.items()}
    return value


def apply_case(case: ExpectedCase, prepared: PreparedWorkspace) -> None:
    facts = prepared.facts
    for edit in case.data.get("edits", []):
        target = prepared.workspace / edit["path"]
        text = target.read_text(encoding="utf-8")
        old = _render(edit["old"], facts)
        if old not in text:
            raise AssertionError(f"{case.task.task_id}/{case.name}: {old!r} not found")
        target.write_bytes(text.replace(old, _render(edit["new"], facts), 1).encode("utf-8"))
    for relative, content in case.data.get("files", {}).items():
        target = prepared.workspace / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(_render(content, facts).encode("utf-8"))
    for relative in case.data.get("delete", []):
        (prepared.workspace / relative).unlink()


def case_events(case: ExpectedCase, facts: Mapping[str, str]) -> EventLog:
    return EventLog.from_dicts(_render(case.data.get("events", []), facts))


def case_mcp_calls(case: ExpectedCase, facts: Mapping[str, str]) -> list[McpCall]:
    return [
        McpCall(
            tool=item["tool"],
            arguments=_render(item.get("arguments", {}), facts),
            valid=bool(item.get("valid", True)),
            errors=tuple(item.get("errors", [])),
        )
        for item in case.data.get("mcp_calls", [])
    ]


def case_process(case: ExpectedCase) -> ProcessResult:
    process = case.data.get("process", {})
    return ProcessResult(
        exit_code=process.get("exit_code", 0),
        stdout="",
        stderr="",
        started=process.get("started", True),
        timed_out=process.get("timed_out", False),
    )


def local_python(workspace: Path) -> Any:
    def run(args: Sequence[str]) -> ProcessResult:
        return SubprocessRunner().run([sys.executable, *args], cwd=str(workspace), timeout_s=60)

    return run


def prepare_case(case: ExpectedCase, root: Path) -> tuple[PreparedWorkspace, CheckContext]:
    prepared = create_workspace(case.task, root, FIXTURE_SEED)
    apply_case(case, prepared)
    context = CheckContext(
        workspace=prepared.workspace,
        original=prepared.original,
        facts=prepared.facts,
        events=case_events(case, prepared.facts),
        mcp_calls=case_mcp_calls(case, prepared.facts),
        run_python=local_python(prepared.workspace),
    )
    return prepared, context
