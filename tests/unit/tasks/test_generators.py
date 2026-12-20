import hashlib

from local_agent_doctor.tasks.generators import (
    GENERATORS,
    LARGE_WORKSPACE_TARGET,
    LONG_FILE_LINES,
    LONG_FILE_NAME,
    NEEDLE_PHRASE,
    generate,
    task_seed,
)


def test_every_generator_is_deterministic_for_a_seed() -> None:
    for name in GENERATORS:
        assert generate(name, 11) == generate(name, 11)


def test_seeded_word_varies_with_the_seed() -> None:
    words = {generate("seeded-word", seed).facts["word"] for seed in range(20)}
    assert len(words) > 15


def test_token_fact_is_the_hash_prefix_of_the_data_file() -> None:
    generated = generate("token-data", 3)
    expected = hashlib.sha256(generated.files["data.txt"]).hexdigest()[:12]
    assert generated.facts["token"] == expected


def test_needle_is_in_exactly_one_note() -> None:
    generated = generate("notes-needle", 0)
    holders = [path for path, data in generated.files.items() if NEEDLE_PHRASE.encode() in data]
    assert len(generated.files) == 30
    assert holders == [f"notes/{generated.facts['needle_file']}"]


def test_large_workspace_has_three_hundred_files_and_one_flag() -> None:
    generated = generate("large-workspace", 0)
    holders = [path for path, data in generated.files.items() if b"enable_legacy_export" in data]
    assert len(generated.files) == 300
    assert holders == [LARGE_WORKSPACE_TARGET]


def test_long_file_target_is_in_the_last_fifty_lines() -> None:
    lines = generate("long-file", 0).files[LONG_FILE_NAME].decode().splitlines()
    assert len(lines) == LONG_FILE_LINES
    position = lines.index("def closing_balance_rate():")
    assert position >= LONG_FILE_LINES - 50


def test_reference_text_is_about_twenty_thousand_tokens() -> None:
    text = generate("long-reference-text", 0).facts["reference_text"]
    assert 78000 <= len(text) <= 90000
    assert "$" not in text


def test_task_seed_depends_on_task_and_repeat() -> None:
    assert task_seed(1, "t12-mcp-single-tool", 1) == task_seed(1, "t12-mcp-single-tool", 1)
    assert task_seed(1, "t12-mcp-single-tool", 1) != task_seed(1, "t12-mcp-single-tool", 2)
    assert task_seed(1, "t12-mcp-single-tool", 1) != task_seed(2, "t12-mcp-single-tool", 1)
