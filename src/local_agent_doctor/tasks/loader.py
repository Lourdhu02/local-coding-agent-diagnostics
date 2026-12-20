from collections.abc import Iterable, Mapping
from pathlib import Path
from string import Template
from typing import Any, TypeVar

import yaml

from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.tasks.definition import (
    CheckSpec,
    McpMode,
    Suite,
    TaskDefinition,
    TaskGroup,
)
from local_agent_doctor.tasks.generators import GENERATORS, generate

SUITE_FILE = "suite.yaml"
TASK_FILE = "task.yaml"
PROMPT_FILE = "prompt.md"

EnumType = TypeVar("EnumType", TaskGroup, McpMode)


class TaskDefinitionError(ValueError):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def _read_yaml(path: Path) -> dict[str, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise TaskDefinitionError([f"{path.name}: expected a mapping"])
    return loaded


def _positive_int(data: Mapping[str, Any], key: str, problems: list[str], task_id: str) -> int:
    value = data.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        problems.append(f"{task_id}: {key} must be a positive integer")
        return 1
    return value


def _parse_checks(raw: Any, problems: list[str], task_id: str) -> tuple[CheckSpec, ...]:
    if not isinstance(raw, list) or not raw:
        problems.append(f"{task_id}: checks must be a non-empty list")
        return ()
    checks: list[CheckSpec] = []
    for item in raw:
        if not isinstance(item, dict) or not isinstance(item.get("kind"), str):
            problems.append(f"{task_id}: every check needs a kind")
            continue
        params = {key: value for key, value in item.items() if key != "kind"}
        checks.append(CheckSpec(kind=item["kind"], params=params))
    return tuple(checks)


def _enum_value(
    enum_type: type[EnumType], raw: Any, problems: list[str], message: str
) -> EnumType | None:
    try:
        return enum_type(raw)
    except ValueError:
        problems.append(message)
        return None


def forbidden_entries(fixture: Path, forbidden_names: Iterable[str]) -> list[str]:
    names = {name.lower() for name in forbidden_names}
    if not fixture.is_dir():
        return []
    return sorted(
        path.relative_to(fixture).as_posix()
        for path in fixture.rglob("*")
        if path.name.lower() in names
    )


def load_task(folder: Path, forbidden_names: Iterable[str] = ()) -> TaskDefinition:
    problems: list[str] = []
    task_id = folder.name
    data = _read_yaml(folder / TASK_FILE)
    if data.get("id") != task_id:
        problems.append(f"{task_id}: id in {TASK_FILE} must match the folder name")
    group = _enum_value(TaskGroup, data.get("group"), problems, f"{task_id}: unknown group")
    mcp = _enum_value(McpMode, data.get("mcp", "none"), problems, f"{task_id}: unknown mcp mode")
    generator = str(data.get("generator", "none"))
    if generator not in GENERATORS:
        problems.append(f"{task_id}: unknown generator {generator}")
    detects = tuple(str(item) for item in data.get("detects", []))
    known_categories = {category.value for category in Category}
    problems.extend(
        f"{task_id}: unknown category {item}" for item in detects if item not in known_categories
    )
    prompt_path = folder / PROMPT_FILE
    prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.is_file() else ""
    if not prompt.strip():
        problems.append(f"{task_id}: {PROMPT_FILE} is missing or empty")
    elif generator in GENERATORS:
        try:
            Template(prompt).substitute(generate(generator, 0).facts)
        except (KeyError, ValueError) as missing:
            problems.append(f"{task_id}: prompt placeholder not provided: {missing}")
    if not (folder / "fixture").is_dir():
        problems.append(f"{task_id}: fixture folder is missing")
    problems.extend(
        f"{task_id}: fixture holds tool configuration {entry}"
        for entry in forbidden_entries(folder / "fixture", forbidden_names)
    )
    time_limit = _positive_int(data, "time_limit_s", problems, task_id)
    turn_limit = _positive_int(data, "turn_limit", problems, task_id)
    checks = _parse_checks(data.get("checks"), problems, task_id)
    if problems or group is None or mcp is None:
        raise TaskDefinitionError(problems)
    return TaskDefinition(
        task_id=task_id,
        group=group,
        title=str(data.get("title", task_id)),
        prompt_template=prompt,
        time_limit_s=time_limit,
        turn_limit=turn_limit,
        mcp=mcp,
        subagents=bool(data.get("subagents", False)),
        generator=generator,
        detects=detects,
        checks=checks,
        folder=folder,
    )


def load_suite(root: Path, forbidden_names: Iterable[str] = ()) -> Suite:
    suite_data = _read_yaml(root / SUITE_FILE)
    version = suite_data.get("version")
    task_ids = suite_data.get("tasks")
    if not isinstance(version, str) or not isinstance(task_ids, list):
        raise TaskDefinitionError([f"{SUITE_FILE}: needs a version and a task list"])
    forbidden = list(forbidden_names)
    problems: list[str] = []
    tasks: list[TaskDefinition] = []
    for task_id in task_ids:
        try:
            tasks.append(load_task(root / str(task_id), forbidden))
        except (TaskDefinitionError, FileNotFoundError) as error:
            problems.append(str(error))
    if problems:
        raise TaskDefinitionError(problems)
    return Suite(version=version, tasks=tuple(tasks), root=root)
