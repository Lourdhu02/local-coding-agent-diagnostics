from collections.abc import Iterable
from enum import IntEnum


class ExitCode(IntEnum):
    OK = 0
    TASKS_FAILED = 1
    USAGE = 2
    SERVER = 3
    NO_AGENT = 4
    SANDBOX = 5
    RUN_ERRORS = 6
    INTERRUPTED = 130


def exit_code_for_outcomes(outcomes: Iterable[str]) -> ExitCode:
    seen = set(outcomes)
    if "error" in seen:
        return ExitCode.RUN_ERRORS
    if "fail" in seen:
        return ExitCode.TASKS_FAILED
    return ExitCode.OK
