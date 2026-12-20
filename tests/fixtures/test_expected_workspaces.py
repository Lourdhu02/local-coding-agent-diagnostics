from pathlib import Path

import pytest
from expected_cases import (
    ExpectedCase,
    case_process,
    iter_cases,
    load_default_suite,
    prepare_case,
)

from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.scoring.checker import run_checks
from local_agent_doctor.scoring.outcomes import Outcome
from local_agent_doctor.scoring.verdict import judge
from local_agent_doctor.tasks.definition import TaskDefinition

SUITE = load_default_suite()
CASES = list(iter_cases(SUITE))


@pytest.mark.parametrize("case", CASES, ids=[f"{case.task.number}-{case.name}" for case in CASES])
def test_checker_verdict_matches_expected_workspace(case: ExpectedCase, tmp_path: Path) -> None:
    _, context = prepare_case(case, tmp_path / "case")
    report = run_checks(case.task, context)
    assert report.passed is case.passes, report.summary
    verdict = judge(case_process(case), context.events, report)
    if case.passes:
        assert verdict.outcome is Outcome.PASS
    else:
        assert verdict.outcome is Outcome.FAIL
        assert verdict.category == case.category, verdict.evidence


def test_every_category_is_produced_by_some_expected_case() -> None:
    produced = {case.category for case in CASES if case.category}
    expected = {category.value for category in Category} - {"agent-crash"}
    assert expected <= produced


@pytest.mark.parametrize("task", SUITE.tasks, ids=[task.number for task in SUITE.tasks])
def test_every_task_has_a_correct_case_and_one_per_detected_category(
    task: TaskDefinition,
) -> None:
    names = {case.name for case in CASES if case.task is task}
    assert "correct" in names
    for category in task.detects:
        assert f"wrong-{category}" in names


def test_every_wrong_case_names_its_category() -> None:
    for case in CASES:
        if case.passes:
            assert case.name == "correct"
        else:
            assert case.category is not None
            assert case.name == f"wrong-{case.category}"
