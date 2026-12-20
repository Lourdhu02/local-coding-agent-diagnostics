from collections.abc import Sequence

from local_agent_doctor.store.records import (
    RunRecord,
    RunStatus,
    SandboxMode,
    SetupRecord,
    TaskOutcomeRecord,
)

COMPLETE_SETUP = SetupRecord(
    "setup-a",
    {
        "model_name": "qwen3-coder",
        "model_repo": "Qwen/Qwen3-Coder-30B-A3B-Instruct",
        "model_revision": "abc123",
        "quant_format": "FP8",
        "quant_bits": 8,
        "server_kind": "vllm",
        "server_version": "0.14.1",
    },
    True,
)


def run_record(
    run_id: str,
    day: str = "2026-12-20",
    status: RunStatus = RunStatus.COMPLETE,
    sandbox: SandboxMode = SandboxMode.CONTAINER,
    suite_version: str = "0.1.0",
) -> RunRecord:
    return RunRecord(
        run_id=run_id,
        tool_version="0.1.0",
        suite_version=suite_version,
        started_at=f"{day}T09:00:00+00:00",
        finished_at=f"{day}T10:00:00+00:00",
        status=status,
        sandbox=sandbox,
        repeats=1,
        time_limit_s=600,
        seed=1,
        setup_id=COMPLETE_SETUP.setup_id,
        agents=("opencode",),
    )


def outcome(
    run_id: str,
    task_id: str,
    result: str,
    category: str | None = None,
    repeat: int = 1,
    fix: str = "",
    agent: str = "opencode",
    evidence: str = "",
) -> TaskOutcomeRecord:
    return TaskOutcomeRecord(
        run_id=run_id,
        task_id=task_id,
        agent=agent,
        agent_version="2.6.3",
        api_surface="openai-chat",
        repeat=repeat,
        outcome=result,
        category=category,
        category_evidence=evidence,
        likely_fix=fix,
    )


def standard_outcomes(run_id: str) -> Sequence[TaskOutcomeRecord]:
    return [
        outcome(run_id, "t01-edit-constant", "pass"),
        outcome(run_id, "t03-fix-bug", "fail", "bad-arguments", fix="Enable the parser."),
        outcome(run_id, "t12-mcp-single-tool", "not-supported", evidence="no MCP"),
    ]
