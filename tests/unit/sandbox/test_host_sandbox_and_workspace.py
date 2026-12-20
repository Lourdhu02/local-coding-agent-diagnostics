import sys
from pathlib import Path

import pytest
from fake_process_support import FakeRunner

from local_agent_doctor.agents.base import Launch
from local_agent_doctor.sandbox.host import HostSandbox
from local_agent_doctor.sandbox.workspace import (
    WorkspaceError,
    create_workspace,
    remove_workspace,
)
from local_agent_doctor.store.records import SandboxMode
from local_agent_doctor.tasks.loader import load_suite
from local_agent_doctor.tasks.locate import default_tasks_root

SUITE = load_suite(default_tasks_root())


def test_workspace_is_a_fresh_copy_with_generated_files(tmp_path: Path) -> None:
    task = SUITE.get("t09-run-and-capture")
    prepared = create_workspace(task, tmp_path / "w", 5)
    assert (prepared.workspace / "make_token.py").is_file()
    assert (prepared.workspace / "data.txt").is_file()
    assert set(prepared.original) == {"make_token.py", "data.txt"}
    assert prepared.facts["token"]
    assert prepared.run_dir.is_dir()
    with pytest.raises(WorkspaceError):
        create_workspace(task, tmp_path / "w", 5)
    remove_workspace(prepared)
    assert not prepared.root.exists()


def test_host_sandbox_runs_in_the_workspace_with_tool_environment(tmp_path: Path) -> None:
    runner = FakeRunner()
    box = HostSandbox("http://127.0.0.1:8000", tmp_path / "assets", runner, environ={"PATH": "p"})
    prepared = create_workspace(SUITE.get("t01-edit-constant"), tmp_path / "w", 1)
    box.open()
    assert box.mode is SandboxMode.NONE and box.image_ref == "" and box.version_prefix() == ()
    view = box.view(prepared)
    assert view.server_url == "http://127.0.0.1:8000"
    assert view.python == sys.executable
    box.run_agent(prepared, Launch(argv=("tool",), env={"A": "1"}, stdin_text="p"), 30)
    call = runner.calls[-1]
    assert call.cwd == str(prepared.workspace)
    assert call.env == {"PATH": "p", "A": "1"}
    box.run_python(prepared, ["check.py"])
    assert runner.calls[-1].argv == [sys.executable, "check.py"]
    box.close()
