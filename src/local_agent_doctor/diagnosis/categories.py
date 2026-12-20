from enum import StrEnum


class Category(StrEnum):
    API_INCOMPATIBLE = "api-incompatible"
    CONTEXT_EXCEEDED = "context-exceeded"
    EMPTY_RESPONSE = "empty-response"
    UNKNOWN_TOOL = "unknown-tool"
    MALFORMED_TOOL_CALL = "malformed-tool-call"
    TOOL_CALL_AS_TEXT = "tool-call-as-text"
    BAD_ARGUMENTS = "bad-arguments"
    PROSE_NO_EDIT = "prose-no-edit"
    WRONG_RESULT = "wrong-result"
    TIMEOUT = "timeout"
    SERVER_ERROR = "server-error"
    AGENT_CRASH = "agent-crash"


PRECEDENCE: tuple[Category, ...] = tuple(Category)
