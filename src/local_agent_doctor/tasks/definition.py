from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from string import Template
from typing import Any

from local_agent_doctor.tasks.generators import generate


class TaskGroup(StrEnum):
    EDIT_FILE = "edit-file"
    EDIT_SEVERAL_FILES = "edit-several-files"
    RUN_COMMAND = "run-command"
    CALL_MCP_TOOL = "call-mcp-tool"
    START_SUBAGENT = "start-subagent"
    LONG_CONTEXT = "long-context"
    CHAIN_STEPS = "chain-steps"


GROUP_TITLES: Mapping[TaskGroup, str] = {
    TaskGroup.EDIT_FILE: "Edit a file",
    TaskGroup.EDIT_SEVERAL_FILES: "Edit several files",
    TaskGroup.RUN_COMMAND: "Run a command",
    TaskGroup.CALL_MCP_TOOL: "Call an MCP tool",
    TaskGroup.START_SUBAGENT: "Start a sub-agent",
    TaskGroup.LONG_CONTEXT: "Handle a long context",
    TaskGroup.CHAIN_STEPS: "Chain several steps",
}


class McpMode(StrEnum):
    NONE = "none"
    SINGLE_TOOL = "single-tool"
    MANY_TOOLS = "many-tools"
    STRUCTURED_ARGUMENTS = "structured-arguments"


@dataclass(frozen=True)
class CheckSpec:
    kind: str
    params: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TaskDefinition:
    task_id: str
    group: TaskGroup
    title: str
    prompt_template: str
    time_limit_s: int
    turn_limit: int
    mcp: McpMode
    subagents: bool
    generator: str
    detects: tuple[str, ...]
    checks: tuple[CheckSpec, ...]
    folder: Path

    @property
    def number(self) -> str:
        return self.task_id.split("-", 1)[0]

    @property
    def fixture(self) -> Path:
        return self.folder / "fixture"

    @property
    def expected(self) -> Path:
        return self.folder / "expected"

    @property
    def needs_mcp(self) -> bool:
        return self.mcp is not McpMode.NONE

    def render_prompt(self, facts: Mapping[str, str]) -> str:
        return Template(self.prompt_template).substitute(facts)


class UnknownTaskError(ValueError):
    pass


@dataclass(frozen=True)
class Suite:
    version: str
    tasks: tuple[TaskDefinition, ...]
    root: Path

    def get(self, task_id: str) -> TaskDefinition:
        for task in self.tasks:
            if task.task_id == task_id:
                return task
        raise UnknownTaskError(task_id)

    def select(self, selectors: Iterable[str]) -> list[TaskDefinition]:
        wanted = list(selectors)
        if not wanted:
            return list(self.tasks)
        chosen: list[TaskDefinition] = []
        for selector in wanted:
            matches = [task for task in self.tasks if _matches(task, selector)]
            if not matches:
                raise UnknownTaskError(selector)
            chosen.extend(task for task in matches if task not in chosen)
        return [task for task in self.tasks if task in chosen]

    @property
    def largest_prompt_chars(self) -> int:
        largest = 0
        for task in self.tasks:
            facts = generate(task.generator, 0).facts
            largest = max(largest, len(task.render_prompt(facts)))
        return largest


def _matches(task: TaskDefinition, selector: str) -> bool:
    return selector in (task.task_id, task.number, task.group.value)
