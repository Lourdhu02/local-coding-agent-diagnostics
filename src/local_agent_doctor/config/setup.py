import hashlib
import json
import platform
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from local_agent_doctor.config.errors import ConfigError
from local_agent_doctor.store.records import SetupRecord

MODEL_FIELDS = ("model_name", "model_repo", "model_revision")
QUANT_FIELDS = ("quant_format", "quant_bits", "quant_producer")
SERVER_FIELDS = ("server_kind", "server_version", "server_image", "server_image_digest")
LAUNCH_FLAG_FIELDS = (
    "tool_call_parser",
    "reasoning_parser",
    "chat_template",
    "context_length",
    "slots",
    "speculative_decoding",
    "prefix_caching",
    "kv_cache_type",
    "parallelism",
)
HARDWARE_FIELDS = (
    "machine",
    "accelerator",
    "memory_gb",
    "units",
    "interconnect",
    "driver_version",
    "cuda_version",
)
SYSTEM_FIELDS = ("os_name", "os_version", "kernel_version", "dgx_os_version")
TOP_LEVEL_FIELDS = (
    *MODEL_FIELDS,
    *QUANT_FIELDS,
    *SERVER_FIELDS,
    "launch_flags",
    *HARDWARE_FIELDS,
    *SYSTEM_FIELDS,
    "submitter",
)
REQUIRED_FIELDS = (
    *MODEL_FIELDS,
    *QUANT_FIELDS,
    "server_kind",
    "server_version",
    "machine",
    "accelerator",
    "memory_gb",
    "units",
    "os_name",
    "os_version",
)
SECRET_WORDS = ("key", "token", "secret", "password")


def _reject_secrets(mapping: Mapping[str, Any], where: str) -> None:
    for name in mapping:
        lowered = str(name).lower()
        if any(word in lowered for word in SECRET_WORDS) and lowered != "kv_cache_type":
            raise ConfigError(
                f"{where}: {name} looks like a secret; keys come from the environment"
            )


def read_setup_file(path: Path) -> dict[str, Any]:
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ConfigError(f"cannot read setup file {path}: {error}") from error
    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ConfigError(f"{path}: the setup file must be a mapping")
    _reject_secrets(loaded, str(path))
    unknown = sorted(set(loaded) - set(TOP_LEVEL_FIELDS))
    if unknown:
        raise ConfigError(f"{path}: unknown fields {', '.join(unknown)}")
    flags = loaded.get("launch_flags", {})
    if flags is None:
        flags = {}
    if not isinstance(flags, dict):
        raise ConfigError(f"{path}: launch_flags must be a mapping")
    _reject_secrets(flags, f"{path} launch_flags")
    unknown_flags = sorted(set(flags) - set(LAUNCH_FLAG_FIELDS))
    if unknown_flags:
        raise ConfigError(f"{path}: unknown launch flags {', '.join(unknown_flags)}")
    loaded["launch_flags"] = flags
    return loaded


def system_fields() -> dict[str, str]:
    system = platform.system()
    fields = {"os_name": system, "os_version": platform.version() or platform.release()}
    if system == "Linux":
        fields["kernel_version"] = platform.release()
    return fields


def _empty(value: Any) -> bool:
    return value is None or value == "" or value == {}


def build_setup(
    file_values: Mapping[str, Any],
    detected: Mapping[str, Any],
    system: Mapping[str, Any],
) -> SetupRecord:
    data: dict[str, Any] = {key: value for key, value in system.items() if not _empty(value)}
    data.update({key: value for key, value in file_values.items() if key != "launch_flags"})
    flags: dict[str, Any] = dict(file_values.get("launch_flags") or {})
    for key, value in detected.items():
        if _empty(value):
            continue
        if key in LAUNCH_FLAG_FIELDS:
            flags.setdefault(key, value)
        else:
            data[key] = value
    data["launch_flags"] = flags
    data.pop("submitter", None)
    missing = [key for key in REQUIRED_FIELDS if _empty(data.get(key))]
    missing += [f"launch_flags.{key}" for key in LAUNCH_FLAG_FIELDS if _empty(flags.get(key))]
    canonical = json.dumps(data, sort_keys=True, default=str)
    setup_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return SetupRecord(setup_id=setup_id, data=data, complete=not missing, missing=tuple(missing))
