import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NoReturn

from local_agent_doctor import __version__
from local_agent_doctor.agents.registry import agent_ids
from local_agent_doctor.cli.commands import COMMANDS
from local_agent_doctor.cli.context import CliContext, Output
from local_agent_doctor.config.defaults import DEFAULT_AGENT_IMAGE, DEFAULT_REPEATS
from local_agent_doctor.exit_codes import ExitCode
from local_agent_doctor.runner.session import SessionError
from local_agent_doctor.servers.identify import SERVER_KINDS
from local_agent_doctor.store.records import SandboxMode


class UsageError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise UsageError(f"{self.prog}: {message}")


def _output_options(parser: argparse.ArgumentParser, store: bool) -> None:
    volume = parser.add_mutually_exclusive_group()
    volume.add_argument("--quiet", action="store_true", help="print less")
    volume.add_argument("--verbose", action="store_true", help="print more")
    parser.add_argument("--json", action="store_true", help="print one JSON document on stdout")
    if store:
        parser.add_argument("--store", type=Path, help="SQLite store (default: user data folder)")


def _server_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--server", required=True, metavar="URL", help="model server base address")
    parser.add_argument("--server-kind", choices=SERVER_KINDS, help="server kind")
    parser.add_argument("--model", help="model name as the server knows it")
    parser.add_argument("--setup", type=Path, metavar="FILE", help="YAML setup file")


def build_parser() -> argparse.ArgumentParser:
    parser = Parser(
        prog="local-agent-doctor",
        description="Check which coding tools work with a local model server, and why not.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)

    probe = commands.add_parser("probe", help="check the server and print likely fixes")
    _server_options(probe)
    _output_options(probe, store=True)

    agents = commands.add_parser("agents", help="list supported tools that are installed")
    agents.add_argument("--image", metavar="REF", help="look inside this container image instead")
    _output_options(agents, store=False)

    tasks = commands.add_parser("tasks", help="list tasks, groups and limits")
    _output_options(tasks, store=False)

    run = commands.add_parser("run", help="probe the server, then run tasks for each tool")
    _server_options(run)
    run.add_argument("--agent", action="append", default=[], choices=agent_ids(), help="repeatable")
    run.add_argument("--task", action="append", default=[], metavar="ID", help="task id or group")
    run.add_argument("--repeats", type=int, default=DEFAULT_REPEATS, metavar="N")
    run.add_argument("--time-limit", type=int, metavar="SECONDS", help="per task run")
    run.add_argument(
        "--sandbox",
        choices=[mode.value for mode in SandboxMode],
        default=SandboxMode.CONTAINER.value,
    )
    run.add_argument("--image", default=DEFAULT_AGENT_IMAGE, metavar="REF")
    run.add_argument("--keep-workspaces", action="store_true")
    run.add_argument("--seed", type=int, metavar="N")
    run.add_argument("--sampling", action="append", default=[], metavar="KEY=VALUE")
    run.add_argument(
        "--disable-betas", action="store_true", help="for servers that reject beta fields"
    )
    run.add_argument("--submitter", default="", help="name to credit in the result file")
    _output_options(run, store=True)

    report = commands.add_parser("report", help="write an HTML report for runs")
    report.add_argument("run_ids", nargs="*", metavar="RUN_ID", help="default: the latest run")
    report.add_argument("--output", type=Path, metavar="FILE")
    _output_options(report, store=True)

    export = commands.add_parser("export", help="write a result file for one run")
    export.add_argument("run_id", nargs="?", metavar="RUN_ID", help="default: the latest run")
    export.add_argument("--output", type=Path, metavar="DIR", help="default: current folder")
    _output_options(export, store=True)

    imported = commands.add_parser("import", help="read a result file into the store")
    imported.add_argument("file", type=Path, metavar="FILE")
    imported.add_argument("--replace", action="store_true", help="replace a run already stored")
    _output_options(imported, store=True)

    table = commands.add_parser("table", help="build the public table from accepted runs")
    table.add_argument("--results", type=Path, metavar="DIR", help="default: ./results")
    _output_options(table, store=True)
    return parser


def main(argv: Sequence[str] | None = None, context: CliContext | None = None) -> int:
    ctx = context or CliContext()
    try:
        args = build_parser().parse_args(argv)
    except UsageError as error:
        print(str(error), file=ctx.stderr)
        return ExitCode.USAGE
    out = Output(ctx, quiet=args.quiet, verbose=args.verbose, as_json=args.json)
    command: Callable[[argparse.Namespace, CliContext, Output], int] = COMMANDS[args.command]
    try:
        return command(args, ctx, out)
    except SessionError as error:
        out.error(error.message)
        return error.exit_code
    except KeyboardInterrupt:
        out.error("interrupted")
        return ExitCode.INTERRUPTED


def entry() -> None:
    sys.exit(main(sys.argv[1:]))
