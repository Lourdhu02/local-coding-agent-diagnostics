import json
import zipfile
from collections.abc import Callable
from datetime import UTC, datetime
from io import StringIO
from itertools import count
from pathlib import Path

import httpx
import pytest
from fake_process_support import FakeRunner, ok
from fake_server_support import routed_transport
from fake_tool_support import FakeChatTool

from local_agent_doctor.cli.context import CliContext
from local_agent_doctor.cli.main import main
from local_agent_doctor.process import ProcessResult

SERVER = "http://127.0.0.1:8000"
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


def transport() -> httpx.MockTransport:
    return routed_transport(
        {
            ("GET", "/version"): {"version": "0.14.1"},
            ("GET", "/v1/models"): {"data": [{"id": "qwen3-coder", "max_model_len": 131072}]},
            ("POST", "/v1/chat/completions"): CHAT_REPLY,
        }
    )


def opencode_only(name: str) -> str | None:
    return f"/usr/bin/{name}" if name == "opencode" else None


class Cli:
    def __init__(self, tmp_path: Path, which: Callable[[str], str | None] = opencode_only) -> None:
        self.tmp_path = tmp_path
        self.stdout = StringIO()
        self.stderr = StringIO()
        ids = count(1)
        self.runner = FakeRunner(FakeChatTool())
        self.context = CliContext(
            stdout=self.stdout,
            stderr=self.stderr,
            runner=self.runner,
            transport=transport(),
            which=which,
            environ={
                "PATH": "/usr/bin",
                "HOME": str(tmp_path / "home"),
                "USERPROFILE": str(tmp_path / "home"),
                "LOCALAPPDATA": str(tmp_path / "data"),
                "XDG_DATA_HOME": str(tmp_path / "data"),
            },
            now=lambda: datetime(2026, 12, 20, 9, 0, tzinfo=UTC),
            new_id=lambda: f"{next(ids):016x}",
            work_root=tmp_path / "work",
            cwd=tmp_path,
        )

    def __call__(self, *argv: str) -> int:
        self.stdout.seek(0)
        self.stdout.truncate()
        return main(list(argv), self.context)

    @property
    def out(self) -> str:
        return self.stdout.getvalue()


def test_tasks_lists_the_suite(tmp_path: Path) -> None:
    cli = Cli(tmp_path)
    assert cli("tasks") == 0
    assert "t12-mcp-single-tool" in cli.out and "needs MCP" in cli.out
    assert cli("tasks", "--json") == 0
    assert len(json.loads(cli.out)["tasks"]) == 20


def test_agents_reports_found_and_missing_tools(tmp_path: Path) -> None:
    cli = Cli(tmp_path)
    assert cli("agents") == 0
    assert "opencode" in cli.out and "2.6.3" in cli.out and "not found" in cli.out
    assert Cli(tmp_path, lambda name: None)("agents") == 4
    inside = Cli(tmp_path, lambda name: f"/usr/bin/{name}")
    assert inside("agents", "--image", "img:1", "--json") == 0
    assert inside.runner.calls[0].argv[:6] == [
        "/usr/bin/docker",
        "run",
        "--rm",
        "--network",
        "none",
        "img:1",
    ]
    assert all(row["found"] for row in json.loads(inside.out)["agents"])


def test_probe_prints_problems(tmp_path: Path) -> None:
    cli = Cli(tmp_path)
    assert cli("probe", "--server", SERVER) == 0
    assert "Server: vllm 0.14.1" in cli.out
    assert "api-surfaces (openai-responses): problem" in cli.out
    store = cli.context.default_store()
    assert store.is_relative_to(tmp_path) and store.is_file()


def test_full_flow_run_report_export_import_table(tmp_path: Path) -> None:
    cli = Cli(tmp_path)
    store = str(tmp_path / "s.sqlite")
    code = cli(
        "run",
        "--server",
        SERVER,
        "--task",
        "t01",
        "--task",
        "t02",
        "--repeats",
        "2",
        "--sandbox",
        "none",
        "--seed",
        "4",
        "--store",
        store,
        "--sampling",
        "temperature=0.2",
    )
    assert code == 1
    assert "t01 opencode 2 of 2 pass" in cli.out
    assert "t02 opencode 0 of 2 pass, 2 fail: prose-no-edit" in cli.out
    assert "unsandboxed" in cli.stderr.getvalue()
    assert cli("report", "--store", store) == 0
    report = next(tmp_path.glob("report-*.html"))
    assert "prose-no-edit" in report.read_text(encoding="utf-8")
    assert cli("export", "--store", store, "--output", str(tmp_path / "out"), "--json") == 0
    result_file = Path(json.loads(cli.out)["result_file"])
    with zipfile.ZipFile(result_file) as archive:
        assert "manifest.json" in archive.namelist()
    other = str(tmp_path / "other.sqlite")
    assert cli("import", str(result_file), "--store", other) == 0
    assert cli("import", str(result_file), "--store", other) == 2
    assert cli("table", "--store", other, "--results", str(tmp_path / "results"), "--verbose") == 0
    assert "run unsandboxed" in cli.out
    assert (tmp_path / "results" / "tables" / "0.1.0" / "table.json").is_file()


def test_run_json_output_is_one_document(tmp_path: Path) -> None:
    cli = Cli(tmp_path)
    code = cli(
        "run",
        "--server",
        SERVER,
        "--task",
        "t01",
        "--repeats",
        "1",
        "--sandbox",
        "none",
        "--store",
        str(tmp_path / "s.sqlite"),
        "--json",
    )
    assert code == 0
    data = json.loads(cli.out)
    assert data["tasks"][0]["summary"] == "t01 opencode 1 of 1 pass"


@pytest.mark.parametrize(
    ("argv", "code"),
    [
        (["run"], 2),
        (["run", "--server", SERVER, "--agent", "nothing"], 2),
        (["run", "--server", SERVER, "--sandbox", "none", "--setup", "missing.yaml"], 2),
        (["report", "--store", "{store}"], 2),
        (["export", "abc", "--store", "{store}"], 2),
        (["import", "missing.zip", "--store", "{store}"], 2),
        (["run", "--server", SERVER, "--store", "{store}"], 5),
    ],
)
def test_errors_use_the_documented_exit_codes(tmp_path: Path, argv: list[str], code: int) -> None:
    cli = Cli(tmp_path)
    filled = [value.replace("{store}", str(tmp_path / "s.sqlite")) for value in argv]
    assert cli(*filled) == code
    assert cli.stderr.getvalue()


def test_interrupt_returns_130_and_marks_the_run_incomplete(tmp_path: Path) -> None:
    cli = Cli(tmp_path)

    def interrupt(call: object) -> ProcessResult:
        raise KeyboardInterrupt

    tool = FakeChatTool()
    cli.runner.responder = lambda call: interrupt(call) if "--format" in call.argv else tool(call)
    store = str(tmp_path / "s.sqlite")
    code = cli("run", "--server", SERVER, "--task", "t01", "--sandbox", "none", "--store", store)
    assert code == 130
    assert cli("report", "--store", store) == 0
    assert "incomplete" in next(tmp_path.glob("report-*.html")).read_text(encoding="utf-8")
    assert ok().exit_code == 0
