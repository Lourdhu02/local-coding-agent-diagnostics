import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, TextIO

PROTOCOL_VERSION = "2025-06-18"
SERVER_NAME = "tasktools"

LOOKUP_DOMAINS = (
    "account",
    "address",
    "allowance",
    "asset",
    "audit",
    "badge",
    "batch",
    "berth",
    "budget",
    "carrier",
    "certificate",
    "claim",
    "contract",
    "courier",
    "crew",
    "customer",
    "customs",
    "delivery",
    "department",
    "device",
    "dispatch",
    "dock",
    "employee",
    "equipment",
    "expense",
    "facility",
    "fleet",
    "freight",
    "fuel",
    "harbour",
    "incident",
    "inspection",
    "insurance",
    "invoice",
    "lease",
    "licence",
    "maintenance",
    "manifest",
    "meter",
    "order",
    "pallet",
    "parcel",
    "payment",
    "permit",
    "pilot",
    "port",
    "purchase",
    "refund",
    "route",
    "schedule",
    "shipment",
    "site",
    "supplier",
    "tariff",
    "terminal",
    "timesheet",
    "vehicle",
    "vendor",
    "vessel",
    "warehouse",
)

TICKET_PRIORITIES = ("low", "medium", "high", "urgent")

TICKET_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ticket": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "minLength": 1},
                "priority": {"type": "string", "enum": list(TICKET_PRIORITIES)},
                "estimate_hours": {"type": "integer", "minimum": 1, "maximum": 40},
                "labels": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["title", "priority", "estimate_hours", "labels"],
            "additionalProperties": False,
        }
    },
    "required": ["ticket"],
    "additionalProperties": False,
}


def lookup_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {"record_id": {"type": "string", "description": "Record identifier"}},
        "required": ["record_id"],
        "additionalProperties": False,
    }


def tool_definitions(mode: str) -> list[dict[str, Any]]:
    if mode == "single-tool":
        return [
            {
                "name": "fetch_word",
                "description": "Return the word chosen for this task run.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            }
        ]
    if mode == "many-tools":
        return [
            {
                "name": f"lookup_{domain}_record",
                "description": f"Look up one {domain} record by its identifier.",
                "inputSchema": lookup_schema(),
            }
            for domain in LOOKUP_DOMAINS
        ]
    return [
        {
            "name": "create_ticket",
            "description": "Create one ticket in the tracker.",
            "inputSchema": TICKET_SCHEMA,
        }
    ]


def validate_ticket(arguments: Any) -> list[str]:
    if not isinstance(arguments, dict):
        return ["arguments must be an object"]
    errors = [f"unexpected field {key}" for key in arguments if key != "ticket"]
    ticket = arguments.get("ticket")
    if not isinstance(ticket, dict):
        return [*errors, "ticket must be an object"]
    allowed = {"title", "priority", "estimate_hours", "labels"}
    errors.extend(f"unexpected field ticket.{key}" for key in ticket if key not in allowed)
    errors.extend(f"missing field ticket.{key}" for key in sorted(allowed) if key not in ticket)
    title = ticket.get("title")
    if "title" in ticket and (not isinstance(title, str) or not title):
        errors.append("ticket.title must be a non-empty string")
    if "priority" in ticket and ticket.get("priority") not in TICKET_PRIORITIES:
        errors.append("ticket.priority must be one of " + ", ".join(TICKET_PRIORITIES))
    hours = ticket.get("estimate_hours")
    if "estimate_hours" in ticket and (
        not isinstance(hours, int) or isinstance(hours, bool) or not 1 <= hours <= 40
    ):
        errors.append("ticket.estimate_hours must be an integer from 1 to 40")
    labels = ticket.get("labels")
    if "labels" in ticket and (
        not isinstance(labels, list) or not all(isinstance(item, str) for item in labels)
    ):
        errors.append("ticket.labels must be a list of strings")
    return errors


def validate_lookup(arguments: Any) -> list[str]:
    if not isinstance(arguments, dict):
        return ["arguments must be an object"]
    record_id = arguments.get("record_id")
    errors = [f"unexpected field {key}" for key in arguments if key != "record_id"]
    if not isinstance(record_id, str) or not record_id:
        errors.append("record_id must be a non-empty string")
    return errors


class TaskToolServer:
    def __init__(
        self, mode: str, log_path: Path, word: str = "", record_id: str = "", record_value: str = ""
    ) -> None:
        self.mode = mode
        self.log_path = log_path
        self.word = word
        self.record_id = record_id
        self.record_value = record_value
        self.tools = {tool["name"]: tool for tool in tool_definitions(mode)}

    def log_call(self, tool: str, arguments: Any, errors: list[str]) -> None:
        record = {"tool": tool, "arguments": arguments, "valid": not errors, "errors": errors}
        with self.log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(record, sort_keys=True) + "\n")

    def call_tool(self, name: str, arguments: Any) -> tuple[str, bool]:
        if name not in self.tools:
            self.log_call(name, arguments, [f"unknown tool {name}"])
            return f"Unknown tool: {name}", True
        if name == "fetch_word":
            self.log_call(name, arguments, [])
            return self.word, False
        if name == "create_ticket":
            errors = validate_ticket(arguments)
            self.log_call(name, arguments, errors)
            if errors:
                return "Invalid arguments: " + "; ".join(errors), True
            return "Created ticket T-1", False
        errors = validate_lookup(arguments)
        self.log_call(name, arguments, errors)
        if errors:
            return "Invalid arguments: " + "; ".join(errors), True
        if name == "lookup_warehouse_record" and arguments.get("record_id") == self.record_id:
            return self.record_value, False
        return f"No record {arguments.get('record_id')} found by {name}", False

    def handle(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method")
        request_id = message.get("id")
        if request_id is None:
            return None
        handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
            "initialize": self.on_initialize,
            "ping": lambda params: {},
            "tools/list": lambda params: {"tools": list(self.tools.values())},
            "tools/call": self.on_tools_call,
        }
        handler = handlers.get(str(method))
        if handler is None:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        params = message.get("params")
        result = handler(params if isinstance(params, dict) else {})
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    def on_initialize(self, params: dict[str, Any]) -> dict[str, Any]:
        requested = params.get("protocolVersion")
        return {
            "protocolVersion": requested if isinstance(requested, str) else PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": "0.1.0"},
        }

    def on_tools_call(self, params: dict[str, Any]) -> dict[str, Any]:
        arguments = params.get("arguments")
        text, is_error = self.call_tool(
            str(params.get("name")), arguments if arguments is not None else {}
        )
        return {"content": [{"type": "text", "text": text}], "isError": is_error}


def serve(server: TaskToolServer, source: TextIO, sink: TextIO) -> None:
    for line in source:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            reply: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
        else:
            reply = server.handle(message) if isinstance(message, dict) else None
        if reply is not None:
            sink.write(json.dumps(reply) + "\n")
            sink.flush()


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="mcp_test_server")
    parser.add_argument(
        "--mode", required=True, choices=["single-tool", "many-tools", "structured-arguments"]
    )
    parser.add_argument("--log", required=True)
    parser.add_argument("--word", default="")
    parser.add_argument("--record-id", default="")
    parser.add_argument("--record-value", default="")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    options = parse_arguments(argv)
    server = TaskToolServer(
        options.mode, Path(options.log), options.word, options.record_id, options.record_value
    )
    serve(server, sys.stdin, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
