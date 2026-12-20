from pathlib import Path
from typing import Any

import pytest
import yaml

from local_agent_doctor.agents.base import ParseContext
from local_agent_doctor.agents.events import EventKind
from local_agent_doctor.agents.registry import adapter_for_surface
from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.diagnosis.fixes import likely_fix
from local_agent_doctor.probes.finding import Finding, FindingStatus
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.scoring.checker import CheckReport
from local_agent_doctor.scoring.checks import CheckFailure
from local_agent_doctor.scoring.verdict import judge
from local_agent_doctor.servers.surfaces import ApiSurface

GOLDEN_ROOT = Path(__file__).parent
CASES = sorted(GOLDEN_ROOT.glob("*/*/*/expected.yaml"))
WORKSPACE = "/workspace"


def load(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def recorded_check(data: dict[str, Any]) -> CheckReport:
    check = data["check"]
    if check["passed"]:
        return CheckReport()
    hint = check.get("hint")
    return CheckReport(
        (CheckFailure("recorded", check["detail"], Category(hint) if hint else None),)
    )


def recorded_findings(data: dict[str, Any]) -> list[Finding]:
    return [
        Finding(
            probe=item["probe"],
            status=FindingStatus(item["status"]),
            evidence=item["evidence"],
            likely_fix=item.get("likely_fix", ""),
        )
        for item in data.get("findings", [])
    ]


@pytest.mark.parametrize(
    "path", CASES, ids=[path.parent.relative_to(GOLDEN_ROOT).as_posix() for path in CASES]
)
def test_recorded_stream_gives_expected_verdict(path: Path) -> None:
    data = load(path)
    surface = ApiSurface(path.parents[2].name)
    adapter = adapter_for_surface(surface)
    stream = (path.parent / "stream.jsonl").read_text(encoding="utf-8")
    events = adapter.parse_events(stream, ParseContext(workspace=WORKSPACE))
    process_data = data.get("process", {})
    process = ProcessResult(
        exit_code=process_data.get("exit_code", 0),
        stdout=stream,
        stderr="",
        timed_out=process_data.get("timed_out", False),
    )
    verdict = judge(process, events, recorded_check(data))
    expected = data["expected"]
    assert verdict.outcome.value == expected["outcome"], verdict.evidence
    category = verdict.category.value if verdict.category else None
    assert category == expected.get("category"), verdict.evidence
    if "likely_fix_contains" in expected:
        assert verdict.category is not None
        fix = likely_fix(verdict.category, recorded_findings(data))
        assert fix is not None and expected["likely_fix_contains"] in fix
    if "tool_calls" in expected:
        assert len(events.tool_calls) == expected["tool_calls"]
    if "file_changes" in expected:
        assert [event.path for event in events.file_changes] == expected["file_changes"]
    if "commands" in expected:
        assert len(events.commands) == expected["commands"]
    if "subagents" in expected:
        assert len(events.of_kind(EventKind.SUBAGENT_START)) == expected["subagents"]


def test_every_failure_category_has_a_golden_recording() -> None:
    recorded = {path.parents[1].name for path in CASES}
    assert {category.value for category in Category} <= recorded


def test_recordings_hold_no_keys_hosts_or_home_paths() -> None:
    for path in GOLDEN_ROOT.rglob("*.jsonl"):
        text = path.read_text(encoding="utf-8")
        for marker in ("sk-", "Bearer ", "/home/", "C:\\\\Users", "/Users/"):
            assert marker not in text, f"{path}: {marker}"
