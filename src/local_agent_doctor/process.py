import subprocess
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProcessResult:
    exit_code: int | None
    stdout: str
    stderr: str
    started: bool = True
    timed_out: bool = False
    duration_s: float = 0.0

    @property
    def succeeded(self) -> bool:
        return self.started and not self.timed_out and self.exit_code == 0


class CommandRunner(Protocol):
    def run(
        self,
        argv: Sequence[str],
        *,
        cwd: str | None = None,
        env: Mapping[str, str] | None = None,
        stdin_text: str | None = None,
        timeout_s: float | None = None,
    ) -> ProcessResult: ...


def _as_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


class SubprocessRunner:
    def run(
        self,
        argv: Sequence[str],
        *,
        cwd: str | None = None,
        env: Mapping[str, str] | None = None,
        stdin_text: str | None = None,
        timeout_s: float | None = None,
    ) -> ProcessResult:
        started_at = time.monotonic()
        try:
            completed = subprocess.run(
                list(argv),
                cwd=cwd,
                env=dict(env) if env is not None else None,
                input=stdin_text if stdin_text is not None else "",
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                check=False,
            )
        except FileNotFoundError as missing:
            return ProcessResult(
                exit_code=None,
                stdout="",
                stderr=str(missing),
                started=False,
                duration_s=time.monotonic() - started_at,
            )
        except PermissionError as denied:
            return ProcessResult(
                exit_code=None,
                stdout="",
                stderr=str(denied),
                started=False,
                duration_s=time.monotonic() - started_at,
            )
        except subprocess.TimeoutExpired as expired:
            return ProcessResult(
                exit_code=None,
                stdout=_as_text(expired.stdout),
                stderr=_as_text(expired.stderr),
                timed_out=True,
                duration_s=time.monotonic() - started_at,
            )
        return ProcessResult(
            exit_code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            duration_s=time.monotonic() - started_at,
        )
