from importlib import resources
from pathlib import Path

from local_agent_doctor.tasks.loader import SUITE_FILE


def default_tasks_root() -> Path:
    packaged = Path(str(resources.files("local_agent_doctor"))) / "suite"
    if (packaged / SUITE_FILE).is_file():
        return packaged
    return Path(__file__).resolve().parents[3] / "tasks"


def shared_assets_root(tasks_root: Path) -> Path:
    return tasks_root / "_shared"
