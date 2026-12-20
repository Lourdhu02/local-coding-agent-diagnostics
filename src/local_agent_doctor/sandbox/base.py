from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from local_agent_doctor.agents.base import Launch
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.sandbox.workspace import PreparedWorkspace
from local_agent_doctor.store.records import SandboxMode

CONFIG_FOLDER = "config"
MCP_SERVER_SCRIPT = "mcp_test_server.py"


class SandboxError(RuntimeError):
    pass


@dataclass(frozen=True)
class AgentView:
    workspace: str
    run_dir: str
    config_dir: str
    assets: str
    python: str
    server_url: str


class Sandbox(Protocol):
    @property
    def mode(self) -> SandboxMode: ...

    @property
    def image_ref(self) -> str: ...

    def open(self) -> None: ...

    def close(self) -> None: ...

    def version_prefix(self) -> tuple[str, ...]: ...

    def view(self, prepared: PreparedWorkspace) -> AgentView: ...

    def run_agent(
        self, prepared: PreparedWorkspace, launch: Launch, timeout_s: float
    ) -> ProcessResult: ...

    def run_python(self, prepared: PreparedWorkspace, args: Sequence[str]) -> ProcessResult: ...
