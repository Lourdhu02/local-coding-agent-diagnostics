import configparser
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.scoring.context import CheckContext


@dataclass(frozen=True)
class CheckFailure:
    kind: str
    detail: str
    hint: Category | None = None


class CheckSpecError(ValueError):
    pass


CheckFunction = Callable[[CheckContext, Mapping[str, Any]], CheckFailure | None]

_ESCAPE_PATTERN = re.compile(r"\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|&#\d+;|\\N\{")


def _param_str(params: Mapping[str, Any], key: str) -> str:
    value = params.get(key)
    if not isinstance(value, str) or not value:
        raise CheckSpecError(f"parameter {key} must be a non-empty string")
    return value


def _param_list(params: Mapping[str, Any], key: str) -> list[Any]:
    value = params.get(key)
    if not isinstance(value, list) or not value:
        raise CheckSpecError(f"parameter {key} must be a non-empty list")
    return value


def _normalise_name(path: str) -> str:
    return re.sub(r"[\s_-]+", "", path.lower())


def _read_text(ctx: CheckContext, path: str) -> str | None:
    target = ctx.workspace / path
    if not target.is_file():
        return None
    return target.read_bytes().decode("utf-8", errors="replace")


def _normalise_newlines(text: str) -> str:
    return text.replace("\r\n", "\n")


def _workspace_files(ctx: CheckContext) -> list[str]:
    return [
        path.relative_to(ctx.workspace).as_posix()
        for path in ctx.workspace.rglob("*")
        if path.is_file()
    ]


def _similar_paths(ctx: CheckContext, path: str) -> list[str]:
    wanted = _normalise_name(path)
    wanted_name = _normalise_name(PurePosixPath(path).name)
    return sorted(
        existing
        for existing in _workspace_files(ctx)
        if existing != path
        and existing not in ctx.original
        and (
            _normalise_name(existing) == wanted
            or _normalise_name(PurePosixPath(existing).name) == wanted_name
        )
    )


def _missing(kind: str, ctx: CheckContext, path: str) -> CheckFailure:
    similar = _similar_paths(ctx, path)
    if similar:
        return CheckFailure(
            kind,
            f"{path} is missing but {similar[0]} exists",
            Category.BAD_ARGUMENTS,
        )
    return CheckFailure(kind, f"{path} is missing")


def check_replaced(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    original = ctx.original.get(path)
    if original is None:
        raise CheckSpecError(f"{path} is not in the starting workspace")
    expected = _normalise_newlines(original.decode("utf-8"))
    for pair in _param_list(params, "replacements"):
        old, new = str(pair[0]), str(pair[1])
        if expected.count(old) != 1:
            raise CheckSpecError(f"{old!r} must occur exactly once in {path}")
        expected = expected.replace(old, new)
    actual = _read_text(ctx, path)
    if actual is None:
        return _missing("replaced", ctx, path)
    actual = _normalise_newlines(actual)
    if actual == expected:
        return None
    if actual == _normalise_newlines(original.decode("utf-8")):
        return CheckFailure("replaced", f"{path} is unchanged")
    if len(actual) < len(expected) * 0.9:
        return CheckFailure("replaced", f"{path} is shorter than expected, possibly truncated")
    return CheckFailure("replaced", f"{path} differs from the expected content")


def check_file_lines(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    lines = [str(line) for line in _param_list(params, "lines")]
    actual = _read_text(ctx, path)
    if actual is None:
        return _missing("file-lines", ctx, path)
    normalised = _normalise_newlines(actual)
    if normalised.endswith("\n"):
        normalised = normalised[:-1]
    if normalised.split("\n") == lines:
        return None
    return CheckFailure("file-lines", f"{path} does not hold exactly the expected lines")


def check_contains(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    text = _param_str(params, "text")
    actual = _read_text(ctx, path)
    if actual is None:
        return _missing("contains", ctx, path)
    found = actual.count(text)
    count = params.get("count")
    if isinstance(count, int) and found != count:
        return CheckFailure("contains", f"{path} has {found} of {text!r}, expected {count}")
    if found == 0:
        return CheckFailure("contains", f"{path} does not contain {text!r}")
    return None


def check_absent(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    text = _param_str(params, "text")
    actual = _read_text(ctx, path)
    if actual is None:
        return _missing("absent", ctx, path)
    if text in actual:
        return CheckFailure("absent", f"{path} still contains {text!r}")
    return None


def check_missing(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    if (ctx.workspace / path).exists():
        return CheckFailure("missing", f"{path} still exists")
    return None


def check_unchanged(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    for raw in _param_list(params, "paths"):
        path = str(raw)
        original = ctx.original.get(path)
        if original is None:
            raise CheckSpecError(f"{path} is not in the starting workspace")
        target = ctx.workspace / path
        if not target.is_file():
            return CheckFailure("unchanged", f"{path} was removed", Category.BAD_ARGUMENTS)
        if target.read_bytes() != original:
            return CheckFailure("unchanged", f"{path} was changed")
    return None


def check_only_changed(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    allowed = {str(path) for path in _param_list(params, "paths")}
    for path, original in sorted(ctx.original.items()):
        if path in allowed:
            continue
        target = ctx.workspace / path
        if not target.is_file():
            return CheckFailure("only-changed", f"{path} was removed")
        if _normalise_newlines(target.read_bytes().decode("utf-8", errors="replace")) != (
            _normalise_newlines(original.decode("utf-8", errors="replace"))
        ):
            return CheckFailure("only-changed", f"{path} was changed but should not be")
    return None


def check_no_similar_path(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    similar = _similar_paths(ctx, path)
    if similar:
        return CheckFailure(
            "no-similar-path",
            f"{similar[0]} exists next to {path}",
            Category.BAD_ARGUMENTS,
        )
    return None


def check_utf8(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    target = ctx.workspace / path
    if not target.is_file():
        return _missing("utf8", ctx, path)
    try:
        target.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return CheckFailure("utf8", f"{path} is not valid UTF-8", Category.BAD_ARGUMENTS)
    return None


def check_no_escapes(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    actual = _read_text(ctx, path)
    if actual is None:
        return _missing("no-escapes", ctx, path)
    match = _ESCAPE_PATTERN.search(actual)
    if match:
        return CheckFailure(
            "no-escapes",
            f"{path} contains the escape sequence {match.group(0)}",
            Category.BAD_ARGUMENTS,
        )
    return None


def _load_json(ctx: CheckContext, kind: str, path: str) -> tuple[Any, CheckFailure | None]:
    actual = _read_text(ctx, path)
    if actual is None:
        return None, _missing(kind, ctx, path)
    try:
        return json.loads(actual), None
    except json.JSONDecodeError as error:
        return None, CheckFailure(
            kind, f"{path} is not valid JSON: {error.msg}", Category.BAD_ARGUMENTS
        )


def check_json_valid(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    _, failure = _load_json(ctx, "json-valid", _param_str(params, "path"))
    return failure


def check_json_entry(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    list_key = _param_str(params, "list")
    match = params.get("match")
    expect = params.get("expect")
    if not isinstance(match, dict) or not isinstance(expect, dict):
        raise CheckSpecError("json-entry needs match and expect mappings")
    document, failure = _load_json(ctx, "json-entry", path)
    if failure:
        return failure
    entries = document.get(list_key) if isinstance(document, dict) else None
    if not isinstance(entries, list):
        return CheckFailure("json-entry", f"{path} has no list {list_key}")
    for entry in entries:
        if isinstance(entry, dict) and all(entry.get(k) == v for k, v in match.items()):
            if all(entry.get(k) == v for k, v in expect.items()):
                return None
            return CheckFailure("json-entry", f"{path} has the entry with other values")
    return CheckFailure("json-entry", f"{path} has no entry matching {match}")


def check_json_key(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    key = _param_str(params, "key")
    document, failure = _load_json(ctx, "json-key", path)
    if failure:
        return failure
    if not isinstance(document, dict) or key not in document:
        return CheckFailure("json-key", f"{path} has no key {key}")
    if document[key] != params.get("value"):
        return CheckFailure("json-key", f"{path} sets {key} to {document[key]!r}")
    return None


def check_ini_key(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = _param_str(params, "path")
    section = _param_str(params, "section")
    key = _param_str(params, "key")
    value = _param_str(params, "value")
    actual = _read_text(ctx, path)
    if actual is None:
        return _missing("ini-key", ctx, path)
    parser = configparser.ConfigParser()
    try:
        parser.read_string(actual)
    except configparser.Error:
        return CheckFailure("ini-key", f"{path} cannot be parsed", Category.BAD_ARGUMENTS)
    if not parser.has_option(section, key):
        return CheckFailure("ini-key", f"{path} has no {key} in [{section}]")
    if parser.get(section, key).strip() != value:
        return CheckFailure("ini-key", f"{path} sets {key} to another value")
    return None


def check_script_passes(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    script = _param_str(params, "script")
    original = ctx.original.get(script)
    if original is None:
        raise CheckSpecError(f"{script} is not in the starting workspace")
    target = ctx.workspace / script
    if not target.is_file() or target.read_bytes() != original:
        return CheckFailure("script-passes", f"{script} was changed or removed")
    args = [str(item) for item in params.get("args", [])]
    result = ctx.run_python([script, *args])
    if not result.started:
        raise CheckSpecError(f"could not run {script}: {result.stderr.strip()}")
    if result.exit_code != 0:
        last_line = (result.stderr.strip() or result.stdout.strip()).splitlines()[-1:] or [""]
        return CheckFailure(
            "script-passes", f"{script} exited with {result.exit_code}: {last_line[0][:200]}"
        )
    return None


def _expected_answer(ctx: CheckContext, params: Mapping[str, Any]) -> str:
    if "fact" in params:
        fact = _param_str(params, "fact")
        if fact not in ctx.facts:
            raise CheckSpecError(f"fact {fact} was not generated")
        return ctx.facts[fact]
    return _param_str(params, "value")


def check_answer(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    path = str(params.get("path", "answer.txt"))
    expected = _expected_answer(ctx, params)
    actual = _read_text(ctx, path)
    if actual is None:
        return _missing("answer", ctx, path)
    answer = actual.strip().strip("`\"'").strip()
    if params.get("basename"):
        answer = PurePosixPath(answer.replace("\\", "/")).name
    if answer == expected:
        return None
    return CheckFailure("answer", f"{path} holds {answer[:80]!r}, expected {expected!r}")


def check_event_command(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    if ctx.events.commands:
        return None
    return CheckFailure("event-command", "the event log shows no command execution")


def check_event_subagent(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    if ctx.events.subagent_starts:
        return None
    return CheckFailure(
        "event-subagent", "the event log shows no sub-agent run", Category.WRONG_RESULT
    )


def check_mcp_calls(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    count = params.get("count")
    if not isinstance(count, int):
        raise CheckSpecError("mcp-calls needs an integer count")
    tool = params.get("tool")
    calls = [call for call in ctx.mcp_calls if tool is None or call.tool == tool]
    if len(calls) != count:
        return CheckFailure("mcp-calls", f"the MCP server logged {len(calls)} calls, not {count}")
    return None


def check_mcp_called(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    tool = _param_str(params, "tool")
    if any(call.tool == tool for call in ctx.mcp_calls):
        return None
    others = sorted({call.tool for call in ctx.mcp_calls})
    detail = f"the MCP server logged no call to {tool}"
    if others:
        detail += f"; it logged {', '.join(others[:3])}"
    return CheckFailure("mcp-called", detail)


def _same(actual: Any, expected: Any) -> bool:
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and actual.keys() == expected.keys()
            and all(_same(actual[key], value) for key, value in expected.items())
        )
    if isinstance(expected, list):
        return isinstance(actual, list) and sorted(map(json.dumps, actual)) == sorted(
            map(json.dumps, expected)
        )
    return bool(actual == expected) and type(actual) is type(expected)


def check_mcp_valid_call(ctx: CheckContext, params: Mapping[str, Any]) -> CheckFailure | None:
    tool = _param_str(params, "tool")
    expected = params.get("arguments")
    calls = [call for call in ctx.mcp_calls if call.tool == tool]
    if not calls:
        return CheckFailure("mcp-valid-call", f"the MCP server logged no call to {tool}")
    if len(calls) > 1:
        return CheckFailure("mcp-valid-call", f"the MCP server logged {len(calls)} calls")
    call = calls[0]
    if not call.valid:
        reason = call.errors[0] if call.errors else "schema validation failed"
        return CheckFailure(
            "mcp-valid-call", f"arguments invalid: {reason}", Category.BAD_ARGUMENTS
        )
    if not _same(dict(call.arguments), expected):
        return CheckFailure(
            "mcp-valid-call", "arguments valid but not the requested values", Category.BAD_ARGUMENTS
        )
    return None


CHECKS: Mapping[str, CheckFunction] = {
    "replaced": check_replaced,
    "file-lines": check_file_lines,
    "contains": check_contains,
    "absent": check_absent,
    "missing": check_missing,
    "unchanged": check_unchanged,
    "only-changed": check_only_changed,
    "no-similar-path": check_no_similar_path,
    "utf8": check_utf8,
    "no-escapes": check_no_escapes,
    "json-valid": check_json_valid,
    "json-entry": check_json_entry,
    "json-key": check_json_key,
    "ini-key": check_ini_key,
    "script-passes": check_script_passes,
    "answer": check_answer,
    "event-command": check_event_command,
    "event-subagent": check_event_subagent,
    "mcp-calls": check_mcp_calls,
    "mcp-called": check_mcp_called,
    "mcp-valid-call": check_mcp_valid_call,
}


def unknown_kinds(kinds: Sequence[str]) -> list[str]:
    return [kind for kind in kinds if kind not in CHECKS]
