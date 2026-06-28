"""GitHub token resolution for sota-scout.

Looks up the token from the environment first, then from a ``.env`` file found
by searching the current working directory, the directories above this script
(so the repo's own .env is found even when the skill is junction-linked into
~/.claude/skills and run from another project), and the home directory.

Accepts GITHUB_AUTH_TOKEN (preferred) or GITHUB_TOKEN. Never prints the value.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

TOKEN_KEYS = ("GITHUB_AUTH_TOKEN", "GITHUB_TOKEN")


def _parse_env_file(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return data
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            data[key] = val
    return data


def _candidate_env_files() -> list[Path]:
    candidates: list[Path] = []
    seen: set[Path] = set()

    def add(p: Path) -> None:
        if p not in seen:
            seen.add(p)
            candidates.append(p)

    cwd = Path.cwd()
    for parent in (cwd, *cwd.parents):
        add(parent / ".env")
    src = Path(__file__).resolve()
    for parent in src.parents:
        add(parent / ".env")
    add(Path.home() / ".claude" / ".env")
    add(Path.home() / ".env")
    return candidates


@lru_cache(maxsize=1)
def _dotenv_values() -> dict[str, str]:
    for path in _candidate_env_files():
        if path.is_file():
            values = _parse_env_file(path)
            if any(values.get(k) for k in TOKEN_KEYS):
                return values
    return {}


def get_github_token() -> str | None:
    for key in TOKEN_KEYS:
        val = os.environ.get(key)
        if val:
            return val.strip()
    values = _dotenv_values()
    for key in TOKEN_KEYS:
        if values.get(key):
            return values[key].strip()
    return None
