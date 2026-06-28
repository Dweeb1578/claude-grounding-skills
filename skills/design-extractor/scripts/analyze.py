"""design-extractor orchestrator CLI.

Render a site -> extract -> tokens -> fonts -> emit -> report.

    python analyze.py --url https://stripe.com --mode both --out ./design-audit

Outputs (in --out): tokens.json (W3C), variables.css, tailwind.tokens.js, report.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import emit
import extract as extractor
import fonts as fonts_mod
import tokens as tokens_mod
from colors import parse_color


# --- grounded diagnostics ---------------------------------------------------
def _luminance(hex_or_color: str) -> float | None:
    parsed = parse_color(hex_or_color)
    if not parsed:
        return None
    r, g, b, _a = parsed

    def lin(x: float) -> float:
        x /= 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast(c1: str, c2: str) -> float | None:
    l1, l2 = _luminance(c1), _luminance(c2)
    if l1 is None or l2 is None:
        return None
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def diagnostics(token_doc: dict[str, Any]) -> list[str]:
    tokens = token_doc["tokens"]
    notes: list[str] = []

    color = tokens.get("color", {})
    palette_n = sum(1 for k in color if k.startswith("palette-"))
    if palette_n:
        verdict = "tight" if palette_n <= 12 else "sprawling — candidate for consolidation"
        notes.append(f"Palette has {palette_n} distinct colors ({verdict}).")
    text = color.get("text", {}).get("primary", {}).get("$value")
    bg = color.get("background", {}).get("primary", {}).get("$value")
    if text and bg:
        ratio = _contrast(text, bg)
        if ratio is not None:
            flag = "PASS AA" if ratio >= 4.5 else ("PASS AA-large only" if ratio >= 3 else "FAILS AA")
            notes.append(f"Primary text {text} on background {bg}: contrast {ratio}:1 ({flag}).")

    spacing_vals = [t["$value"]["value"] for t in tokens.get("spacing", {}).values()]
    if spacing_vals:
        on8 = sum(1 for v in spacing_vals if v % 8 == 0)
        on4 = sum(1 for v in spacing_vals if v % 4 == 0)
        base = "8px" if on8 == len(spacing_vals) else ("4px" if on4 == len(spacing_vals) else "inconsistent")
        notes.append(f"Spacing scale ({len(spacing_vals)} steps) grid: {base}.")

    fs = tokens.get("fontSize", {})
    if len(fs) >= 2:
        notes.append(f"Type scale exposes {len(fs)} sizes — check for a consistent modular ratio.")
    durs = tokens.get("duration", {})
    if durs:
        notes.append(f"Motion uses {len(durs)} distinct durations — standardise if they cluster.")
    return notes


# --- report -----------------------------------------------------------------
def _dim(value: Any) -> str:
    if isinstance(value, dict) and "value" in value:
        v = value["value"]
        v = int(v) if float(v).is_integer() else v
        return f"{v}{value.get('unit', 'px')}"
    return str(value)


def build_report(token_doc: dict[str, Any], fonts_info: dict[str, Any],
                 mode: str, emitted: dict[str, str]) -> str:
    tokens = token_doc["tokens"]
    meta = token_doc["meta"]
    L: list[str] = [f"# Design system — {meta.get('title') or meta.get('url')}", ""]
    L.append(f"`{meta.get('url')}` · {meta.get('elements_scanned')} elements scanned · "
             f"{meta.get('stylesheets_captured')} stylesheets captured")
    L.append("")

    # Colors
    L.append("## Colors")
    color = tokens.get("color", {})
    for key in ("background", "text", "border", "brand"):
        node = color.get(key)
        if not node:
            continue
        if "$value" in node:
            L.append(f"- **{key}**: `{node['$value']}`")
        else:
            L.append(f"- **{key}**: " + ", ".join(f"{s} `{t['$value']}`" for s, t in node.items()))
    palette = [(k, v) for k, v in color.items() if k.startswith("palette-")]
    if palette:
        L.append("\n| token | hex | note |\n|---|---|---|")
        for k, v in palette:
            L.append(f"| {k} | `{v['$value']}` | {v.get('$description', '')} |")

    # Typography
    L.append("\n## Typography")
    fams = fonts_info.get("families", [])
    if fams:
        L.append("| family | used | foundry | license | reuse |\n|---|---|---|---|---|")
        for f in fams[:8]:
            L.append(f"| {f['name']} | {f['used']} | {f['foundry']} | {f['license']} | {f['import_hint']} |")
    styles = tokens.get("typography", {})
    if styles:
        L.append("\n| style | family | size | weight | line-height |\n|---|---|---|---|---|")
        for name, t in styles.items():
            v = t["$value"]
            fam = ", ".join(v.get("fontFamily", [])) or "—"
            L.append(f"| {name} | {fam} | {_dim(v['fontSize'])} | {v['fontWeight']} | {v['lineHeight']} |")

    # Scales
    def scale_line(label: str, group: dict[str, Any], fmt) -> None:
        if group:
            L.append(f"- **{label}**: " + " · ".join(fmt(n, t) for n, t in group.items()))

    L.append("\n## Scales & system")
    scale_line("Spacing", tokens.get("spacing", {}), lambda n, t: _dim(t["$value"]))
    scale_line("Radii", tokens.get("radius", {}), lambda n, t: f"{n}={_dim(t['$value'])}")
    scale_line("Font sizes", tokens.get("fontSize", {}), lambda n, t: f"{n}={_dim(t['$value'])}")
    scale_line("Weights", tokens.get("fontWeight", {}), lambda n, t: str(t["$value"]))
    scale_line("Breakpoints", tokens.get("breakpoint", {}), lambda n, t: _dim(t["$value"]))
    scale_line("Durations", tokens.get("duration", {}), lambda n, t: f"{n}={_dim(t['$value'])}")
    if tokens.get("shadow"):
        L.append(f"- **Shadows**: {len(tokens['shadow'])} elevation levels")
    if tokens.get("zIndex"):
        L.append(f"- **z-index layers**: " + ", ".join(f"{n}={t['$value']}" for n, t in tokens["zIndex"].items()))
    if meta.get("keyframes"):
        L.append(f"- **Animations (@keyframes)**: {', '.join(meta['keyframes'][:12])}")

    sv = meta.get("source_variables", {})
    if sv:
        L.append(f"\n## Source CSS variables ({len(sv)})")
        L.append("_The site's own declared tokens — often the cleanest ground truth._\n")
        L.append("```css")
        for k, v in list(sv.items())[:40]:
            L.append(f"{k}: {v};")
        L.append("```")

    # Mode sections
    if mode in ("replicate", "both"):
        L.append("\n## Replicate this design")
        L.append(f"- Tokens: `{Path(emitted.get('tokens', 'tokens.json')).name}` "
                 f"(W3C) · CSS vars: `{Path(emitted.get('css', 'variables.css')).name}` "
                 f"· Tailwind: `{Path(emitted.get('tailwind', 'tailwind.tokens.js')).name}`")
        L.append("- Fonts to source (respect licensing):")
        for f in fams[:6]:
            L.append(f"  - **{f['name']}** — {f['foundry']}. {f['import_hint']}")
        L.append("- Drop `variables.css` into the target project and map components to the "
                 "`--color-*`, `--space-*`, `--font-*` variables, or merge the Tailwind file.")

    if mode in ("improve", "both"):
        L.append("\n## Improve this design")
        L.append("**Grounded diagnostics:**")
        for note in diagnostics(token_doc):
            L.append(f"- {note}")
        L.append("\n> Use these facts as a starting point and propose concrete, dynamic "
                 "improvements: tighten the type scale to a modular ratio, fix any contrast "
                 "failures, normalise spacing to one grid, add purposeful motion/easing, and "
                 "elevate hierarchy — each justified by the data above, not generic advice.")

    return "\n".join(L) + "\n"


def _force_utf8_stdio() -> None:
    # Site text (titles, CSS) is arbitrary Unicode; Windows consoles default to cp1252.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="Extract a site's design system into tokens.")
    ap.add_argument("--url", required=True)
    ap.add_argument("--mode", choices=["improve", "replicate", "both"], default="both")
    ap.add_argument("--out", default="./design-audit")
    ap.add_argument("--threshold", type=float, default=2.3, help="color cluster deltaE merge threshold")
    ap.add_argument("--max-elements", type=int, default=7000)
    ap.add_argument("--viewport", default="1366x900")
    ap.add_argument("--headed", action="store_true", help="run a visible browser (debug)")
    ap.add_argument("--no-emit", action="store_true", help="skip writing CSS/Tailwind files")
    ap.add_argument("--save-raw", action="store_true", help="also write raw extraction JSON")
    args = ap.parse_args(argv)

    try:
        w, h = (int(x) for x in args.viewport.lower().split("x"))
    except ValueError:
        w, h = 1366, 900

    print(f"  [design-extractor] rendering {args.url} ...", file=sys.stderr)
    try:
        raw = extractor.extract(args.url, viewport=(w, h), headed=args.headed)
    except Exception as exc:  # noqa: BLE001 - surface any Playwright/render failure cleanly
        print(f"  [design-extractor] extraction failed: {exc}", file=sys.stderr)
        return 1

    if not raw.get("elementsScanned"):
        print("  [design-extractor] warning: no elements scanned (page may have blocked rendering).",
              file=sys.stderr)

    fonts_info = fonts_mod.identify(raw)
    token_doc = tokens_mod.build(raw, fonts_info, color_threshold=args.threshold)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    emitted: dict[str, str] = {}
    if not args.no_emit:
        emitted = emit.write(token_doc, out_dir)
    else:
        path = out_dir / "tokens.json"
        path.write_text(json.dumps(token_doc, indent=2), encoding="utf-8")
        emitted = {"tokens": str(path)}
    if args.save_raw:
        (out_dir / "raw.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")

    report = build_report(token_doc, fonts_info, args.mode, emitted)
    (out_dir / "report.md").write_text(report, encoding="utf-8")

    print(f"  wrote {out_dir / 'report.md'} and {len(emitted)} artifact(s) to {out_dir}")
    for note in diagnostics(token_doc):
        print(f"   · {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
