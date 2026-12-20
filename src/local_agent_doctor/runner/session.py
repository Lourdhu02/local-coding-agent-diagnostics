import shutil
import tempfile
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from local_agent_doctor import __version__
from local_agent_doctor.agents.base import AgentAdapter
from local_agent_doctor.agents.detect import AgentPresence, detect_agent
from local_agent_doctor.agents.registry import (
    UnknownAgentError,
    all_adapters,
    forbidden_config_names,
    get_adapter,
)
from local_agent_doctor.config.defaults import (
    API_KEY_ENV,
    DEFAULT_RELAY_IMAGE,
)
from local_agent_doctor.config.errors import ConfigError
from local_agent_doctor.config.sampling import parse_sampling
from local_agent_doctor.config.setup import build_setup, read_setup_file, system_fields
from local_agent_doctor.exit_codes import ExitCode, exit_code_for_outcomes
from local_agent_doctor.probes.finding import Finding
from local_agent_doctor.probes.limits import required_context
from local_agent_doctor.probes.suite import ProbePlan, ProbeReport, run_probes
from local_agent_doctor.process import CommandRunner
from local_agent_doctor.runner.loop import LoopSettings, SelectedAgent, TaskLoop
from local_agent_doctor.sandbox.base import Sandbox, SandboxError
from local_agent_doctor.sandbox.container import ContainerSandbox, find_runtime
from local_agent_doctor.sandbox.host import UNSANDBOXED_WARNING, HostSandbox
from local_agent_doctor.servers.base import ServerInfo
from local_agent_doctor.servers.client import (
    InvalidServerAddressError,
    ServerClient,
    ServerUnreachableError,
)
from local_agent_doctor.servers.identify import ModelChoiceError, choose_model, identify
from local_agent_doctor.servers.surfaces import SURFACE_TITLES, ApiSurface
from local_agent_doctor.store.records import (
    ProbeFindingRecord,
    RunRecord,
    RunStatus,
    SandboxMode,
    SetupRecord,
    TaskOutcomeRecord,
)
from local_agent_doctor.store.sqlite_store import Store
from local_agent_doctor.tasks.definition import Suite, TaskDefinition, UnknownTaskError
from local_agent_doctor.tasks.loader import TaskDefinitionError, load_suite
from local_agent_doctor.tasks.locate import shared_assets_root

PROBE_PARALLEL_REQUESTS = 2


class SessionError(Exception):
    def __init__(self, exit_code: ExitCode, message: str) -> None:
        super().__init__(message)
        self.exit_code = exit_code
        self.message = message


def utc_now() -> datetime:
    return datetime.now(UTC)


def random_id() -> str:
    return uuid.uuid4().hex[:16]


@dataclass
class Environment:
    runner: CommandRunner
    tasks_root: Path
    transport: httpx.BaseTransport | None = None
    which: Callable[[str], str | None] = shutil.which
    environ: Mapping[str, str] = field(default_factory=dict)
    now: Callable[[], datetime] = utc_now
    new_id: Callable[[], str] = random_id
    work_root: Path | None = None


@dataclass(frozen=True)
class ServerOptions:
    server: str
    server_kind: str | None = None
    model: str | None = None
    setup_file: Path | None = None


@dataclass(frozen=True)
class RunOptions:
    server: ServerOptions
    agents: tuple[str, ...] = ()
    tasks: tuple[str, ...] = ()
    repeats: int = 3
    time_limit_s: int | None = None
    sandbox: SandboxMode = SandboxMode.CONTAINER
    image: str = ""
    keep_workspaces: bool = False
    seed: int | None = None
    sampling: tuple[str, ...] = ()
    disable_betas: bool = False
    submitter: str = ""


@dataclass(frozen=True)
class ProbeResult:
    run: RunRecord
    info: ServerInfo
    model: str
    setup: SetupRecord
    report: ProbeReport


@dataclass(frozen=True)
class RunResult:
    run: RunRecord
    setup: SetupRecord
    findings: tuple[Finding, ...]
    outcomes: tuple[TaskOutcomeRecord, ...]
    exit_code: ExitCode
    work_root: Path | None = None


def load_task_suite(tasks_root: Path) -> Suite:
    try:
        return load_suite(tasks_root, forbidden_config_names())
    except (TaskDefinitionError, FileNotFoundError) as error:
        raise SessionError(ExitCode.USAGE, f"task suite cannot be loaded: {error}") from error


def resolve_adapters(names: Sequence[str], disable_betas: bool = False) -> list[AgentAdapter]:
    try:
        if names:
            return [get_adapter(name, disable_betas) for name in dict.fromkeys(names)]
    except UnknownAgentError as error:
        raise SessionError(ExitCode.USAGE, f"unknown tool {error}") from error
    return all_adapters(disable_betas)


def select_tasks(suite: Suite, selectors: Sequence[str]) -> list[TaskDefinition]:
    try:
        return suite.select(selectors)
    except UnknownTaskError as error:
        raise SessionError(ExitCode.USAGE, f"unknown task or group {error}") from error


def open_client(options: ServerOptions, env: Environment) -> ServerClient:
    try:
        return ServerClient(options.server, transport=env.transport)
    except InvalidServerAddressError as error:
        raise SessionError(ExitCode.USAGE, str(error)) from error


def _setup_values(options: ServerOptions) -> dict[str, Any]:
    if options.setup_file is None:
        return {}
    try:
        return read_setup_file(options.setup_file)
    except ConfigError as error:
        raise SessionError(ExitCode.USAGE, str(error)) from error


def _identify(client: ServerClient, options: ServerOptions) -> tuple[ServerInfo, str]:
    try:
        info = identify(client, options.server_kind, options.model)
    except ServerUnreachableError as error:
        raise SessionError(ExitCode.SERVER, f"server unreachable: {error}") from error
    except ValueError as error:
        raise SessionError(ExitCode.USAGE, str(error)) from error
    try:
        return info, choose_model(info, options.model)
    except ModelChoiceError as error:
        raise SessionError(ExitCode.USAGE, str(error)) from error


def _setup_record(info: ServerInfo, model: str, file_values: Mapping[str, Any]) -> SetupRecord:
    detected = {
        "model_name": model,
        "server_kind": info.kind,
        "server_version": info.version,
        "context_length": info.context_length,
        "slots": info.slots,
    }
    return build_setup(file_values, detected, system_fields())


def needed_surfaces(adapters: Sequence[AgentAdapter]) -> dict[ApiSurface, list[str]]:
    needed: dict[ApiSurface, list[str]] = {}
    for adapter in adapters:
        needed.setdefault(adapter.capabilities.api_surface, []).append(adapter.display_name)
    return needed


def finding_records(run_id: str, findings: Sequence[Finding]) -> list[ProbeFindingRecord]:
    return [
        ProbeFindingRecord(
            run_id=run_id,
            probe=finding.probe,
            status=finding.status.value,
            evidence=finding.evidence,
            likely_fix=finding.likely_fix,
            surface=finding.surface,
            details=dict(finding.details),
        )
        for finding in findings
    ]


def _probe(
    client: ServerClient,
    info: ServerInfo,
    model: str,
    plan_needed: Mapping[ApiSurface, list[str]],
    suite: Suite,
    parallel: int,
) -> ProbeReport:
    plan = ProbePlan(
        model=model,
        needed_by=plan_needed,
        required_context=required_context(suite.largest_prompt_chars),
        parallel_requests=parallel,
    )
    try:
        return run_probes(client, info, plan)
    except ServerUnreachableError as error:
        raise SessionError(ExitCode.SERVER, f"server unreachable: {error}") from error


def probe_session(options: ServerOptions, env: Environment, store: Store) -> ProbeResult:
    suite = load_task_suite(env.tasks_root)
    file_values = _setup_values(options)
    with open_client(options, env) as client:
        info, model = _identify(client, options)
        report = _probe(
            client, info, model, needed_surfaces(all_adapters()), suite, PROBE_PARALLEL_REQUESTS
        )
    setup = _setup_record(info, model, file_values)
    stamp = env.now().isoformat()
    run = RunRecord(
        run_id=env.new_id(),
        tool_version=__version__,
        suite_version=suite.version,
        started_at=stamp,
        finished_at=stamp,
        status=RunStatus.COMPLETE,
        sandbox=SandboxMode.NONE,
        repeats=0,
        time_limit_s=0,
        seed=0,
        setup_id=setup.setup_id,
        submitter=str(file_values.get("submitter", "")),
    )
    store.save_setup(setup)
    store.save_run(run)
    store.save_findings(run.run_id, finding_records(run.run_id, report.findings))
    return ProbeResult(run=run, info=info, model=model, setup=setup, report=report)


def build_sandbox(
    options: RunOptions, env: Environment, run_id: str, assets: Path, notify: Callable[[str], None]
) -> Sandbox:
    if options.sandbox is SandboxMode.NONE:
        notify(UNSANDBOXED_WARNING)
        return HostSandbox(options.server.server, assets, env.runner, env.environ)
    runtime = find_runtime(env.which)
    if runtime is None:
        raise SessionError(
            ExitCode.SANDBOX,
            "no container runtime found; install Docker or Podman, or use --sandbox none",
        )
    return ContainerSandbox(
        runtime,
        options.image,
        options.server.server,
        run_id,
        assets,
        env.runner,
        DEFAULT_RELAY_IMAGE,
        env.environ,
    )


def detect_selected(
    adapters: Sequence[AgentAdapter], sandbox: Sandbox, env: Environment, explicit: bool
) -> list[SelectedAgent]:
    presences: list[tuple[AgentAdapter, AgentPresence]] = [
        (adapter, detect_agent(adapter, env.runner, sandbox.version_prefix(), env.which))
        for adapter in adapters
    ]
    found = [
        SelectedAgent(adapter, presence.version)
        for adapter, presence in presences
        if presence.found
    ]
    missing = [
        f"{adapter.agent_id} ({presence.detail})"
        for adapter, presence in presences
        if not presence.found
    ]
    if not found or (explicit and missing):
        raise SessionError(ExitCode.NO_AGENT, "cannot start: " + ", ".join(missing))
    return found


def run_session(
    options: RunOptions,
    env: Environment,
    store: Store,
    notify: Callable[[str], None],
    progress: Callable[[TaskOutcomeRecord], None] | None = None,
) -> RunResult:
    if options.repeats < 1 or (options.time_limit_s is not None and options.time_limit_s < 1):
        raise SessionError(ExitCode.USAGE, "--repeats and --time-limit must be positive")
    try:
        sampling = parse_sampling(options.sampling)
    except ConfigError as error:
        raise SessionError(ExitCode.USAGE, str(error)) from error
    suite = load_task_suite(env.tasks_root)
    tasks = select_tasks(suite, options.tasks)
    adapters = resolve_adapters(options.agents, options.disable_betas)
    file_values = _setup_values(options.server)
    run_id = env.new_id()
    seed = options.seed if options.seed is not None else int(env.new_id()[:8], 16)
    with open_client(options.server, env) as client:
        info, model = _identify(client, options.server)
        sandbox = build_sandbox(options, env, run_id, shared_assets_root(suite.root), notify)
        agents = detect_selected(adapters, sandbox, env, explicit=bool(options.agents))
        selected_adapters = [agent.adapter for agent in agents]
        parallel = 2 if any(task.subagents for task in tasks) else 1
        report = _probe(client, info, model, needed_surfaces(selected_adapters), suite, parallel)
    setup = _setup_record(info, model, file_values)
    started = env.now().isoformat()
    run = RunRecord(
        run_id=run_id,
        tool_version=__version__,
        suite_version=suite.version,
        started_at=started,
        finished_at="",
        status=RunStatus.INCOMPLETE,
        sandbox=options.sandbox,
        repeats=options.repeats,
        time_limit_s=options.time_limit_s or max(task.time_limit_s for task in tasks),
        seed=seed,
        setup_id=setup.setup_id,
        agents=tuple(adapter.agent_id for adapter in selected_adapters),
        agent_image=options.image if options.sandbox is SandboxMode.CONTAINER else "",
        turn_limit=max(task.turn_limit for task in tasks),
        sampling=sampling,
        submitter=options.submitter or str(file_values.get("submitter", "")),
    )
    store.save_setup(setup)
    store.save_run(run)
    store.save_findings(run_id, finding_records(run_id, report.findings))
    runnable = [agent for agent in agents if report.served(agent.adapter.capabilities.api_surface)]
    if not runnable:
        store.mark_run(run_id, RunStatus.INCOMPLETE, env.now().isoformat())
        surfaces = ", ".join(
            SURFACE_TITLES[surface] for surface in needed_surfaces(selected_adapters)
        )
        raise SessionError(
            ExitCode.SERVER, f"the server answers none of the needed surfaces: {surfaces}"
        )
    for agent in agents:
        if agent not in runnable:
            name = agent.adapter.agent_id
            notify(f"{name}: the server does not answer its API surface; its tasks will fail")
    work_parent = env.work_root or Path(tempfile.gettempdir())
    work_parent.mkdir(parents=True, exist_ok=True)
    work_root = Path(tempfile.mkdtemp(prefix=f"lad-{run_id[:8]}-", dir=work_parent))
    settings = LoopSettings(
        run_id=run_id,
        model=model,
        repeats=options.repeats,
        seed=seed,
        work_root=work_root,
        time_limit_s=options.time_limit_s,
        context_length=info.context_length,
        keep_workspaces=options.keep_workspaces,
        api_key=env.environ.get(API_KEY_ENV) or None,
    )
    try:
        sandbox.open()
    except SandboxError as error:
        store.mark_run(run_id, RunStatus.INCOMPLETE, env.now().isoformat())
        raise SessionError(ExitCode.SANDBOX, str(error)) from error
    try:
        outcomes = TaskLoop(store, sandbox, settings, report.findings, progress).run(agents, tasks)
    except KeyboardInterrupt as interrupted:
        store.mark_run(run_id, RunStatus.INCOMPLETE, env.now().isoformat())
        raise SessionError(
            ExitCode.INTERRUPTED, "interrupted; partial results are stored"
        ) from interrupted
    finally:
        sandbox.close()
        if not options.keep_workspaces:
            shutil.rmtree(work_root, ignore_errors=True)
    finished = store.mark_run(run_id, RunStatus.COMPLETE, env.now().isoformat())
    return RunResult(
        run=finished,
        setup=setup,
        findings=report.findings,
        outcomes=tuple(outcomes),
        exit_code=exit_code_for_outcomes(outcome.outcome for outcome in outcomes),
        work_root=work_root if options.keep_workspaces else None,
    )
