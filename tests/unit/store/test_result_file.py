import json
import zipfile
from pathlib import Path

import pytest

from local_agent_doctor.privacy import Scrubber, remove_secrets
from local_agent_doctor.store.records import (
    ProbeFindingRecord,
    RunRecord,
    RunStatus,
    SandboxMode,
    SetupRecord,
    TaskOutcomeRecord,
)
from local_agent_doctor.store.result_file import ResultFileError, export_run, import_run
from local_agent_doctor.store.sqlite_store import Store

SETUP = SetupRecord(
    "setup-1",
    {
        "model_name": "Qwen3 Coder 30B",
        "quant_format": "GGUF Q4_K_M",
        "quant_bits": 4,
        "server_kind": "llama-cpp",
    },
    True,
)
RUN = RunRecord(
    run_id="9f8e7d6c",
    tool_version="0.1.0",
    suite_version="0.1.0",
    started_at="2026-12-20T10:00:00+00:00",
    finished_at="2026-12-20T10:30:00+00:00",
    status=RunStatus.COMPLETE,
    sandbox=SandboxMode.CONTAINER,
    repeats=1,
    time_limit_s=600,
    seed=1,
    setup_id="setup-1",
    agents=("opencode",),
)


def filled_store(path: Path) -> Store:
    store = Store(path)
    store.save_setup(SETUP)
    store.save_run(RUN)
    reference = store.write_event_log(
        RUN.run_id,
        "t01-edit-constant_opencode_1",
        '{"kind": "command", "command": "cat /home/alice/settings.py '
        'on gpu-box-7 key=abcd1234efgh"}\n',
    )
    store.save_outcome(
        TaskOutcomeRecord(
            run_id=RUN.run_id,
            task_id="t01-edit-constant",
            agent="opencode",
            agent_version="2.6.3",
            api_surface="openai-chat",
            repeat=1,
            outcome="pass",
            event_log_ref=reference,
        )
    )
    store.save_findings(
        RUN.run_id, [ProbeFindingRecord(RUN.run_id, "slots", "ok", "4 slots on gpu-box-7")]
    )
    return store


def test_export_scrubs_and_names_the_file(tmp_path: Path) -> None:
    store = filled_store(tmp_path / "store.sqlite")
    scrubber = Scrubber(hostnames=["gpu-box-7"], usernames=["alice"], paths=["/home/alice"])
    result = export_run(store, RUN.run_id, tmp_path / "out", scrubber)
    store.close()
    assert result.path.name == "2026-12-20_qwen3-coder-30b_gguf-q4-k-m-4_llama-cpp_9f8e7d6c.zip"
    with zipfile.ZipFile(result.path) as archive:
        everything = "".join(archive.read(name).decode() for name in archive.namelist())
        manifest = json.loads(archive.read("manifest.json"))
    for leaked in ("gpu-box-7", "alice", "abcd1234efgh"):
        assert leaked not in everything
    assert "<path>" in everything and "<host>" in everything and "<secret>" in everything
    assert manifest["replaced"] == {"hostname": 2, "path": 1, "secret": 1}
    assert "events/t01-edit-constant_opencode_1.jsonl" in manifest["files"]


def test_import_restores_the_run_in_another_store(tmp_path: Path) -> None:
    source = filled_store(tmp_path / "a.sqlite")
    exported = export_run(source, RUN.run_id, tmp_path / "out", Scrubber())
    source.close()
    with Store(tmp_path / "b.sqlite") as target:
        imported = import_run(target, exported.path)
        assert imported == RUN
        [outcome] = target.outcomes(RUN.run_id)
        assert '"command"' in target.read_event_log(outcome.event_log_ref)
        assert target.findings(RUN.run_id)[0].probe == "slots"
        with pytest.raises(ResultFileError):
            import_run(target, exported.path)
        assert import_run(target, exported.path, replace=True) == RUN


def test_import_rejects_other_files_and_schemas(tmp_path: Path) -> None:
    bogus = tmp_path / "bogus.zip"
    bogus.write_text("not a zip", encoding="utf-8")
    other = tmp_path / "other.zip"
    with zipfile.ZipFile(other, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"schema_version": "7.0"}))
    with Store(tmp_path / "s.sqlite") as store:
        for path in (bogus, other, tmp_path / "missing.zip"):
            with pytest.raises(ResultFileError):
                import_run(store, path)


def test_secret_patterns() -> None:
    assert remove_secrets("Authorization: Bearer abcdefgh12345") == "Authorization: Bearer <secret>"
    assert remove_secrets("key sk-abcdefghijkl") == "key <secret>"
    assert remove_secrets('{"api_key": "xyz98765"}') == '{"api_key": "<secret>"}'
    assert remove_secrets("plain text") == "plain text"
