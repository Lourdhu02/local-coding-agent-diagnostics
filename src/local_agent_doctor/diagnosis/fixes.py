from collections.abc import Mapping, Sequence

from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.probes import finding as probe
from local_agent_doctor.probes.finding import Finding

TOOL_EVAL_BENCH_URL = "https://github.com/SeraphimSerapis/tool-eval-bench"

EXPLAINING_PROBES: Mapping[Category, tuple[str, ...]] = {
    Category.API_INCOMPATIBLE: (probe.API_SURFACES,),
    Category.CONTEXT_EXCEEDED: (probe.CONTEXT_LIMIT,),
    Category.EMPTY_RESPONSE: (probe.REASONING_OUTPUT,),
    Category.UNKNOWN_TOOL: (probe.STRUCTURED_TOOL_CALLS, probe.MANY_TOOLS),
    Category.MALFORMED_TOOL_CALL: (probe.STRUCTURED_TOOL_CALLS, probe.MANY_TOOLS),
    Category.TOOL_CALL_AS_TEXT: (probe.STRUCTURED_TOOL_CALLS, probe.MANY_TOOLS),
    Category.BAD_ARGUMENTS: (probe.STRUCTURED_TOOL_CALLS,),
    Category.PROSE_NO_EDIT: (probe.STRUCTURED_TOOL_CALLS,),
    Category.SERVER_ERROR: (probe.SLOTS,),
}

SYMPTOMS: Mapping[Category, str] = {
    Category.API_INCOMPATIBLE: "The server rejected the request format",
    Category.CONTEXT_EXCEEDED: "The request did not fit the server's context",
    Category.EMPTY_RESPONSE: "The model returned no content and no tool call",
    Category.UNKNOWN_TOOL: "The model called a tool that does not exist",
    Category.MALFORMED_TOOL_CALL: "Tool calls arrived malformed",
    Category.TOOL_CALL_AS_TEXT: "The server returned tool calls as plain text",
    Category.BAD_ARGUMENTS: "Tool calls carried wrong arguments",
    Category.PROSE_NO_EDIT: "The model answered in prose and never edited a file",
    Category.WRONG_RESULT: "Tools were used but the end state was wrong",
    Category.TIMEOUT: "The task hit its time or turn limit",
    Category.SERVER_ERROR: "The server returned a 5xx error",
    Category.AGENT_CRASH: "The tool process stopped abnormally",
}


def explaining_finding(category: Category, findings: Sequence[Finding]) -> Finding | None:
    wanted = EXPLAINING_PROBES.get(category, ())
    for probe_id in wanted:
        for finding in findings:
            if finding.probe == probe_id and finding.is_problem:
                return finding
    return None


def likely_fix(category: Category, findings: Sequence[Finding]) -> str | None:
    finding = explaining_finding(category, findings)
    if finding is None:
        return None
    evidence = finding.evidence.rstrip(".")
    return (
        f"{SYMPTOMS[category]}, and the {finding.title} check found that {evidence}. "
        f"Likely fix: {finding.likely_fix}"
    )
