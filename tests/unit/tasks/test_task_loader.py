import shutil
from pathlib import Path

import pytest

from local_agent_doctor.tasks.definition import McpMode, TaskGroup, UnknownTaskError
from local_agent_doctor.tasks.loader import TaskDefinitionError, load_suite, load_task
from local_agent_doctor.tasks.locate import default_tasks_root

TASKS_ROOT = default_tasks_root()


def copy_task(task_id: str, destination: Path) -> Path:
    target = destination / task_id
    shutil.copytree(TASKS_ROOT / task_id, target, ignore=shutil.ignore_patterns("expected"))
    return target


def test_suite_holds_twenty_tasks_in_seven_groups() -> None:
    suite = load_suite(TASKS_ROOT)
    assert suite.version == "0.1.0"
    assert len(suite.tasks) == 20
    assert {task.group for task in suite.tasks} == set(TaskGroup)
    assert [task.number for task in suite.tasks] == [f"t{index:02d}" for index in range(1, 21)]


def test_mcp_and_subagent_flags_match_the_groups() -> None:
    suite = load_suite(TASKS_ROOT)
    for task in suite.tasks:
        assert task.needs_mcp == (task.group is TaskGroup.CALL_MCP_TOOL)
        assert task.subagents == (task.group is TaskGroup.START_SUBAGENT)
    assert suite.get("t13-mcp-many-tools").mcp is McpMode.MANY_TOOLS


def test_select_accepts_ids_numbers_and_groups() -> None:
    suite = load_suite(TASKS_ROOT)
    chosen = suite.select(["t02", "run-command", "t01-edit-constant"])
    assert [task.number for task in chosen] == ["t01", "t02", "t09", "t10", "t11"]
    assert len(suite.select([])) == 20
    with pytest.raises(UnknownTaskError):
        suite.select(["t99"])


def test_prompts_render_with_generated_facts() -> None:
    suite = load_suite(TASKS_ROOT)
    prompt = suite.get("t19-long-prompt-early-instruction").render_prompt(
        {"reference_text": "background"}
    )
    assert prompt.startswith("Your task: create a file named `ACKNOWLEDGED.txt`")
    assert suite.largest_prompt_chars > 80000


def test_fixture_with_tool_configuration_is_rejected(tmp_path: Path) -> None:
    folder = copy_task("t01-edit-constant", tmp_path)
    (folder / "fixture" / "settings.local.json").write_text("{}", encoding="utf-8")
    with pytest.raises(TaskDefinitionError) as raised:
        load_task(folder, forbidden_names=["settings.local.json"])
    assert "tool configuration" in str(raised.value)


def test_mismatched_id_unknown_group_and_bad_limits_are_reported(tmp_path: Path) -> None:
    folder = copy_task("t01-edit-constant", tmp_path)
    (folder / "task.yaml").write_text(
        "id: other\ngroup: juggling\ntime_limit_s: 0\nturn_limit: 30\n"
        "detects: [no-such-category]\nchecks: []\n",
        encoding="utf-8",
    )
    with pytest.raises(TaskDefinitionError) as raised:
        load_task(folder)
    problems = " ".join(raised.value.problems)
    for expected in ("must match", "unknown group", "time_limit_s", "unknown category", "checks"):
        assert expected in problems


def test_prompt_placeholder_without_fact_is_reported(tmp_path: Path) -> None:
    folder = copy_task("t01-edit-constant", tmp_path)
    (folder / "prompt.md").write_text("Write $missing into answer.txt.", encoding="utf-8")
    with pytest.raises(TaskDefinitionError) as raised:
        load_task(folder)
    assert "placeholder" in str(raised.value)
