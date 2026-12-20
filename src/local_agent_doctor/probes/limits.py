from local_agent_doctor.probes.finding import CONTEXT_LIMIT, SLOTS, Finding, FindingStatus

CHARS_PER_TOKEN = 4
TOOL_SYSTEM_PROMPT_TOKENS = 24000


def estimated_tokens(chars: int) -> int:
    return -(-chars // CHARS_PER_TOKEN)


def required_context(largest_prompt_chars: int) -> int:
    return estimated_tokens(largest_prompt_chars) + TOOL_SYSTEM_PROMPT_TOKENS


def probe_context_limit(context_length: int | None, required: int) -> Finding:
    details = {"context_length": context_length, "required": required}
    if context_length is None:
        return Finding(
            CONTEXT_LIMIT,
            FindingStatus.SKIPPED,
            "the server does not expose its context length; record it in the setup file",
            details=details,
        )
    if context_length < required:
        return Finding(
            CONTEXT_LIMIT,
            FindingStatus.PROBLEM,
            f"the context length is {context_length} tokens, below the about {required} tokens "
            "the largest task needs with a tool's system prompt",
            likely_fix=f"raise the context length setting to at least {required} tokens.",
            details=details,
        )
    return Finding(
        CONTEXT_LIMIT,
        FindingStatus.OK,
        f"the context length of {context_length} tokens covers the about {required} needed",
        details=details,
    )


def probe_slots(slots: int | None, parallel_requests: int) -> Finding:
    details = {"slots": slots, "parallel_requests": parallel_requests}
    if slots is None:
        return Finding(
            SLOTS,
            FindingStatus.SKIPPED,
            "the server does not expose its slot count; record it in the setup file",
            details=details,
        )
    if slots < parallel_requests:
        return Finding(
            SLOTS,
            FindingStatus.PROBLEM,
            f"the server has {slots} slot(s), fewer than the {parallel_requests} parallel "
            "requests sub-agent tasks can send",
            likely_fix=f"raise the slot setting to at least {parallel_requests}, "
            "or run one task at a time.",
            details=details,
        )
    return Finding(
        SLOTS,
        FindingStatus.OK,
        f"the server has {slots} slot(s) for up to {parallel_requests} parallel requests",
        details=details,
    )
