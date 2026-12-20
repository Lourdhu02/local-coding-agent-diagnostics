from pathlib import Path

import pytest
from fake_process_support import FakeRunner, RecordedCall, ok

from local_agent_doctor.agents.base import Launch
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.sandbox.base import SandboxError
from local_agent_doctor.sandbox.container import (
    ContainerRuntime,
    ContainerSandbox,
    find_runtime,
    route_for,
)
from local_agent_doctor.sandbox.workspace import PreparedWorkspace

RUNTIME = ContainerRuntime("docker", "docker")


def prepared(tmp_path: Path) -> PreparedWorkspace:
    root = tmp_path / "t01-opencode-1"
    (root / "workspace").mkdir(parents=True)
    (root / "run").mkdir()
    return PreparedWorkspace(root, root / "workspace", root / "run", {}, {}, 1)


def sandbox(
    tmp_path: Path, runner: FakeRunner, url: str = "http://127.0.0.1:8000"
) -> ContainerSandbox:
    return ContainerSandbox(
        RUNTIME,
        "example/sandbox:0.1.0",
        url,
        "abcdef1234567890",
        tmp_path / "assets",
        runner,
        "example/relay:1",
        environ={"PATH": "/usr/bin"},
    )


def digest_responder(call: RecordedCall) -> ProcessResult:
    if call.argv[1:3] == ["image", "inspect"]:
        return ok("example/sandbox@sha256:1234\n")
    return ok()


def test_runtime_lookup_prefers_docker_then_podman() -> None:
    assert find_runtime(lambda name: f"/usr/bin/{name}") == ContainerRuntime(
        "docker", "/usr/bin/docker"
    )
    only_podman = find_runtime(lambda name: "/bin/podman" if name == "podman" else None)
    assert only_podman == ContainerRuntime("podman", "/bin/podman")
    assert find_runtime(lambda name: None) is None
    assert find_runtime(lambda name: None, preferred="podman") is None


def test_local_server_is_reached_through_the_host_gateway() -> None:
    route = route_for("http://127.0.0.1:8000")
    assert (route.target_host, route.port, route.uses_host_gateway) == (
        "host.docker.internal",
        8000,
        True,
    )
    assert route.inside_url == "http://model-server:8000"
    remote = route_for("https://gpu-box:9443/base/")
    assert (remote.target_host, remote.port, remote.path) == ("gpu-box", 9443, "/base")


def test_open_creates_internal_network_and_relay_and_records_digest(tmp_path: Path) -> None:
    runner = FakeRunner(digest_responder)
    box = sandbox(tmp_path, runner)
    box.open()
    argvs = [call.argv for call in runner.calls]
    assert argvs[0] == ["docker", "network", "create", "--internal", "lad-net-abcdef123456"]
    assert "--add-host" in argvs[1] and argvs[1][-1] == "TCP:host.docker.internal:8000"
    assert argvs[2][-3:] == ["model-server", "lad-net-abcdef123456", "lad-relay-abcdef123456"]
    assert box.image_ref == "example/sandbox@sha256:1234"
    box.close()
    assert runner.calls[-1].argv == ["docker", "network", "rm", "lad-net-abcdef123456"]


def test_failed_network_setup_cleans_up_and_raises(tmp_path: Path) -> None:
    runner = FakeRunner(
        lambda call: ProcessResult(exit_code=1, stdout="", stderr="permission denied")
    )
    with pytest.raises(SandboxError):
        sandbox(tmp_path, runner).open()
    assert runner.calls[-1].argv[1:3] == ["network", "rm"]


def test_agent_container_mounts_only_task_folders_and_hides_secret_values(tmp_path: Path) -> None:
    runner = FakeRunner(digest_responder)
    box = sandbox(tmp_path, runner)
    work = prepared(tmp_path)
    launch = Launch(
        argv=("tool", "run"),
        env={"BASE_URL": "http://model-server:8000", "SERVER_KEY": "real-secret"},
        secret_env=frozenset({"SERVER_KEY"}),
        stdin_text="prompt",
    )
    with pytest.raises(SandboxError):
        box.run_agent(work, launch, 60)
    box.open()
    box.run_agent(work, launch, 60)
    run_call = next(call for call in runner.calls if call.argv[1:3] == ["run", "--rm"])
    argv = run_call.argv
    assert argv[argv.index("--network") + 1] == "lad-net-abcdef123456"
    mounts = [argv[index + 1] for index, value in enumerate(argv) if value == "--mount"]
    assert len(mounts) == 3
    assert mounts[2].endswith("target=/doctor-assets,readonly")
    assert "SERVER_KEY" in argv and "real-secret" not in " ".join(argv)
    assert run_call.env is not None and run_call.env["SERVER_KEY"] == "real-secret"
    assert "-i" in argv and run_call.stdin_text == "prompt"
    assert argv[-3:] == ["example/sandbox:0.1.0", "tool", "run"]
    assert runner.calls[-1].argv[1:3] == ["rm", "-f"]
    assert box.view(work).server_url == "http://model-server:8000"


def test_checks_run_in_a_container_without_network(tmp_path: Path) -> None:
    runner = FakeRunner()
    box = sandbox(tmp_path, runner)
    box.run_python(prepared(tmp_path), ["check.py"])
    argv = runner.calls[-1].argv
    assert argv[argv.index("--network") + 1] == "none"
    assert argv[-2:] == ["python3", "check.py"]
    assert box.version_prefix()[-1] == "example/sandbox:0.1.0"
