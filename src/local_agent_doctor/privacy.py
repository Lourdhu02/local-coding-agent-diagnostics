import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field

SECRET_PLACEHOLDER = "<secret>"
HOST_PLACEHOLDER = "<host>"
USER_PLACEHOLDER = "<user>"
PATH_PLACEHOLDER = "<path>"

_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"\b(?:ghp|gho|ghs|github_pat|hf|xox[abp])_[A-Za-z0-9_]{8,}"),
    re.compile(
        r"(?i)(\b(?:api[_-]?key|access[_-]?token|auth[_-]?token|token|secret|password|key)"
        r"[\"']?\s*[:=]\s*[\"']?)([^\s\"',}]{4,})"
    ),
)


def remove_secrets(text: str) -> str:
    cleaned = text
    for pattern in _SECRET_PATTERNS:
        if pattern.groups == 2:
            cleaned = pattern.sub(lambda match: match.group(1) + SECRET_PLACEHOLDER, cleaned)
        elif pattern.groups == 1:
            cleaned = pattern.sub(lambda match: match.group(1) + " " + SECRET_PLACEHOLDER, cleaned)
        else:
            cleaned = pattern.sub(SECRET_PLACEHOLDER, cleaned)
    return cleaned


def _longest_first(values: Iterable[str]) -> list[str]:
    return sorted({value for value in values if len(value) >= 2}, key=len, reverse=True)


@dataclass
class Scrubber:
    hostnames: list[str] = field(default_factory=list)
    usernames: list[str] = field(default_factory=list)
    paths: list[str] = field(default_factory=list)
    replaced: Counter[str] = field(default_factory=Counter)

    def scrub(self, text: str) -> str:
        cleaned = remove_secrets(text)
        if cleaned != text:
            self.replaced["secret"] += 1
        for path in _longest_first(self._path_variants()):
            cleaned = self._replace(cleaned, path, PATH_PLACEHOLDER, "path")
        for host in _longest_first(self.hostnames):
            cleaned = self._replace_word(cleaned, host, HOST_PLACEHOLDER, "hostname")
        for user in _longest_first(self.usernames):
            cleaned = self._replace_word(cleaned, user, USER_PLACEHOLDER, "user name")
        return cleaned

    def _path_variants(self) -> list[str]:
        variants: list[str] = []
        for path in self.paths:
            variants.extend({path, path.replace("\\", "/"), path.replace("/", "\\")})
        return variants

    def _replace(self, text: str, value: str, placeholder: str, kind: str) -> str:
        count = text.count(value)
        if count:
            self.replaced[kind] += count
            return text.replace(value, placeholder)
        return text

    def _replace_word(self, text: str, value: str, placeholder: str, kind: str) -> str:
        pattern = re.compile(r"(?<![A-Za-z0-9_.-])" + re.escape(value) + r"(?![A-Za-z0-9_-])")
        cleaned, count = pattern.subn(placeholder, text)
        if count:
            self.replaced[kind] += count
        return cleaned
