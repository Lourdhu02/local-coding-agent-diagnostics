from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from local_agent_doctor.agents.base import (
    AgentAdapter,
    LaunchRequest,
    McpServerLaunch,
    ParseContext,
    join_path,
)
from local_agent_doctor.agents.events import Event, EventKind, EventLog
from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.diagnosis.fixes import likely_fix
from local_agent_doctor.probes.finding import Finding
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.sandbox.base import (
    CONFIG_FOLDER,
    MCP_SERVER_SCRIPT,
    AgentView,
    Sandbox,
    SandboxError,
)
from local_agent_doctor.sandbox.workspace import (
    MCP_LOG_NAME,
    PreparedWorkspace,
    create_workspace,
    remove_workspace,
)
from local_agent_doctor.scoring.checker import run_checks
from local_agent_doctor.scoring.checks import CheckSpecError
from local_agent_doctor.scoring.context import CheckContext, read_mcp_log
from local_agent_doctor.scoring.verdict import Verdict, judge, not_supported, setup_error
from local_agent_doctor.store.records import TaskOutcomeRecord
from local_agent_doctor.store.sqlite_store import Store
from local_agent_doctor.tasks.definition import McpMode, TaskDefinition
from local_agent_doctor.tasks.generators import task_seed

MCP_SERVER_NAME = "tasktools"


@dataclass(frozen=True)
class SelectedAgent:
    adapter: AgentAdapter
    version: str


@dataclass(frozen=True)
class LoopSettings:
    run_id: str
    model: str
    repeats: int
    seed: int
    work_root: Path
    time_limit_s: int | None = None
    turn_limit: int | None = None
    context_length: int | None = None
    keep_workspaces: bool = False
    api_key: str | None = None


def unsupported_reason(adapter: AgentAdapter, task: TaskDefinition) -> str:
    if task.needs_mcp:
        reason = adapter.mcp_unsupported_reason()
        if reason:
            return reason
    if task.subagents:
        return adapter.subagent_unsupported_reason()
    return ""


def mcp_launch(task: TaskDefinition, facts: dict[str, str], view: AgentView) -> McpServerLaunch:
    args = [
        join_path(view.assets, MCP_SERVER_SCRIPT),
        "--mode",
        task.mcp.value,
        "--log",
        join_path(view.run_dir, MCP_LOG_NAME),
    ]
    if task.mcp is McpMode.SINGLE_TOOL:
        args += ["--word", facts["word"]]
    elif task.mcp is McpMode.MANY_TOOLS:
        args += ["--record-id", facts["record_id"], "--record-value", facts["record_value"]]
    return McpServerLaunch(MCP_SERVER_NAME, view.python, tuple(args))


class TaskLoop:
    def __init__(
        self,
        store: Store,
        sandbox: Sandbox,
        settings: LoopSettings,
        findings: Sequence[Finding],
        progress: Callable[[TaskOutcomeRecord], None] | None = None,
    ) -> None:
        self.store = store
        self.sandbox = sandbox
        self.settings = settings
        self.findings = list(findings)
        self.progress = progress or (lambda record: None)

    def run(
        self, agents: Sequence[SelectedAgent], tasks: Sequence[TaskDefinition]
    ) -> list[TaskOutcomeRecord]:
        records: list[TaskOutcomeRecord] = []
        for agent in agents:
            for task in tasks:
                for repeat in range(1, self.settings.repeats + 1):
                    record = self.run_one(agent, task, repeat)
                    self.store.save_outcome(record)
                    records.append(record)
                    self.progress(record)
        return records

    def _record(
        self,
        agent: SelectedAgent,
        task: TaskDefinition,
        repeat: int,
        verdict: Verdict,
    ) -> TaskOutcomeRecord:
        fix = ""
        if verdict.category is not None:
            fix = likely_fix(verdict.category, self.findings) or ""
        return TaskOutcomeRecord(
            run_id=self.settings.run_id,
            task_id=task.task_id,
            agent=agent.adapter.agent_id,
            agent_version=agent.version,
            api_surface=agent.adapter.capabilities.api_surface.value,
            repeat=repeat,
            outcome=verdict.outcome.value,
            category=verdict.category.value if verdict.category else None,
            category_evidence=verdict.evidence,
            likely_fix=fix,
        )

    def run_one(self, agent: SelectedAgent, task: TaskDefinition, repeat: int) -> TaskOutcomeRecord:
        reason = unsupported_reason(agent.adapter, task)
        if reason:
            return self._record(agent, task, repeat, not_supported(reason))
        seed = task_seed(self.settings.seed, task.task_id, repeat)
        folder = self.settings.work_root / f"{task.number}-{agent.adapter.agent_id}-{repeat}"
        prepared = create_workspace(task, folder, seed)
        try:
            return self._execute(agent, task, repeat, prepared)
        except SandboxError as error:
            return self._record(agent, task, repeat, setup_error(f"sandbox failure: {error}"))
        finally:
            if not self.settings.keep_workspaces:
                remove_workspace(prepared)

    def _execute(
        self,
        agent: SelectedAgent,
        task: TaskDefinition,
        repeat: int,
        prepared: PreparedWorkspace,
    ) -> TaskOutcomeRecord:
        adapter = agent.adapter
        view = self.sandbox.view(prepared)
        turn_limit = self.settings.turn_limit or task.turn_limit
        request = LaunchRequest(
            workspace=view.workspace,
            config_dir=view.config_dir,
            server_url=view.server_url,
            model=self.settings.model,
            prompt=task.render_prompt(prepared.facts),
            turn_limit=turn_limit if adapter.capabilities.turn_limit else None,
            mcp=mcp_launch(task, dict(prepared.facts), view) if task.needs_mcp else None,
            context_length=self.settings.context_length,
            api_key=self.settings.api_key,
        )
        launch = adapter.build_launch(request)
        config_dir = prepared.run_dir / CONFIG_FOLDER
        config_dir.mkdir(parents=True, exist_ok=True)
        for name, content in launch.files.items():
            (config_dir / name).write_text(content, encoding="utf-8", newline="\n")
        time_limit = self.settings.time_limit_s or task.time_limit_s
        process = self.sandbox.run_agent(prepared, launch, float(time_limit))
        start = Event(
            EventKind.START,
            agent=adapter.agent_id,
            version=agent.version,
            model=self.settings.model,
            api_surface=adapter.capabilities.api_surface.value,
        )
        parsed = adapter.parse_events(process.stdout, ParseContext(workspace=view.workspace))
        events = EventLog([start, *parsed.events])
        verdict = self._judge(task, prepared, process, events)
        reference = self.store.write_event_log(
            self.settings.run_id, f"{task.task_id}_{adapter.agent_id}_{repeat}", events.to_jsonl()
        )
        return replace(
            self._record(agent, task, repeat, verdict),
            duration_s=round(process.duration_s, 3),
            tool_calls=len(events.tool_calls),
            exit_code=process.exit_code,
            event_log_ref=reference,
            agent_settings=dict(launch.settings),
        )

    def _judge(
        self,
        task: TaskDefinition,
        prepared: PreparedWorkspace,
        process: ProcessResult,
        events: EventLog,
    ) -> Verdict:
        context = CheckContext(
            workspace=prepared.workspace,
            original=prepared.original,
            facts=prepared.facts,
            events=events,
            mcp_calls=read_mcp_log(prepared.mcp_log),
            run_python=lambda args: self.sandbox.run_python(prepared, args),
        )
        try:
            report = run_checks(task, context)
        except CheckSpecError as error:
            return setup_error(f"the checker could not run: {error}")
        verdict = judge(process, events, report)
        if verdict.category is Category.AGENT_CRASH and process.stderr.strip():
            detail = process.stderr.strip().splitlines()[-1][:200]
            return Verdict(verdict.outcome, verdict.category, f"{verdict.evidence}: {detail}")
        return verdict
