"""Gather condensed raw material so Claude can write the 'technique card'.

The script does NOT summarise (that's the calling agent's job) — it fetches and
trims the README + an architecture/design doc if present, plus the heading
outline, giving Claude immediate material to map onto the current task.
"""
from __future__ import annotations

import re
from typing import Any

ARCH_PATHS = (
    "ARCHITECTURE.md",
    "docs/ARCHITECTURE.md",
    "docs/architecture.md",
    "DESIGN.md",
    "docs/DESIGN.md",
    "docs/design.md",
)


def condense(text: str, max_chars: int = 2000) -> str:
    """Strip badges/images/HTML and collapse whitespace, then head-truncate."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # markdown images
    text = re.sub(r"<[^>]+>", "", text)  # raw HTML tags
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) > max_chars:
        text = text[:max_chars].rstrip() + " …"
    return text


def headings(text: str, limit: int = 12) -> list[str]:
    found = re.findall(r"^#{1,3}\s+(.+?)\s*#*$", text, flags=re.MULTILINE)
    return [h.strip() for h in found[:limit]]


def gather_technique(gh: Any, owner: str, repo: str) -> dict[str, Any]:
    readme = gh.readme_text(owner, repo)
    arch = ""
    for path in ARCH_PATHS:
        arch = gh.file_text(owner, repo, path)
        if arch:
            break
    return {
        "readme_excerpt": condense(readme),
        "headings": headings(readme),
        "has_architecture_doc": bool(arch),
        "architecture_excerpt": condense(arch, 1500) if arch else "",
    }
