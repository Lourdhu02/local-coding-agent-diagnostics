from collections.abc import Callable
from datetime import UTC, datetime
from itertools import count
from pathlib import Path
from typing import Any

import httpx
import pytest
from fake_process_support import FakeRunner
from fake_server_support import json_response, routed_transport
from fake_tool_support import FakeChatTool

from local_agent_doctor.agents.registry import adapter_for_surface
from local_agent_doctor.exit_codes import ExitCode
from local_agent_doctor.runner.session import (
    Environment,
    RunOptions,
    ServerOptions,
    SessionError,
    probe_session,
    run_session,
)
from local_agent_doctor.servers.surfaces import ApiSurface
from local_agent_doctor.store.records import RunStatus, SandboxMode
from local_agent_doctor.store.sqlite_store import Store
from local_agent_doctor.tasks.locate import default_tasks_root

RESPONSES_TOOL = adapter_for_surface(ApiSurface.OPENAI_RESPONSES).agent_id
CHAT_REPLY = {
    "choices": [
        {
            "message": {
                "content": None,
                "tool_calls": [{"function": {"name": "read_file", "arguments": '{"path": "x"}'}}],
            }
        }
    ]
}


def chat_only_transport() -> httpx.MockTransport:
    return routed_transport(
        {
            ("GET", "/version"): {"version": "0.14.1"},
            ("GET", "/v1/models"): {"data": [{"id": "qwen3-coder", "max_model_len": 131072}]},
            ("POST", "/v1/chat/completions"): CHAT_REPLY,
        }
    )


def opencode_only(name: str) -> str | None:
    return f"/usr/bin/{name}" if name == "opencode" else None


def environment(
    tmp_path: Path,
    transport: httpx.BaseTransport,
    runner: FakeRunner,
    which: Callable[[str], str | None] = opencode_only,
) -> Environment:
    ids = count(1)
    return Environment(
        runner=runner,
        tasks_root=default_tasks_root(),
        transport=transport,
        which=which,
        environ={"PATH": "/usr/bin"},
        now=lambda: datetime(2026, 12, 20, 10, 0, tzinfo=UTC),
        new_id=lambda: f"{next(ids):016x}",
        work_root=tmp_path / "work",
    )


def every_tool(name: str) -> str:
    return f"/usr/bin/{name}"


def options(**changes: Any) -> RunOptions:
    values: dict[str, Any] = {
        "server": ServerOptions("http://127.0.0.1:8000"),
        "tasks": ("t01", "t02", "t12", "t15"),
        "repeats": 1,
        "sandbox": SandboxMode.NONE,
        "seed": 3,
    }
    values.update(changes)
    return RunOptions(**values)


def test_unsandboxed_run_scores_tasks_and_stores_everything(tmp_path: Path) -> None:
    runner = FakeRunner(FakeChatTool())
    notes: list[str] = []
    with Store(tmp_path / "store.sqlite") as store:
        result = run_session(
            options(), environment(tmp_path, chat_only_transport(), runner), store, notes.append
        )
        outcomes = {record.task_id: record for record in result.outcomes}
        assert outcomes["t01-edit-constant"].outcome == "pass"
        assert outcomes["t02-create-file"].category == "prose-no-edit"
        assert outcomes["t12-mcp-single-tool"].outcome == "pass"
        assert outcomes["t15-subagent-search"].outcome == "pass"
        assert result.exit_code is ExitCode.TASKS_FAILED
        assert result.run.status is RunStatus.COMPLETE
        assert result.run.agents == ("opencode",)
        assert not result.setup.complete
        assert store.findings(result.run.run_id)
        stored = store.outcomes(result.run.run_id)
        assert len(stored) == 4
        assert '"kind": "start"' in store.read_event_log(stored[0].event_log_ref)
    assert any("unsandboxed" in note for note in notes)
    assert not any((tmp_path / "work").iterdir())


def test_container_run_builds_container_commands(tmp_path: Path) -> None:
    runner = FakeRunner(FakeChatTool())
    env = environment(tmp_path, chat_only_transport(), runner, every_tool)
    with Store(tmp_path / "store.sqlite") as store:
        result = run_session(
            options(
                sandbox=SandboxMode.CONTAINER, tasks=("t01",), agents=("opencode",), image="img:1"
            ),
            env,
            store,
            lambda note: None,
        )
    assert [record.outcome for record in result.outcomes] == ["pass"]
    joined = [" ".join(call.argv) for call in runner.calls]
    assert any("network create --internal" in line for line in joined)
    assert any(
        line.startswith("/usr/bin/docker run --rm --network none img:1 opencode --version")
        for line in joined
    )
    assert joined[-1].startswith("/usr/bin/docker network rm")


@pytest.mark.parametrize(
    ("change", "transport", "code"),
    [
        ({"agents": ("nothing",)}, None, ExitCode.USAGE),
        ({"tasks": ("t99",)}, None, ExitCode.USAGE),
        ({"repeats": 0}, None, ExitCode.USAGE),
        ({"sampling": ("colour=1",)}, None, ExitCode.USAGE),
        ({"server": ServerOptions("not-a-url")}, None, ExitCode.USAGE),
        ({"agents": (RESPONSES_TOOL,)}, None, ExitCode.NO_AGENT),
        ({"sandbox": SandboxMode.CONTAINER}, None, ExitCode.SANDBOX),
        ({}, "unreachable", ExitCode.SERVER),
        ({}, "no-surface", ExitCode.SERVER),
    ],
)
def test_session_errors_map_to_exit_codes(
    tmp_path: Path, change: dict[str, Any], transport: str | None, code: ExitCode
) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    chosen: httpx.BaseTransport = chat_only_transport()
    if transport == "unreachable":
        chosen = httpx.MockTransport(refuse)
    elif transport == "no-surface":
        chosen = routed_transport({("GET", "/v1/models"): {"data": [{"id": "m"}]}})
    env = environment(tmp_path, chosen, FakeRunner(FakeChatTool()))
    with Store(tmp_path / "store.sqlite") as store, pytest.raises(SessionError) as raised:
        run_session(options(**change), env, store, lambda note: None)
    assert raised.value.exit_code is code


def test_probe_session_stores_a_probe_record(tmp_path: Path) -> None:
    env = environment(tmp_path, chat_only_transport(), FakeRunner())
    with Store(tmp_path / "store.sqlite") as store:
        result = probe_session(ServerOptions("http://127.0.0.1:8000"), env, store)
        assert result.info.kind == "vllm"
        assert result.model == "qwen3-coder"
        assert result.run.repeats == 0
        assert len(store.findings(result.run.run_id)) == len(result.report.findings)
    missing = {
        finding.surface for finding in result.report.problems if finding.probe == "api-surfaces"
    }
    assert missing == {"openai-responses", "anthropic-messages"}
    assert json_response(200, {}).status_code == 200
