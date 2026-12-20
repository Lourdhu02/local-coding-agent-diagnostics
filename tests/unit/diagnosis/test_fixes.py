from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.diagnosis.fixes import SYMPTOMS, explaining_finding, likely_fix
from local_agent_doctor.probes.finding import (
    REASONING_OUTPUT,
    STRUCTURED_TOOL_CALLS,
    Finding,
    FindingStatus,
)

PARSER_PROBLEM = Finding(
    probe=STRUCTURED_TOOL_CALLS,
    status=FindingStatus.PROBLEM,
    evidence="the tool call came back as text in the message content",
    likely_fix=(
        "enable the tool-call parser that matches this model family in the server's launch flags."
    ),
    surface="openai-chat",
)


def test_every_category_has_a_symptom() -> None:
    assert set(SYMPTOMS) == set(Category)


def test_fix_is_worded_as_symptom_check_and_change() -> None:
    text = likely_fix(Category.TOOL_CALL_AS_TEXT, [PARSER_PROBLEM])
    assert text == (
        "The server returned tool calls as plain text, and the structured tool calls check found "
        "that the tool call came back as text in the message content. Likely fix: enable the "
        "tool-call parser that matches this model family in the server's launch flags."
    )


def test_no_fix_without_a_problem_finding_that_explains_the_category() -> None:
    passing = Finding(probe=REASONING_OUTPUT, status=FindingStatus.OK, evidence="content returned")
    assert likely_fix(Category.EMPTY_RESPONSE, [passing]) is None
    assert likely_fix(Category.WRONG_RESULT, [PARSER_PROBLEM]) is None
    assert explaining_finding(Category.PROSE_NO_EDIT, [PARSER_PROBLEM]) is PARSER_PROBLEM
