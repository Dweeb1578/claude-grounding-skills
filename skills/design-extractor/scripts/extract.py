"""Render a URL in headless Chromium and harvest its raw design data.

Injects assets/extractor.js to read computed styles/stylesheets/fonts, and
recovers cross-origin stylesheets (whose .cssRules are CORS-blocked) from
intercepted CSS network responses so @media/@keyframes/@font-face are captured.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright
from playwright.sync_api import Error as PWError
from playwright.sync_api import TimeoutError as PWTimeout

EXTRACTOR_JS = Path(__file__).resolve().parent.parent / "assets" / "extractor.js"
_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

_BP_RE = re.compile(r"(?:min|max)-width\s*:\s*(\d+(?:\.\d+)?)(px|em|rem)", re.I)
_KF_RE = re.compile(r"@(?:-webkit-|-moz-|-o-)?keyframes\s+([A-Za-z0-9_-]+)", re.I)
_FF_RE = re.compile(r"@font-face\s*\{([^}]*)\}", re.I)
_FAM_RE = re.compile(r"font-family\s*:\s*[\"']?([^;\"']+)[\"']?", re.I)
_SRC_RE = re.compile(r"src\s*:\s*([^;]+)", re.I)
_ROOT_RE = re.compile(r":root\s*\{([^}]*)\}", re.I)
_VAR_RE = re.compile(r"(--[\w-]+)\s*:\s*([^;]+)")


def parse_css_text(text: str) -> dict[str, Any]:
    breakpoints: dict[str, int] = {}
    for m in _BP_RE.finditer(text):
        key = f"{m.group(1)}{m.group(2)}"
        breakpoints[key] = breakpoints.get(key, 0) + 1
    keyframes = {m.group(1) for m in _KF_RE.finditer(text)}
    font_faces = []
    for block in _FF_RE.findall(text):
        fam = _FAM_RE.search(block)
        src = _SRC_RE.search(block)
        if fam:
            font_faces.append({"family": fam.group(1).strip(), "src": src.group(1).strip() if src else ""})
    custom_props: dict[str, str] = {}
    for block in _ROOT_RE.findall(text):
        for m in _VAR_RE.finditer(block):
            custom_props.setdefault(m.group(1), m.group(2).strip())
    return {
        "breakpoints": breakpoints,
        "keyframes": keyframes,
        "fontFaces": font_faces,
        "customProps": custom_props,
    }


def _dedup_font_faces(faces: list[dict[str, str]]) -> list[dict[str, str]]:
    seen, out = set(), []
    for face in faces:
        key = (face.get("family", ""), face.get("src", "")[:120])
        if key not in seen:
            seen.add(key)
            out.append(face)
    return out


def extract(
    url: str,
    *,
    timeout_ms: int = 45000,
    viewport: tuple[int, int] = (1366, 900),
    headed: bool = False,
) -> dict[str, Any]:
    js_source = EXTRACTOR_JS.read_text(encoding="utf-8")
    captured: dict[str, str] = {}

    def on_response(resp: Any) -> None:
        try:
            ctype = resp.headers.get("content-type", "")
            if resp.url.endswith(".css") or "text/css" in ctype:
                captured[resp.url] = resp.text()
        except (PWError, Exception):  # body may be unavailable; ignore
            pass

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=not headed)
        context = browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]}, user_agent=_UA
        )
        page = context.new_page()
        page.on("response", on_response)

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        except PWTimeout:
            pass  # extract whatever rendered
        for state in ("networkidle", "load"):
            try:
                page.wait_for_load_state(state, timeout=8000)
                break
            except PWTimeout:
                continue
        try:
            page.evaluate("async () => { try { await document.fonts.ready; } catch (e) {} return true; }")
        except PWError:
            pass
        # Trigger lazy styles/fonts.
        try:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(400)
            page.evaluate("window.scrollTo(0, 0)")
        except PWError:
            pass

        raw = page.evaluate(js_source)

        # Recover any cross-origin sheets the page JS couldn't read.
        for href in raw.get("blockedStylesheets", []):
            if href not in captured:
                try:
                    captured[href] = context.request.get(href).text()
                except (PWError, Exception):
                    pass
        browser.close()

    # Merge findings from captured CSS text (covers cross-origin sheets the page
    # JS couldn't read: breakpoint frequencies, keyframes, @font-face, :root vars).
    breakpoints: dict[str, int] = dict(raw.get("breakpoints", {}) or {})
    keyframes = set(raw.get("keyframes", []))
    font_faces = list(raw.get("fontFaces", []))
    custom_props: dict[str, str] = dict(raw.get("customProps", {}) or {})
    for text in captured.values():
        parsed = parse_css_text(text)
        for key, count in parsed["breakpoints"].items():
            breakpoints[key] = breakpoints.get(key, 0) + count
        keyframes |= parsed["keyframes"]
        font_faces += parsed["fontFaces"]
        for key, value in parsed["customProps"].items():
            custom_props.setdefault(key, value)

    raw["breakpoints"] = breakpoints
    raw["keyframes"] = sorted(keyframes)
    raw["fontFaces"] = _dedup_font_faces(font_faces)
    raw["customProps"] = custom_props
    raw["stylesheetsCaptured"] = len(captured)
    return raw
