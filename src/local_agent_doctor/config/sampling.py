from collections.abc import Iterable
from typing import Any

from local_agent_doctor.config.errors import ConfigError

FLOAT_KEYS = ("temperature", "top_p")
INT_KEYS = ("top_k", "max_tokens", "seed")
SAMPLING_KEYS = (*FLOAT_KEYS, *INT_KEYS)


def parse_sampling(items: Iterable[str]) -> dict[str, Any]:
    values: dict[str, Any] = dict.fromkeys(SAMPLING_KEYS)
    for item in items:
        key, separator, raw = item.partition("=")
        key = key.strip()
        if not separator or key not in SAMPLING_KEYS:
            raise ConfigError(
                f"--sampling takes KEY=VALUE with KEY one of {', '.join(SAMPLING_KEYS)}"
            )
        try:
            values[key] = float(raw) if key in FLOAT_KEYS else int(raw)
        except ValueError as error:
            raise ConfigError(f"--sampling {key} needs a number, not {raw!r}") from error
    return values
