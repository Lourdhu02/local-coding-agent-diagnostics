import importlib.util
import io
import json
from pathlib import Path
from types import ModuleType
from typing import Any

from local_agent_doctor.tasks.locate import default_tasks_root, shared_assets_root


def load_server_module() -> ModuleType:
    path = shared_assets_root(default_tasks_root()) / "mcp_test_server.py"
    spec = importlib.util.spec_from_file_location("mcp_test_server_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SERVER = load_server_module()


def exchange(server: Any, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    source = io.StringIO("".join(json.dumps(message) + "\n" for message in messages))
    sink = io.StringIO()
    SERVER.serve(server, source, sink)
    return [json.loads(line) for line in sink.getvalue().splitlines()]


def call(name: str, arguments: Any, request_id: int = 3) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }


def read_log(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_single_tool_handshake_list_and_call(tmp_path: Path) -> None:
    log = tmp_path / "log.jsonl"
    server = SERVER.TaskToolServer("single-tool", log, word="ember-1234")
    replies = exchange(
        server,
        [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            call("fetch_word", {}),
        ],
    )
    assert [reply["id"] for reply in replies] == [1, 2, 3]
    assert replies[0]["result"]["serverInfo"]["name"] == "tasktools"
    assert [tool["name"] for tool in replies[1]["result"]["tools"]] == ["fetch_word"]
    assert replies[2]["result"]["content"][0]["text"] == "ember-1234"
    assert read_log(log) == [{"arguments": {}, "errors": [], "tool": "fetch_word", "valid": True}]


def test_many_tools_returns_value_only_from_the_right_tool(tmp_path: Path) -> None:
    log = tmp_path / "log.jsonl"
    server = SERVER.TaskToolServer(
        "many-tools", log, record_id="WH-1001", record_value="amber-1-cobalt"
    )
    assert len(server.tools) == 60
    replies = exchange(
        server,
        [
            call("lookup_warehouse_record", {"record_id": "WH-1001"}, 1),
            call("lookup_vessel_record", {"record_id": "WH-1001"}, 2),
            call("lookup_storage_record", {"record_id": "WH-1001"}, 3),
        ],
    )
    assert replies[0]["result"]["content"][0]["text"] == "amber-1-cobalt"
    assert "No record" in replies[1]["result"]["content"][0]["text"]
    assert replies[2]["result"]["isError"] is True
    assert [entry["valid"] for entry in read_log(log)] == [True, True, False]


def test_structured_arguments_are_validated(tmp_path: Path) -> None:
    log = tmp_path / "log.jsonl"
    server = SERVER.TaskToolServer("structured-arguments", log)
    good = {"ticket": {"title": "T", "priority": "high", "estimate_hours": 6, "labels": ["a"]}}
    bad = {"ticket": {"title": "T", "priority": "High", "estimate_hours": 50, "labels": "a"}}
    replies = exchange(server, [call("create_ticket", good, 1), call("create_ticket", bad, 2)])
    assert replies[0]["result"]["isError"] is False
    assert replies[1]["result"]["isError"] is True
    entries = read_log(log)
    assert entries[0]["valid"] is True
    assert len(entries[1]["errors"]) == 3


def test_unknown_method_and_broken_json_get_errors(tmp_path: Path) -> None:
    server = SERVER.TaskToolServer("single-tool", tmp_path / "log.jsonl", word="w")
    source = io.StringIO('{"jsonrpc": "2.0", "id": 9, "method": "resources/list"}\n{oops\n')
    sink = io.StringIO()
    SERVER.serve(server, source, sink)
    replies = [json.loads(line) for line in sink.getvalue().splitlines()]
    assert replies[0]["error"]["code"] == -32601
    assert replies[1]["error"]["code"] == -32700
