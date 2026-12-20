import argparse
import getpass
import socket
from collections.abc import Callable, Mapping
from dataclasses import asdict
from pathlib import Path
from urllib.parse import urlsplit

from local_agent_doctor.agents.detect import detect_agent
from local_agent_doctor.agents.registry import all_adapters
from local_agent_doctor.cli.context import CliContext, Output
from local_agent_doctor.exit_codes import ExitCode
from local_agent_doctor.privacy import Scrubber
from local_agent_doctor.report.html_report import RunReportData, render_report
from local_agent_doctor.report.summary import finding_lines, summary_data, summary_text
from local_agent_doctor.report.table import RunBundle, build_table, write_table
from local_agent_doctor.runner.session import (
    RunOptions,
    ServerOptions,
    SessionError,
    finding_records,
    load_task_suite,
    probe_session,
    run_session,
)
from local_agent_doctor.sandbox.container import find_runtime
from local_agent_doctor.store.records import RunRecord, SandboxMode, TaskOutcomeRecord
from local_agent_doctor.store.result_file import ResultFileError, export_run, import_run
from local_agent_doctor.store.schema import SchemaError
from local_agent_doctor.store.sqlite_store import Store, StoreError
from local_agent_doctor.tasks.definition import GROUP_TITLES

Command = Callable[[argparse.Namespace, CliContext, Output], int]


def open_store(args: argparse.Namespace, ctx: CliContext) -> Store:
    path: Path = args.store or ctx.default_store()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        return Store(path)
    except (OSError, SchemaError, StoreError) as error:
        raise SessionError(ExitCode.USAGE, f"cannot open store {path}: {error}") from error


def server_options(args: argparse.Namespace) -> ServerOptions:
    return ServerOptions(
        server=args.server, server_kind=args.server_kind, model=args.model, setup_file=args.setup
    )


def pick_run(store: Store, run_id: str | None) -> RunRecord:
    try:
        if run_id:
            return store.find_run(run_id)
    except StoreError as error:
        raise SessionError(ExitCode.USAGE, str(error)) from error
    latest = store.latest_run()
    if latest is None:
        raise SessionError(ExitCode.USAGE, "the store holds no runs")
    return latest


def probe_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    with open_store(args, ctx) as store:
        result = probe_session(server_options(args), ctx.environment(), store)
    records = finding_records(result.run.run_id, result.report.findings)
    out.line(f"Server: {result.info.kind} {result.info.version}".rstrip())
    out.line(f"Model: {result.model}")
    if result.setup.missing:
        out.detail(f"Setup fields not known: {', '.join(result.setup.missing)}")
    shown = [record for record in records if out.verbose or record.status != "ok"]
    for line in finding_lines(shown):
        out.line(line)
    if not shown:
        out.line("No problems found.")
    out.data(
        {
            "run_id": result.run.run_id,
            "server": asdict(result.info),
            "model": result.model,
            "setup_missing": list(result.setup.missing),
            "probe_findings": [record.to_dict() for record in records],
        }
    )
    return ExitCode.OK


def agents_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    prefix: tuple[str, ...] = ()
    if args.image:
        runtime = find_runtime(ctx.which)
        if runtime is None:
            raise SessionError(
                ExitCode.SANDBOX, "no container runtime found; install Docker or Podman"
            )
        prefix = (runtime.executable, "run", "--rm", "--network", "none", args.image)
    rows = []
    for adapter in all_adapters():
        presence = detect_agent(adapter, ctx.runner, prefix, ctx.which)
        rows.append(
            {
                "agent": adapter.agent_id,
                "name": adapter.display_name,
                "api_surface": adapter.capabilities.api_surface.value,
                "found": presence.found,
                "version": presence.version,
                "detail": presence.detail,
            }
        )
        state = presence.version if presence.found else f"not found ({presence.detail})"
        out.line(f"{adapter.agent_id:<12} {adapter.capabilities.api_surface.value:<20} {state}")
    out.data({"agents": rows})
    return ExitCode.OK if any(row["found"] for row in rows) else ExitCode.NO_AGENT


def tasks_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    suite = load_task_suite(ctx.tasks_root)
    out.line(f"Task suite {suite.version}, {len(suite.tasks)} tasks")
    rows = []
    for task in suite.tasks:
        needs = [
            name for name, used in (("MCP", task.needs_mcp), ("sub-agents", task.subagents)) if used
        ]
        rows.append(
            {
                "task_id": task.task_id,
                "group": task.group.value,
                "title": task.title,
                "time_limit_s": task.time_limit_s,
                "turn_limit": task.turn_limit,
                "needs": needs,
            }
        )
        extra = f" (needs {', '.join(needs)})" if needs else ""
        out.line(
            f"{task.task_id:<28} {GROUP_TITLES[task.group]:<22} "
            f"{task.time_limit_s}s, {task.turn_limit} turns{extra}"
        )
    out.data({"suite_version": suite.version, "tasks": rows})
    return ExitCode.OK


def run_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    options = RunOptions(
        server=server_options(args),
        agents=tuple(args.agent),
        tasks=tuple(args.task),
        repeats=args.repeats,
        time_limit_s=args.time_limit,
        sandbox=SandboxMode(args.sandbox),
        image=args.image,
        keep_workspaces=args.keep_workspaces,
        seed=args.seed,
        sampling=tuple(args.sampling),
        disable_betas=args.disable_betas,
        submitter=args.submitter,
    )

    def progress(record: TaskOutcomeRecord) -> None:
        cause = f" {record.category}" if record.category else ""
        out.detail(
            f"{record.task_id} {record.agent} repeat {record.repeat}: {record.outcome}{cause}"
        )

    with open_store(args, ctx) as store:
        result = run_session(options, ctx.environment(), store, out.note, progress)
        findings = store.findings(result.run.run_id)
    outcomes = list(result.outcomes)
    out.line(summary_text(result.run, result.setup, findings, outcomes, verbose=out.verbose))
    if result.work_root is not None:
        out.line(f"Workspaces kept in {result.work_root}")
    out.data(summary_data(result.run, result.setup, findings, outcomes))
    return result.exit_code


def report_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    with open_store(args, ctx) as store:
        runs = [pick_run(store, run_id) for run_id in args.run_ids] or [pick_run(store, None)]
        data = []
        for run in runs:
            outcomes = store.outcomes(run.run_id)
            logs = {
                o.event_log_ref: store.read_event_log(o.event_log_ref)
                for o in outcomes
                if o.event_log_ref
            }
            data.append(
                RunReportData(
                    run, store.get_setup(run.setup_id), store.findings(run.run_id), outcomes, logs
                )
            )
    target: Path = args.output or ctx.cwd / f"report-{runs[0].run_id}.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_report(data), encoding="utf-8", newline="\n")
    out.line(f"Report written to {target}")
    out.data({"report": str(target), "run_ids": [run.run_id for run in runs]})
    return ExitCode.OK


def personal_scrubber(environ: Mapping[str, str], server_url: str = "") -> Scrubber:
    hosts = [socket.gethostname()]
    server_host = urlsplit(server_url).hostname if server_url else None
    if server_host and server_host not in ("127.0.0.1", "localhost", "::1"):
        hosts.append(server_host)
    paths = [str(Path.home())]
    paths += [environ[name] for name in ("TMP", "TEMP", "TMPDIR") if environ.get(name)]
    return Scrubber(
        hostnames=[host for host in hosts if host],
        usernames=[name for name in (getpass.getuser(),) if len(name) > 2],
        paths=paths,
    )


def export_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    with open_store(args, ctx) as store:
        run = pick_run(store, args.run_id)
        destination: Path = args.output or ctx.cwd
        result = export_run(store, run.run_id, destination, personal_scrubber(ctx.environ))
    out.line(f"Result file written to {result.path}")
    if result.replaced:
        replaced = ", ".join(f"{count} {kind}" for kind, count in sorted(result.replaced.items()))
        out.line(f"Replaced: {replaced}")
    out.line("Check the file before you share it. Nothing has been sent anywhere.")
    out.data({"result_file": str(result.path), "replaced": dict(result.replaced)})
    return ExitCode.OK


def import_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    with open_store(args, ctx) as store:
        try:
            run = import_run(store, args.file, replace=args.replace)
        except ResultFileError as error:
            raise SessionError(ExitCode.USAGE, str(error)) from error
    out.line(f"Imported run {run.run_id}")
    out.data({"run_id": run.run_id})
    return ExitCode.OK


def table_command(args: argparse.Namespace, ctx: CliContext, out: Output) -> int:
    suite = load_task_suite(ctx.tasks_root)
    with open_store(args, ctx) as store:
        bundles = [
            RunBundle(run, store.get_setup(run.setup_id), store.outcomes(run.run_id))
            for run in store.list_runs()
            if run.repeats > 0
        ]
    table = build_table(suite, bundles)
    folder = write_table(table, args.results or ctx.cwd / "results")
    out.line(f"Table written to {folder}")
    out.line(f"{len(table['rows'])} accepted rows, {len(table['not_reproduced'])} not reproduced")
    for rejected in table["rejected_runs"]:
        out.detail(f"Run {rejected['run_id']} not accepted: {', '.join(rejected['reasons'])}")
    out.data({"folder": str(folder), "table": table})
    return ExitCode.OK


COMMANDS: Mapping[str, Command] = {
    "probe": probe_command,
    "agents": agents_command,
    "tasks": tasks_command,
    "run": run_command,
    "report": report_command,
    "export": export_command,
    "import": import_command,
    "table": table_command,
}
