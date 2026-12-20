from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from local_agent_doctor.process import ProcessResult


@dataclass
class RecordedCall:
    argv: list[str]
    cwd: str | None
    env: Mapping[str, str] | None
    stdin_text: str | None
    timeout_s: float | None


Responder = Callable[[RecordedCall], ProcessResult]


def ok(stdout: str = "") -> ProcessResult:
    return ProcessResult(exit_code=0, stdout=stdout, stderr="")


@dataclass
class FakeRunner:
    responder: Responder = field(default=lambda call: ok())
    calls: list[RecordedCall] = field(default_factory=list)

    def run(
        self,
        argv: Sequence[str],
        *,
        cwd: str | None = None,
        env: Mapping[str, str] | None = None,
        stdin_text: str | None = None,
        timeout_s: float | None = None,
    ) -> ProcessResult:
        call = RecordedCall(list(argv), cwd, env, stdin_text, timeout_s)
        self.calls.append(call)
        return self.responder(call)
