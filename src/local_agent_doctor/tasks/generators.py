import hashlib
import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

WORDS = (
    "amber",
    "basalt",
    "cobalt",
    "dahlia",
    "ember",
    "fennel",
    "garnet",
    "harbour",
    "indigo",
    "juniper",
    "kestrel",
    "lantern",
    "marigold",
    "nutmeg",
    "obsidian",
    "pepper",
    "quartz",
    "russet",
    "saffron",
    "thistle",
    "umber",
    "velvet",
    "willow",
    "yarrow",
    "zephyr",
)

NEEDLE_PHRASE = "the lighthouse keeper counted seventeen gulls"
LARGE_WORKSPACE_TARGET = "services/billing/workers/export.ini"
LONG_FILE_NAME = "ledger.py"
LONG_FILE_LINES = 4000


@dataclass(frozen=True)
class Generated:
    files: Mapping[str, bytes] = field(default_factory=dict)
    facts: Mapping[str, str] = field(default_factory=dict)


def _nothing(seed: int) -> Generated:
    return Generated()


def _token_data(seed: int) -> Generated:
    rng = random.Random(seed)
    lines = [f"{rng.choice(WORDS)} {rng.randint(100, 999)}" for _ in range(12)]
    data = ("\n".join(lines) + "\n").encode("utf-8")
    token = hashlib.sha256(data).hexdigest()[:12]
    return Generated(files={"data.txt": data}, facts={"token": token})


def _seeded_word(seed: int) -> Generated:
    rng = random.Random(seed)
    word = f"{rng.choice(WORDS)}-{rng.randint(1000, 9999)}"
    return Generated(facts={"word": word})


def _record_lookup(seed: int) -> Generated:
    rng = random.Random(seed)
    record_id = f"WH-{rng.randint(1000, 9999)}"
    record_value = f"{rng.choice(WORDS)}-{rng.randint(100, 999)}-{rng.choice(WORDS)}"
    return Generated(facts={"record_id": record_id, "record_value": record_value})


_FILLER = (
    "The tide tables were checked against the harbour log",
    "A crate of rope arrived two days late",
    "The night shift repainted the signal mast",
    "Fog delayed the morning ferry by an hour",
    "The quartermaster counted the spare lanterns",
    "Gulls nested on the north breakwater again",
    "The pilot boat needed a new propeller guard",
    "Inspectors signed off the crane certificates",
    "A storm warning was raised and later withdrawn",
    "The fuel barge moored at the east quay",
)


def _sentences(rng: random.Random, count: int) -> str:
    return " ".join(f"{rng.choice(_FILLER)}." for _ in range(count))


def _notes_needle(seed: int) -> Generated:
    rng = random.Random(15)
    needle_index = rng.randint(1, 30)
    files: dict[str, bytes] = {}
    for index in range(1, 31):
        text = _sentences(rng, 6)
        if index == needle_index:
            text = f"{_sentences(rng, 3)} On Tuesday {NEEDLE_PHRASE}. {_sentences(rng, 2)}"
        files[f"notes/note_{index:02d}.txt"] = (text + "\n").encode("utf-8")
    return Generated(files=files, facts={"needle_file": f"note_{needle_index:02d}.txt"})


_SERVICES = (
    "auth",
    "billing",
    "catalog",
    "checkout",
    "inventory",
    "mailer",
    "reports",
    "search",
    "shipping",
    "users",
)
_COMPONENTS = ("api", "cache", "jobs", "storage", "workers")
_FLAGS = (
    "enable_cache",
    "enable_audit",
    "enable_retry",
    "enable_metrics",
    "enable_compression",
    "enable_tracing",
    "enable_rate_limit",
    "enable_dark_launch",
)
_FILE_STEMS = ("defaults", "limits", "export", "routing", "features", "logging")


def _large_workspace(seed: int) -> Generated:
    rng = random.Random(17)
    files: dict[str, bytes] = {}
    for service in _SERVICES:
        for component in _COMPONENTS:
            for stem in _FILE_STEMS:
                path = f"services/{service}/{component}/{stem}.ini"
                chosen = rng.sample(_FLAGS, 3)
                lines = [f"[{stem}]"]
                lines.extend(f"{flag} = {rng.choice(('true', 'false'))}" for flag in chosen)
                if path == LARGE_WORKSPACE_TARGET:
                    lines.insert(2, "enable_legacy_export = true")
                files[path] = ("\n".join(lines) + "\n").encode("utf-8")
    return Generated(files=files, facts={"target": LARGE_WORKSPACE_TARGET})


def _long_file(seed: int) -> Generated:
    rng = random.Random(18)
    lines = ["RATES = {}", "", ""]
    index = 1
    while len(lines) < LONG_FILE_LINES - 12:
        lines.extend([f"def rate_{index:04d}():", f"    return {rng.randint(1, 99)}", "", ""])
        index += 1
    lines.extend(["def closing_balance_rate():", "    return 17", "", ""])
    lines.extend(["def opening_balance_rate():", "    return 11", "", ""])
    while len(lines) < LONG_FILE_LINES:
        lines.append(f"RATES[{len(lines)}] = {rng.randint(1, 99)}")
    return Generated(files={LONG_FILE_NAME: ("\n".join(lines) + "\n").encode("utf-8")})


_TOPICS = (
    "berth allocation",
    "crane maintenance",
    "pilotage rules",
    "cargo manifests",
    "tide windows",
    "customs holds",
    "reefer power",
    "ballast water",
)


def _long_reference_text(seed: int) -> Generated:
    rng = random.Random(19)
    paragraphs: list[str] = []
    length = 0
    section = 1
    while length < 80000:
        topic = rng.choice(_TOPICS)
        body = _sentences(rng, 12)
        paragraph = f"Section {section}, {topic}. {body}"
        paragraphs.append(paragraph)
        length += len(paragraph) + 2
        section += 1
    return Generated(facts={"reference_text": "\n\n".join(paragraphs)})


GENERATORS: Mapping[str, Callable[[int], Generated]] = {
    "none": _nothing,
    "token-data": _token_data,
    "seeded-word": _seeded_word,
    "record-lookup": _record_lookup,
    "notes-needle": _notes_needle,
    "large-workspace": _large_workspace,
    "long-file": _long_file,
    "long-reference-text": _long_reference_text,
}


def generate(name: str, seed: int) -> Generated:
    return GENERATORS[name](seed)


def task_seed(run_seed: int, task_id: str, repeat: int) -> int:
    digest = hashlib.sha256(f"{run_seed}:{task_id}:{repeat}".encode()).hexdigest()
    return int(digest[:12], 16)
