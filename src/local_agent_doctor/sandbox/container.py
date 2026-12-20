import os
import shutil
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from local_agent_doctor.agents.base import Launch
from local_agent_doctor.process import CommandRunner, ProcessResult
from local_agent_doctor.sandbox.base import CONFIG_FOLDER, AgentView, SandboxError
from local_agent_doctor.sandbox.workspace import PreparedWorkspace
from local_agent_doctor.store.records import SandboxMode

CONTAINER_WORKSPACE = "/workspace"
CONTAINER_RUN_DIR = "/doctor-run"
CONTAINER_ASSETS = "/doctor-assets"
CONTAINER_PYTHON = "python3"
SERVER_ALIAS = "model-server"
HOST_GATEWAY = "host.docker.internal"
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", "0.0.0.0"})
RUNTIMES = ("docker", "podman")
CONTROL_TIMEOUT_S = 120.0
PIDS_LIMIT = "512"


@dataclass(frozen=True)
class ContainerRuntime:
    name: str
    executable: str


def find_runtime(
    which: Callable[[str], str | None] = shutil.which, preferred: str | None = None
) -> ContainerRuntime | None:
    for name in (preferred,) if preferred else RUNTIMES:
        found = which(name)
        if found:
            return ContainerRuntime(name, found)
    return None


@dataclass(frozen=True)
class ServerRoute:
    target_host: str
    port: int
    path: str
    uses_host_gateway: bool

    @property
    def inside_url(self) -> str:
        return f"http://{SERVER_ALIAS}:{self.port}{self.path}"


def route_for(server_url: str) -> ServerRoute:
    parts = urlsplit(server_url)
    host = parts.hostname or ""
    port = parts.port or (443 if parts.scheme == "https" else 80)
    local = host in LOCAL_HOSTS
    return ServerRoute(
        target_host=HOST_GATEWAY if local else host,
        port=port,
        path=parts.path.rstrip("/"),
        uses_host_gateway=local,
    )


def _mount(source: Path, target: str, read_only: bool = False) -> list[str]:
    spec = f"type=bind,source={source.resolve()},target={target}"
    return ["--mount", spec + (",readonly" if read_only else "")]


def _user_args() -> list[str]:
    getuid = getattr(os, "getuid", None)
    getgid = getattr(os, "getgid", None)
    if getuid is None or getgid is None:
        return []
    return ["--user", f"{getuid()}:{getgid()}"]


class ContainerSandbox:
    def __init__(
        self,
        runtime: ContainerRuntime,
        image: str,
        server_url: str,
        run_id: str,
        assets_root: Path,
        runner: CommandRunner,
        relay_image: str,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self.runtime = runtime
        self.image = image
        self.route = route_for(server_url)
        self.run_id = run_id
        self.assets_root = assets_root
        self.runner = runner
        self.relay_image = relay_image
        self.environ = dict(os.environ if environ is None else environ)
        self.network = f"lad-net-{run_id[:12]}"
        self.relay = f"lad-relay-{run_id[:12]}"
        self._image_ref = image
        self._opened = False

    @property
    def mode(self) -> SandboxMode:
        return SandboxMode.CONTAINER

    @property
    def image_ref(self) -> str:
        return self._image_ref

    def _control(self, argv: Sequence[str]) -> ProcessResult:
        return self.runner.run(argv, env=self.environ, timeout_s=CONTROL_TIMEOUT_S)

    def network_create_argv(self) -> list[str]:
        return [self.runtime.executable, "network", "create", "--internal", self.network]

    def relay_argv(self) -> list[str]:
        argv = [self.runtime.executable, "run", "-d", "--rm", "--name", self.relay]
        if self.route.uses_host_gateway:
            argv += ["--add-host", f"{HOST_GATEWAY}:host-gateway"]
        argv += [
            self.relay_image,
            f"TCP-LISTEN:{self.route.port},fork,reuseaddr",
            f"TCP:{self.route.target_host}:{self.route.port}",
        ]
        return argv

    def relay_connect_argv(self) -> list[str]:
        return [
            self.runtime.executable,
            "network",
            "connect",
            "--alias",
            SERVER_ALIAS,
            self.network,
            self.relay,
        ]

    def digest_argv(self) -> list[str]:
        return [
            self.runtime.executable,
            "image",
            "inspect",
            "--format",
            "{{index .RepoDigests 0}}",
            self.image,
        ]

    def close_argvs(self) -> list[list[str]]:
        return [
            [self.runtime.executable, "rm", "-f", self.relay],
            [self.runtime.executable, "network", "rm", self.network],
        ]

    def open(self) -> None:
        for argv in (self.network_create_argv(), self.relay_argv(), self.relay_connect_argv()):
            result = self._control(argv)
            if not result.succeeded:
                self.close()
                detail = (result.stderr.strip() or result.stdout.strip())[:300]
                raise SandboxError(f"{' '.join(argv[1:3])} failed: {detail}")
        digest = self._control(self.digest_argv())
        if digest.succeeded and digest.stdout.strip():
            self._image_ref = digest.stdout.strip()
        self._opened = True

    def close(self) -> None:
        for argv in self.close_argvs():
            self._control(argv)
        self._opened = False

    def version_prefix(self) -> tuple[str, ...]:
        return (self.runtime.executable, "run", "--rm", "--network", "none", self.image)

    def view(self, prepared: PreparedWorkspace) -> AgentView:
        return AgentView(
            workspace=CONTAINER_WORKSPACE,
            run_dir=CONTAINER_RUN_DIR,
            config_dir=f"{CONTAINER_RUN_DIR}/{CONFIG_FOLDER}",
            assets=CONTAINER_ASSETS,
            python=CONTAINER_PYTHON,
            server_url=self.route.inside_url,
        )

    def container_name(self, prepared: PreparedWorkspace) -> str:
        return f"lad-{self.run_id[:12]}-{prepared.root.name}".lower()

    def agent_argv(self, prepared: PreparedWorkspace, launch: Launch) -> list[str]:
        argv = [self.runtime.executable, "run", "--rm", "--name", self.container_name(prepared)]
        argv += ["--network", self.network]
        argv += ["--cap-drop", "ALL", "--security-opt", "no-new-privileges"]
        argv += ["--pids-limit", PIDS_LIMIT, *_user_args()]
        argv += _mount(prepared.workspace, CONTAINER_WORKSPACE)
        argv += _mount(prepared.run_dir, CONTAINER_RUN_DIR)
        argv += _mount(self.assets_root, CONTAINER_ASSETS, read_only=True)
        argv += ["-w", CONTAINER_WORKSPACE, "-e", f"HOME={CONTAINER_RUN_DIR}/home"]
        if launch.stdin_text is not None:
            argv.append("-i")
        for name, value in sorted(launch.env.items()):
            argv += ["-e", name if name in launch.secret_env else f"{name}={value}"]
        return [*argv, self.image, *launch.argv]

    def run_agent(
        self, prepared: PreparedWorkspace, launch: Launch, timeout_s: float
    ) -> ProcessResult:
        if not self._opened:
            raise SandboxError("the sandbox network is not open")
        env = dict(self.environ)
        env.update({name: launch.env[name] for name in launch.secret_env})
        try:
            return self.runner.run(
                self.agent_argv(prepared, launch),
                env=env,
                stdin_text=launch.stdin_text,
                timeout_s=timeout_s,
            )
        finally:
            self._control([self.runtime.executable, "rm", "-f", self.container_name(prepared)])

    def python_argv(self, prepared: PreparedWorkspace, args: Sequence[str]) -> list[str]:
        return [
            self.runtime.executable,
            "run",
            "--rm",
            "--network",
            "none",
            *_user_args(),
            *_mount(prepared.workspace, CONTAINER_WORKSPACE),
            "-w",
            CONTAINER_WORKSPACE,
            self.image,
            CONTAINER_PYTHON,
            *args,
        ]

    def run_python(self, prepared: PreparedWorkspace, args: Sequence[str]) -> ProcessResult:
        return self.runner.run(
            self.python_argv(prepared, args), env=self.environ, timeout_s=CONTROL_TIMEOUT_S
        )
