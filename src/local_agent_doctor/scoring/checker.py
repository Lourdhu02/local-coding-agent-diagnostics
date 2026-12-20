from dataclasses import dataclass

from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.scoring.checks import CHECKS, CheckFailure, CheckSpecError, unknown_kinds
from local_agent_doctor.scoring.context import CheckContext
from local_agent_doctor.tasks.definition import Suite, TaskDefinition


@dataclass(frozen=True)
class CheckReport:
    failures: tuple[CheckFailure, ...] = ()

    @property
    def passed(self) -> bool:
        return not self.failures

    @property
    def hint(self) -> Category | None:
        for failure in self.failures:
            if failure.hint is not None:
                return failure.hint
        return None

    @property
    def summary(self) -> str:
        return "; ".join(failure.detail for failure in self.failures)


def run_checks(task: TaskDefinition, ctx: CheckContext) -> CheckReport:
    failures: list[CheckFailure] = []
    for spec in task.checks:
        check = CHECKS.get(spec.kind)
        if check is None:
            raise CheckSpecError(f"{task.task_id}: unknown check kind {spec.kind}")
        try:
            failure = check(ctx, spec.params)
        except CheckSpecError as error:
            raise CheckSpecError(f"{task.task_id}: {spec.kind}: {error}") from error
        if failure is not None:
            failures.append(failure)
    return CheckReport(tuple(failures))


def suite_check_problems(suite: Suite) -> list[str]:
    problems: list[str] = []
    for task in suite.tasks:
        problems.extend(
            f"{task.task_id}: unknown check kind {kind}"
            for kind in unknown_kinds([spec.kind for spec in task.checks])
        )
    return problems
