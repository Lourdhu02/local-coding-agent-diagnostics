from pathlib import Path

import pytest

from local_agent_doctor.config.setup import build_setup, read_setup_file

EXAMPLES = sorted((Path(__file__).resolve().parents[3] / "examples").glob("setup-*.yaml"))


def test_examples_exist() -> None:
    assert len(EXAMPLES) == 3


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.name)
def test_example_setup_is_complete(path: Path) -> None:
    values = read_setup_file(path)
    setup = build_setup(
        values, {"server_version": "1.0"}, {"os_name": "Linux", "os_version": "6.8"}
    )
    assert setup.complete, setup.missing
