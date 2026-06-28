"""Font identification: which families render, their foundry, and license status.

Replicating a look means reusing fonts, which are licensed assets. This module
maps each used family to its source so the report can say what's safe to reuse
(e.g. Google Fonts) and what needs a license (Adobe, Monotype, unknown self-host).
"""
from __future__ import annotations

import re
from typing import Any

SYSTEM_FAMILIES = {
    "arial", "helvetica", "helvetica neue", "times", "times new roman", "georgia",
    "courier", "courier new", "verdana", "tahoma", "trebuchet ms", "segoe ui",
    "system-ui", "-apple-system", "blinkmacsystemfont", "ui-sans-serif", "ui-serif",
    "ui-monospace", "sans-serif", "serif", "monospace", "cursive", "emoji", "math",
    "apple color emoji", "segoe ui emoji",
}

_FOUNDRY_SIGNS = [
    (("fonts.gstatic.com", "fonts.googleapis.com"), "Google Fonts",
     "Free (OFL/Apache) - safe to self-host or link."),
    (("use.typekit.net", "typekit", "adobe"), "Adobe Fonts",
     "Requires an Adobe Fonts (Typekit) license/project - cannot self-host."),
    (("fast.fonts.net", "fonts.com", "monotype"), "Monotype",
     "Commercial license required."),
    (("cloud.typography.com",), "Hoefler&Co", "Commercial license required."),
]


def _first_family(stack: str) -> str:
    first = stack.split(",")[0].strip().strip("\"'")
    return first


def _classify(family: str, src: str) -> tuple[str, str]:
    low_src = (src or "").lower()
    for signs, foundry, note in _FOUNDRY_SIGNS:
        if any(s in low_src for s in signs):
            return foundry, note
    if family.lower() in SYSTEM_FAMILIES:
        return "system", "System / web-safe font - no import needed."
    if src:
        return "self-hosted", "Self-hosted webfont - confirm its license before reuse."
    return "system", "Likely a system/fallback font - no webfont loaded."


def _import_hint(family: str, foundry: str) -> str:
    slug = re.sub(r"\s+", "+", family.strip())
    if foundry == "Google Fonts":
        return f"https://fonts.google.com/specimen/{slug}"
    if foundry == "Adobe Fonts":
        return "Add the family to an Adobe Fonts web project, then embed its kit."
    if foundry == "system":
        return "Reference directly in the font stack; nothing to import."
    if foundry == "self-hosted":
        return "Obtain/verify the license, then self-host the @font-face files."
    return "Source the licensed font files from the foundry."


def identify(raw: dict[str, Any]) -> dict[str, Any]:
    typography = raw.get("typography", {})
    face_src = { (f.get("family") or "").lower(): f.get("src", "") for f in raw.get("fontFaces", []) }
    loaded = { (f.get("family") or "").lower() for f in raw.get("loadedFonts", []) }

    heading_counts: dict[str, int] = {}
    body_counts: dict[str, int] = {}
    total_counts: dict[str, int] = {}
    for key, info in typography.items():
        family = _first_family(key.split(" | ")[0])
        if not family:
            continue
        count = info.get("count", 0) if isinstance(info, dict) else 0
        total_counts[family] = total_counts.get(family, 0) + count
        bucket = heading_counts if (isinstance(info, dict) and info.get("heading")) else body_counts
        bucket[family] = bucket.get(family, 0) + count

    families = []
    for family, count in sorted(total_counts.items(), key=lambda kv: kv[1], reverse=True):
        src = face_src.get(family.lower(), "")
        foundry, note = _classify(family, src)
        families.append({
            "name": family,
            "used": count,
            "rendered": family.lower() in loaded or bool(src),
            "foundry": foundry,
            "license": note,
            "import_hint": _import_hint(family, foundry),
        })

    primary_heading = max(heading_counts, key=heading_counts.get) if heading_counts else None
    primary_body = max(body_counts, key=body_counts.get) if body_counts else None
    return {
        "families": families,
        "primary_heading": primary_heading,
        "primary_body": primary_body,
    }
