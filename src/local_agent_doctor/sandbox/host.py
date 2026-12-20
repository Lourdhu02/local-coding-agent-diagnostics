import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from local_agent_doctor.agents.base import Launch
from local_agent_doctor.process import CommandRunner, ProcessResult
from local_agent_doctor.sandbox.base import CONFIG_FOLDER, AgentView
from local_agent_doctor.sandbox.workspace import PreparedWorkspace
from local_agent_doctor.store.records import SandboxMode

UNSANDBOXED_WARNING = (
    "Warning: --sandbox none runs each tool directly on this machine, with access to your files "
    "and network. The run is marked unsandboxed and is not accepted into the public table."
)
CHECK_TIMEOUT_S = 120.0


class HostSandbox:
    def __init__(
        self,
        server_url: str,
        assets_root: Path,
        runner: CommandRunner,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self.server_url = server_url
        self.assets_root = assets_root
        self.runner = runner
        self.environ = dict(os.environ if environ is None else environ)

    @property
    def mode(self) -> SandboxMode:
        return SandboxMode.NONE

    @property
    def image_ref(self) -> str:
        return ""

    def open(self) -> None:
        return None

    def close(self) -> None:
        return None

    def version_prefix(self) -> tuple[str, ...]:
        return ()

    def view(self, prepared: PreparedWorkspace) -> AgentView:
        return AgentView(
            workspace=str(prepared.workspace),
            run_dir=str(prepared.run_dir),
            config_dir=str(prepared.run_dir / CONFIG_FOLDER),
            assets=str(self.assets_root),
            python=sys.executable,
            server_url=self.server_url,
        )

    def run_agent(
        self, prepared: PreparedWorkspace, launch: Launch, timeout_s: float
    ) -> ProcessResult:
        env = dict(self.environ)
        env.update(launch.env)
        return self.runner.run(
            launch.argv,
            cwd=str(prepared.workspace),
            env=env,
            stdin_text=launch.stdin_text,
            timeout_s=timeout_s,
        )

    def run_python(self, prepared: PreparedWorkspace, args: Sequence[str]) -> ProcessResult:
        return self.runner.run(
            [sys.executable, *args],
            cwd=str(prepared.workspace),
            env=self.environ,
            timeout_s=CHECK_TIMEOUT_S,
        )
