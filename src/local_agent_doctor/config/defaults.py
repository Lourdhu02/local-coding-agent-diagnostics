import os
import sys
from collections.abc import Mapping
from pathlib import Path

APP_NAME = "local-agent-doctor"
DEFAULT_REPEATS = 3
DEFAULT_TIME_LIMIT_S = 600
DEFAULT_TURN_LIMIT = 30
DEFAULT_AGENT_IMAGE = "ghcr.io/lourdhu02/local-agent-doctor-sandbox:0.1.0"
DEFAULT_RELAY_IMAGE = "docker.io/alpine/socat:1.8.0.3"
API_KEY_ENV = "LOCAL_AGENT_DOCTOR_API_KEY"
STORE_FILE = "results.sqlite"


def user_data_dir(environ: Mapping[str, str] | None = None, platform: str | None = None) -> Path:
    env = os.environ if environ is None else environ
    system = platform or sys.platform
    home = Path(env.get("HOME") or env.get("USERPROFILE") or Path.home())
    if system.startswith("win"):
        base = env.get("LOCALAPPDATA") or env.get("APPDATA")
        return Path(base) / APP_NAME if base else home / "AppData" / "Local" / APP_NAME
    if system == "darwin":
        return home / "Library" / "Application Support" / APP_NAME
    xdg = env.get("XDG_DATA_HOME")
    return (Path(xdg) if xdg else home / ".local" / "share") / APP_NAME


def default_store_path(
    environ: Mapping[str, str] | None = None, platform: str | None = None
) -> Path:
    return user_data_dir(environ, platform) / STORE_FILE
