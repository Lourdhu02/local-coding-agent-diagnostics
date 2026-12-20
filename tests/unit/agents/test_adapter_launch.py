import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

import pytest

from local_agent_doctor.agents.base import (
    LaunchRequest,
    McpServerLaunch,
    join_path,
    relative_to_workspace,
)
from local_agent_doctor.agents.detect import detect_agent
from local_agent_doctor.agents.registry import (
    UnknownAgentError,
    adapter_for_surface,
    agent_ids,
    all_adapters,
    forbidden_config_names,
    get_adapter,
)
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.servers.surfaces import PLACEHOLDER_KEY, ApiSurface

MCP = McpServerLaunch(
    "tasktools", "python3", ("/doctor-assets/mcp_test_server.py", "--mode", "single-tool")
)


BASE_REQUEST = LaunchRequest(
    workspace="/workspace",
    config_dir="/doctor-run/config",
    server_url="http://model-server:8000",
    model="qwen3-coder",
    prompt="Set the timeout to 45.",
    turn_limit=30,
    context_length=65536,
)


def request(**changes: Any) -> LaunchRequest:
    return replace(BASE_REQUEST, **changes)


def option(argv: Sequence[str], name: str) -> str:
    return argv[list(argv).index(name) + 1]


def test_registry_has_one_adapter_per_surface() -> None:
    surfaces = [adapter.capabilities.api_surface for adapter in all_adapters()]
    assert sorted(surfaces) == sorted(ApiSurface)
    assert len(set(agent_ids())) == 3
    for adapter in all_adapters():
        assert get_adapter(adapter.agent_id).agent_id == adapter.agent_id
    with pytest.raises(UnknownAgentError):
        get_adapter("nothing")


def test_project_configuration_names_are_collected_from_adapters() -> None:
    names = forbidden_config_names()
    assert "AGENTS.md" in names
    assert all(adapter.project_config_names <= names for adapter in all_adapters())


def test_messages_launch_sets_server_permissions_and_stdin_prompt() -> None:
    launch = adapter_for_surface(ApiSurface.ANTHROPIC_MESSAGES).build_launch(request())
    argv = launch.argv
    assert "--bare" in argv
    assert option(argv, "--output-format") == "stream-json"
    assert option(argv, "--permission-mode") == "acceptEdits"
    assert option(argv, "--max-turns") == "30"
    assert "Bash" in option(argv, "--allowedTools")
    assert launch.stdin_text == "Set the timeout to 45."
    assert "http://model-server:8000" in launch.env.values()
    assert PLACEHOLDER_KEY in launch.env.values()
    assert "/doctor-run/config" in launch.env.values()
    assert launch.secret_env == frozenset()
    assert launch.files == {}


def test_messages_launch_with_mcp_writes_config_and_allows_server_tools() -> None:
    launch = adapter_for_surface(ApiSurface.ANTHROPIC_MESSAGES).build_launch(request(mcp=MCP))
    assert option(launch.argv, "--mcp-config") == "/doctor-run/config/mcp.json"
    assert "mcp__tasktools" in option(launch.argv, "--allowedTools")
    servers = json.loads(launch.files["mcp.json"])["mcpServers"]
    assert servers["tasktools"]["command"] == "python3"


def test_disable_betas_is_an_option_recorded_in_settings() -> None:
    adapter = get_adapter(adapter_for_surface(ApiSurface.ANTHROPIC_MESSAGES).agent_id, True)
    launch = adapter.build_launch(request())
    assert "1" in launch.env.values()
    assert launch.settings["disable_experimental_betas"] == "1"


def test_chat_launch_writes_provider_config_with_tools_on() -> None:
    launch = adapter_for_surface(ApiSurface.OPENAI_CHAT).build_launch(request(mcp=MCP))
    assert launch.argv[-1] == "Set the timeout to 45."
    assert option(launch.argv, "--model") == "local/qwen3-coder"
    assert "--auto" in launch.argv and "--standalone" in launch.argv
    config = json.loads(next(iter(launch.files.values())))
    provider = config["provider"]["local"]
    assert provider["settings"]["baseURL"] == "http://model-server:8000/v1"
    model = provider["models"]["qwen3-coder"]
    assert model["capabilities"]["tools"] is True
    assert model["limit"]["context"] == 65536
    assert config["mcp"]["tasktools"]["command"][0] == "python3"
    assert all(
        value.startswith("/doctor-run/config/")
        for key, value in launch.env.items()
        if key.startswith("XDG_")
    )


def test_responses_launch_uses_overrides_and_stdin() -> None:
    adapter = adapter_for_surface(ApiSurface.OPENAI_RESPONSES)
    launch = adapter.build_launch(request(mcp=MCP))
    argv = list(launch.argv)
    assert argv[-1] == "-"
    assert option(argv, "-C") == "/workspace"
    assert option(argv, "--sandbox") == "workspace-write"
    overrides = [argv[index + 1] for index, value in enumerate(argv) if value == "-c"]
    assert 'model_providers.local.base_url="http://model-server:8000/v1"' in overrides
    assert 'model_providers.local.wire_api="responses"' in overrides
    assert any(value.startswith("mcp_servers.tasktools.args=") for value in overrides)
    assert launch.stdin_text == "Set the timeout to 45."
    assert adapter.mcp_unsupported_reason().endswith("issues/26234)")
    assert adapter.subagent_unsupported_reason()


def test_real_key_is_marked_secret() -> None:
    for adapter in all_adapters():
        launch = adapter.build_launch(request(api_key="real-key-value"))
        assert len(launch.secret_env) == 1
        [name] = launch.secret_env
        assert launch.env[name] == "real-key-value"
        assert "real-key-value" not in " ".join(launch.argv)
        assert "real-key-value" not in json.dumps(dict(launch.settings))


def test_path_helpers() -> None:
    assert join_path("/doctor-run/config", "mcp.json") == "/doctor-run/config/mcp.json"
    assert join_path("C:\\runs\\config", "mcp.json") == "C:\\runs\\config\\mcp.json"
    assert relative_to_workspace("/workspace/a/b.txt", "/workspace") == "a/b.txt"
    assert relative_to_workspace("C:\\w\\a.txt", "C:\\w") == "a.txt"
    assert relative_to_workspace("./a.txt", "/workspace") == "a.txt"


class FakeRunner:
    def __init__(self, result: ProcessResult) -> None:
        self.result = result
        self.calls: list[list[str]] = []

    def run(
        self,
        argv: Sequence[str],
        *,
        cwd: str | None = None,
        env: Mapping[str, str] | None = None,
        stdin_text: str | None = None,
        timeout_s: float | None = None,
    ) -> ProcessResult:
        self.calls.append(list(argv))
        return self.result


def test_detection_on_host_and_in_image() -> None:
    adapter = adapter_for_surface(ApiSurface.OPENAI_CHAT)
    runner = FakeRunner(ProcessResult(exit_code=0, stdout="2.6.3\n", stderr=""))
    found = detect_agent(adapter, runner, which=lambda name: "/usr/bin/" + name)
    assert (found.found, found.version) == (True, "2.6.3")
    missing = detect_agent(adapter, runner, which=lambda name: None)
    assert not missing.found
    in_image = detect_agent(adapter, runner, prefix=("docker", "run", "--rm", "img"))
    assert runner.calls[-1][:4] == ["docker", "run", "--rm", "img"]
    assert in_image.found
    failing = FakeRunner(ProcessResult(exit_code=127, stdout="", stderr="not found"))
    assert not detect_agent(adapter, failing, prefix=("docker",)).found


def test_version_parsing_takes_the_first_version_number() -> None:
    adapter = adapter_for_surface(ApiSurface.OPENAI_RESPONSES)
    assert adapter.parse_version("cli 0.179.0\n") == "0.179.0"
    assert adapter.parse_version("2.1.302 (build)") == "2.1.302"
    assert adapter.parse_version("no version") == ""
