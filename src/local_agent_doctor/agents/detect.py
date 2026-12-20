import shutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from local_agent_doctor.agents.base import AgentAdapter
from local_agent_doctor.process import CommandRunner

VERSION_TIMEOUT_S = 60.0


@dataclass(frozen=True)
class AgentPresence:
    agent_id: str
    found: bool
    version: str = ""
    detail: str = ""


def detect_agent(
    adapter: AgentAdapter,
    runner: CommandRunner,
    prefix: Sequence[str] = (),
    which: Callable[[str], str | None] = shutil.which,
) -> AgentPresence:
    if not prefix and which(adapter.executable) is None:
        return AgentPresence(adapter.agent_id, False, detail=f"{adapter.executable} not on PATH")
    result = runner.run([*prefix, *adapter.version_argv()], timeout_s=VERSION_TIMEOUT_S)
    if not result.started:
        return AgentPresence(adapter.agent_id, False, detail=result.stderr.strip()[:200])
    if result.exit_code != 0:
        detail = (result.stderr.strip() or result.stdout.strip())[:200]
        return AgentPresence(adapter.agent_id, False, detail=detail or "version check failed")
    version = adapter.parse_version(result.stdout) or adapter.parse_version(result.stderr)
    return AgentPresence(adapter.agent_id, True, version=version)
