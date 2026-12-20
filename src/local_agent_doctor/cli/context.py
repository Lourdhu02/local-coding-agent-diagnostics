import json
import os
import shutil
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, TextIO

import httpx

from local_agent_doctor.config.defaults import default_store_path
from local_agent_doctor.process import CommandRunner, SubprocessRunner
from local_agent_doctor.runner.session import Environment, random_id, utc_now
from local_agent_doctor.tasks.locate import default_tasks_root


@dataclass
class CliContext:
    stdout: TextIO = field(default_factory=lambda: sys.stdout)
    stderr: TextIO = field(default_factory=lambda: sys.stderr)
    runner: CommandRunner = field(default_factory=SubprocessRunner)
    transport: httpx.BaseTransport | None = None
    which: Callable[[str], str | None] = shutil.which
    environ: Mapping[str, str] = field(default_factory=lambda: dict(os.environ))
    now: Callable[[], datetime] = utc_now
    new_id: Callable[[], str] = random_id
    tasks_root: Path = field(default_factory=default_tasks_root)
    work_root: Path | None = None
    cwd: Path = field(default_factory=Path.cwd)

    def default_store(self) -> Path:
        return default_store_path(self.environ)

    def environment(self) -> Environment:
        return Environment(
            runner=self.runner,
            tasks_root=self.tasks_root,
            transport=self.transport,
            which=self.which,
            environ=self.environ,
            now=self.now,
            new_id=self.new_id,
            work_root=self.work_root,
        )


@dataclass
class Output:
    context: CliContext
    quiet: bool = False
    verbose: bool = False
    as_json: bool = False

    def line(self, text: str = "") -> None:
        if not self.quiet and not self.as_json:
            print(text, file=self.context.stdout)

    def detail(self, text: str) -> None:
        if self.verbose and not self.as_json:
            print(text, file=self.context.stdout)

    def note(self, text: str) -> None:
        print(text, file=self.context.stderr)

    def error(self, text: str) -> None:
        print(f"error: {text}", file=self.context.stderr)

    def data(self, payload: Any) -> None:
        if self.as_json:
            print(
                json.dumps(payload, indent=2, sort_keys=True, default=str), file=self.context.stdout
            )
