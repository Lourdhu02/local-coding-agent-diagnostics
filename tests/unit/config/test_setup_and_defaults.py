import platform
from pathlib import Path

import pytest

from local_agent_doctor.config.defaults import default_store_path, user_data_dir
from local_agent_doctor.config.errors import ConfigError
from local_agent_doctor.config.sampling import parse_sampling
from local_agent_doctor.config.setup import (
    LAUNCH_FLAG_FIELDS,
    build_setup,
    read_setup_file,
    system_fields,
)

FULL_FLAGS = dict.fromkeys(LAUNCH_FLAG_FIELDS, "x")
FULL_FILE = {
    "model_name": "qwen3-coder",
    "model_repo": "Qwen/Qwen3-Coder-30B-A3B-Instruct",
    "model_revision": "abc123",
    "quant_format": "FP8",
    "quant_bits": 8,
    "quant_producer": "Qwen",
    "machine": "workstation",
    "accelerator": "gpu",
    "memory_gb": 128,
    "units": 1,
    "launch_flags": FULL_FLAGS,
}


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "setup.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_setup_file_is_read_and_checked(tmp_path: Path) -> None:
    data = read_setup_file(write(tmp_path, "model_name: m\nlaunch_flags:\n  slots: 4\n"))
    assert data == {"model_name": "m", "launch_flags": {"slots": 4}}
    assert read_setup_file(write(tmp_path, "")) == {}
    for bad in (
        "api_key: abc\n",
        "colour: red\n",
        "launch_flags: [1]\n",
        "- a\n",
        "launch_flags:\n  x: 1\n",
    ):
        with pytest.raises(ConfigError):
            read_setup_file(write(tmp_path, bad))
    with pytest.raises(ConfigError):
        read_setup_file(tmp_path / "missing.yaml")


def test_complete_setup_merges_detected_and_system_values() -> None:
    detected = {"server_kind": "vllm", "server_version": "0.14.1", "context_length": 65536}
    setup = build_setup(FULL_FILE, detected, {"os_name": "Linux", "os_version": "6.8"})
    assert setup.complete, setup.missing
    assert setup.data["server_kind"] == "vllm"
    assert setup.data["launch_flags"]["context_length"] == "x"
    assert len(setup.setup_id) == 16
    assert build_setup(FULL_FILE, detected, {"os_name": "Linux", "os_version": "6.8"}) == setup


def test_missing_fields_mark_the_setup_incomplete() -> None:
    setup = build_setup({"model_name": "m"}, {"slots": 2}, {"os_name": "Linux"})
    assert not setup.complete
    assert "quant_bits" in setup.missing
    assert "launch_flags.tool_call_parser" in setup.missing
    assert "launch_flags.slots" not in setup.missing


def test_sampling_options() -> None:
    values = parse_sampling(["temperature=0.2", "top_k=20"])
    assert values["temperature"] == 0.2 and values["top_k"] == 20 and values["seed"] is None
    for bad in ("temperature", "colour=1", "top_k=high"):
        with pytest.raises(ConfigError):
            parse_sampling([bad])


def test_user_data_folder_per_platform() -> None:
    assert user_data_dir({"LOCALAPPDATA": "C:/Data"}, "win32") == Path("C:/Data/local-agent-doctor")
    assert user_data_dir({"HOME": "/Users/u"}, "darwin") == Path(
        "/Users/u/Library/Application Support/local-agent-doctor"
    )
    assert user_data_dir({"HOME": "/home/u"}, "linux") == Path(
        "/home/u/.local/share/local-agent-doctor"
    )
    assert default_store_path({"XDG_DATA_HOME": "/data"}, "linux") == Path(
        "/data/local-agent-doctor/results.sqlite"
    )


def test_system_fields_never_hold_the_hostname() -> None:
    fields = system_fields()
    assert fields["os_name"] == platform.system()
    assert platform.node() not in fields.values() or platform.node() == ""
