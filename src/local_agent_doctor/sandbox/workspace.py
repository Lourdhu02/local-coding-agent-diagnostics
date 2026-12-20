import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from local_agent_doctor.scoring.context import snapshot_files
from local_agent_doctor.tasks.definition import TaskDefinition
from local_agent_doctor.tasks.generators import generate

WORKSPACE_FOLDER = "workspace"
RUN_FOLDER = "run"
MCP_LOG_NAME = "mcp-calls.jsonl"


@dataclass(frozen=True)
class PreparedWorkspace:
    root: Path
    workspace: Path
    run_dir: Path
    facts: Mapping[str, str]
    original: Mapping[str, bytes]
    seed: int

    @property
    def mcp_log(self) -> Path:
        return self.run_dir / MCP_LOG_NAME


class WorkspaceError(RuntimeError):
    pass


def _safe_target(workspace: Path, relative: str) -> Path:
    target = (workspace / relative).resolve()
    if not target.is_relative_to(workspace.resolve()):
        raise WorkspaceError(f"generated path escapes the workspace: {relative}")
    return target


def create_workspace(task: TaskDefinition, root: Path, seed: int) -> PreparedWorkspace:
    if root.exists():
        raise WorkspaceError(f"{root} already exists")
    workspace = root / WORKSPACE_FOLDER
    run_dir = root / RUN_FOLDER
    shutil.copytree(task.fixture, workspace)
    run_dir.mkdir(parents=True)
    generated = generate(task.generator, seed)
    for relative, content in generated.files.items():
        target = _safe_target(workspace, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return PreparedWorkspace(
        root=root,
        workspace=workspace,
        run_dir=run_dir,
        facts=dict(generated.facts),
        original=snapshot_files(workspace),
        seed=seed,
    )


def remove_workspace(prepared: PreparedWorkspace) -> None:
    shutil.rmtree(prepared.root, ignore_errors=True)
