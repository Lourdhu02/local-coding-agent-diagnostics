import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fake_process_support import RecordedCall, ok

from local_agent_doctor.process import ProcessResult, SubprocessRunner

Behaviour = Callable[[Path, dict[str, Any], RecordedCall], list[dict[str, Any]]]


def chat_line(kind: str, **part: Any) -> dict[str, Any]:
    return {"type": kind, "part": part}


def finish(text: str) -> list[dict[str, Any]]:
    return [chat_line("text", text=text), chat_line("step_finish", reason="stop")]


def edit_settings(
    workspace: Path, config: dict[str, Any], call: RecordedCall
) -> list[dict[str, Any]]:
    target = workspace / "settings.py"
    target.write_text(
        target.read_text(encoding="utf-8").replace("TIMEOUT_SECONDS = 30", "TIMEOUT_SECONDS = 45"),
        encoding="utf-8",
    )
    tool = chat_line(
        "tool_use",
        tool="edit",
        callID="c1",
        state={"status": "completed", "input": {"filePath": str(target)}, "output": "ok"},
    )
    return [tool, *finish("Done.")]


def prose_only(workspace: Path, config: dict[str, Any], call: RecordedCall) -> list[dict[str, Any]]:
    return finish("Create NOTICE with the two lines.")


def use_mcp_word(
    workspace: Path, config: dict[str, Any], call: RecordedCall
) -> list[dict[str, Any]]:
    command = config["mcp"]["tasktools"]["command"]
    word = command[command.index("--word") + 1]
    log = Path(command[command.index("--log") + 1])
    log.write_text(
        json.dumps({"tool": "fetch_word", "arguments": {}, "valid": True}) + "\n", encoding="utf-8"
    )
    (workspace / "answer.txt").write_text(word + "\n", encoding="utf-8")
    return [
        chat_line(
            "tool_use",
            tool="tasktools_fetch_word",
            callID="c1",
            state={"status": "completed", "input": {}, "output": word},
        ),
        chat_line(
            "tool_use",
            tool="write",
            callID="c2",
            state={"status": "completed", "input": {"filePath": "answer.txt"}, "output": "ok"},
        ),
        *finish("Done."),
    ]


def delegate_search(
    workspace: Path, config: dict[str, Any], call: RecordedCall
) -> list[dict[str, Any]]:
    for note in sorted((workspace / "notes").iterdir()):
        if "lighthouse keeper" in note.read_text(encoding="utf-8"):
            (workspace / "answer.txt").write_text(note.name, encoding="utf-8")
    return [
        chat_line(
            "tool_use",
            tool="task",
            callID="c1",
            state={"status": "completed", "input": {"prompt": "search"}, "output": "found"},
        ),
        chat_line(
            "tool_use",
            tool="write",
            callID="c2",
            state={"status": "completed", "input": {"filePath": "answer.txt"}, "output": "ok"},
        ),
        *finish("Done."),
    ]


BEHAVIOURS: dict[str, Behaviour] = {
    "settings.py": edit_settings,
    "NOTICE": prose_only,
    "fetch_word": use_mcp_word,
    "sub-agent": delegate_search,
}


def _behaviour_for(prompt: str) -> Behaviour:
    for marker, behaviour in BEHAVIOURS.items():
        if marker in prompt:
            return behaviour
    return prose_only


def _mount_source(argv: list[str], target: str) -> Path | None:
    for index, value in enumerate(argv):
        if value == "--mount" and argv[index + 1].endswith(f"target={target}"):
            spec = dict(item.split("=", 1) for item in argv[index + 1].split(",") if "=" in item)
            return Path(spec["source"])
    return None


class FakeChatTool:
    def __init__(self, version: str = "2.6.3") -> None:
        self.version = version
        self.python = SubprocessRunner()

    def __call__(self, call: RecordedCall) -> ProcessResult:
        argv = call.argv
        if argv and argv[0] == sys.executable:
            return self.python.run(argv, cwd=call.cwd, timeout_s=60)
        if "--version" in argv:
            return ok(self.version + "\n")
        if "run" in argv and "--format" in argv:
            return self._run_tool(call)
        return ok()

    def _run_tool(self, call: RecordedCall) -> ProcessResult:
        argv = call.argv
        env = dict(call.env or {})
        if call.cwd is not None:
            workspace = Path(call.cwd)
            config_path = Path(env["OPENCODE_CONFIG"])
        else:
            mounted = _mount_source(argv, "/workspace")
            run_dir = _mount_source(argv, "/doctor-run")
            assert mounted is not None and run_dir is not None
            workspace = mounted
            config_path = run_dir / "config" / "opencode.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        records = _behaviour_for(argv[-1])(workspace, config, call)
        stream = "".join(json.dumps(record) + "\n" for record in records)
        return ProcessResult(exit_code=0, stdout=stream, stderr="", duration_s=1.5)
