"""Turn the raw harvest into W3C Design-Tokens (DTCG)-shaped tokens.

Frequency drives everything: the colors/sizes/spacings used most often are the
real system; rare values are one-offs. Colors are clustered perceptually
(colors.cluster_colors); type/spacing/radii/shadow/motion are aggregated into
named scales. Output mirrors the DTCG format ($type/$value/$description).
"""
from __future__ import annotations

import re
from typing import Any

from colors import cluster_colors

_DIM_RE = re.compile(r"^(-?\d+(?:\.\d+)?)(px|rem|em|%)?$")
_NAMED_EASING = {
    "linear": [0, 0, 1, 1],
    "ease": [0.25, 0.1, 0.25, 1],
    "ease-in": [0.42, 0, 1, 1],
    "ease-out": [0, 0, 0.58, 1],
    "ease-in-out": [0.42, 0, 0.58, 1],
}


# --- small helpers ----------------------------------------------------------
def _parse_dim(value: str) -> tuple[float, str] | None:
    m = _DIM_RE.match(value.strip())
    if not m:
        return None
    return (float(m.group(1)), m.group(2) or "px")


def _dim_value(value: str) -> dict[str, Any]:
    d = _parse_dim(value)
    return {"value": d[0], "unit": d[1]} if d else {"value": 0, "unit": "px"}


def _dim_token(num: float, unit: str = "px") -> dict[str, Any]:
    return {"$type": "dimension", "$value": {"value": num, "unit": unit}}


def _first_family(stack: str) -> str:
    return stack.split(",")[0].strip().strip("\"'")


def _int_weight(weight: str) -> int | None:
    weight = (weight or "").strip().lower()
    if weight in ("normal", "regular"):
        return 400
    if weight == "bold":
        return 700
    try:
        return int(float(weight))
    except ValueError:
        return None


def _color_token(cluster: dict[str, Any]) -> dict[str, Any]:
    return {"$type": "color", "$value": cluster["hex"]}


# --- section builders -------------------------------------------------------
def _color_tokens(raw_colors: dict[str, Any], threshold: float) -> dict[str, Any]:
    text_cl = cluster_colors(raw_colors.get("text", {}), threshold, 12)
    bg_cl = cluster_colors(raw_colors.get("background", {}), threshold, 12)
    border_cl = cluster_colors(raw_colors.get("border", {}), threshold, 8)
    combined: dict[str, int] = {}
    for role in ("text", "background", "border"):
        for value, count in raw_colors.get(role, {}).items():
            combined[value] = combined.get(value, 0) + count
    palette = cluster_colors(combined, threshold, 24)

    out: dict[str, Any] = {}
    for i, cl in enumerate(palette, 1):
        token = _color_token(cl)
        token["$description"] = f"~{cl['count']}x · h{cl['hue']} s{cl['sat']} l{cl['light']}"
        out[f"palette-{i}"] = token
    if bg_cl:
        out["background"] = {"primary": _color_token(bg_cl[0])}
        if len(bg_cl) > 1:
            out["background"]["secondary"] = _color_token(bg_cl[1])
    if text_cl:
        out["text"] = {"primary": _color_token(text_cl[0])}
        if len(text_cl) > 1:
            out["text"]["secondary"] = _color_token(text_cl[1])
    if border_cl:
        out["border"] = {"default": _color_token(border_cl[0])}
    for cl in palette:  # brand = most saturated, mid-lightness, frequent color
        if cl["sat"] > 0.25 and 0.18 < cl["light"] < 0.82:
            out["brand"] = _color_token(cl)
            break
    return out


def _type_entries(typography: dict[str, Any]) -> list[dict[str, Any]]:
    entries = []
    for key, info in typography.items():
        parts = key.split(" | ")
        if len(parts) < 5:
            continue
        fam, size, weight, lh, ls = parts[:5]
        dim = _parse_dim(size)
        if not dim:
            continue
        entries.append({
            "family": _first_family(fam), "size": dim[0], "size_raw": size,
            "weight": weight, "lh": lh, "ls": ls,
            "count": info.get("count", 0) if isinstance(info, dict) else 0,
            "heading": isinstance(info, dict) and info.get("heading"),
        })
    return entries


def _font_size_scale(entries: list[dict[str, Any]]) -> dict[str, Any]:
    size_counts: dict[int, int] = {}
    for e in entries:
        size_counts[round(e["size"])] = size_counts.get(round(e["size"]), 0) + e["count"]
    if not size_counts:
        return {}
    top = sorted(size_counts.items(), key=lambda kv: kv[1], reverse=True)[:9]
    sizes = sorted(v for v, _ in top)
    base = max(size_counts, key=size_counts.get)
    bi = min(range(len(sizes)), key=lambda i: abs(sizes[i] - base))
    below, above = ["sm", "xs", "2xs", "3xs"], ["lg", "xl", "2xl", "3xl", "4xl", "5xl"]
    out = {"base": _dim_token(sizes[bi])}
    for j, i in enumerate(range(bi - 1, -1, -1)):
        out[below[j] if j < len(below) else f"{j + 1}xs"] = _dim_token(sizes[i])
    for j, i in enumerate(range(bi + 1, len(sizes))):
        out[above[j] if j < len(above) else f"{j + 1}xl"] = _dim_token(sizes[i])
    return out


def _line_height(lh: str, size: float) -> float:
    d = _parse_dim(lh)
    if d and size:
        return round(d[0] / size, 2)
    return 1.2


def _typography_styles(entries: list[dict[str, Any]]) -> dict[str, Any]:
    by_size: dict[int, dict[str, Any]] = {}
    for e in entries:
        k = round(e["size"])
        if k not in by_size or e["count"] > by_size[k]["count"]:
            by_size[k] = e
    reps = sorted(by_size.values(), key=lambda e: e["count"], reverse=True)[:6]
    reps.sort(key=lambda e: e["size"], reverse=True)
    labels = ["display", "heading-1", "heading-2", "heading-3", "body", "caption"]
    out = {}
    for i, e in enumerate(reps):
        name = labels[i] if i < len(labels) else f"style-{i + 1}"
        ls = {"value": 0, "unit": "px"} if e["ls"] in ("normal", "") else _dim_value(e["ls"])
        out[name] = {"$type": "typography", "$value": {
            "fontFamily": [e["family"]] if e["family"] else [],
            "fontSize": _dim_value(e["size_raw"]),
            "fontWeight": _int_weight(e["weight"]) or 400,
            "lineHeight": _line_height(e["lh"], e["size"]),
            "letterSpacing": ls,
        }}
    return out


def _scale_tokens(freq: dict[str, int], prefix: str, top: int) -> dict[str, Any]:
    vals: dict[float, int] = {}
    for value, count in freq.items():
        d = _parse_dim(value)
        if not d or d[1] != "px":
            continue
        vals[round(d[0], 1)] = vals.get(round(d[0], 1), 0) + count
    chosen = sorted(vals.items(), key=lambda kv: kv[1], reverse=True)[:top]
    ordered = sorted(v for v, _ in chosen)
    return {f"{prefix}-{i + 1}": _dim_token(v) for i, v in enumerate(ordered)}


def _radius_tokens(freq: dict[str, int]) -> dict[str, Any]:
    agg: dict[float, int] = {}
    has_full = False
    for value, count in freq.items():
        d = _parse_dim(value)
        if not d:
            continue
        if (d[1] == "%" and d[0] >= 50) or (d[1] == "px" and d[0] >= 900):
            has_full = True
            continue
        if d[1] == "px":
            agg[round(d[0], 1)] = agg.get(round(d[0], 1), 0) + count
    top = sorted(agg.items(), key=lambda kv: kv[1], reverse=True)[:6]
    ordered = sorted(v for v, _ in top)
    names = ["xs", "sm", "md", "lg", "xl", "2xl"]
    out = {f"radius-{names[i] if i < len(names) else i}": _dim_token(v) for i, v in enumerate(ordered)}
    if has_full:
        out["radius-full"] = {"$type": "dimension", "$value": {"value": 9999, "unit": "px"}}
    return out


def _split_top_commas(s: str) -> list[str]:
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def _parse_shadow_layer(layer: str) -> dict[str, Any]:
    inset = "inset" in layer
    layer = layer.replace("inset", "").strip()
    color = None
    cm = re.search(r"(rgba?\([^)]*\)|#[0-9a-fA-F]{3,8})", layer)
    if cm:
        color = cm.group(1)
        layer = layer.replace(color, "").strip()
    nums = re.findall(r"-?\d+(?:\.\d+)?px", layer)

    def dim(i: int) -> dict[str, Any]:
        return {"value": float(nums[i][:-2]), "unit": "px"} if i < len(nums) else {"value": 0, "unit": "px"}

    return {"offsetX": dim(0), "offsetY": dim(1), "blur": dim(2), "spread": dim(3),
            "color": color or "rgba(0,0,0,0.1)", "inset": inset}


def _shadow_tokens(freq: dict[str, int]) -> dict[str, Any]:
    top = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:6]
    out = {}
    for i, (raw, _count) in enumerate(top, 1):
        layers = [_parse_shadow_layer(l) for l in _split_top_commas(raw)]
        out[f"elevation-{i}"] = {
            "$type": "shadow",
            "$value": layers if len(layers) > 1 else layers[0],
            "$extensions": {"design-extractor": {"css": raw}},
        }
    return out


def _zindex_tokens(freq: dict[str, int]) -> dict[str, Any]:
    top = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:9]
    vals = sorted({int(float(v)) for v, _ in top if _is_number(v)})
    names = ["base", "raised", "dropdown", "sticky", "overlay", "modal", "popover", "toast", "max"]
    return {(names[i] if i < len(names) else f"z-{i}"): {"$type": "number", "$value": v}
            for i, v in enumerate(vals)}


def _breakpoint_tokens(freq: dict[str, int]) -> dict[str, Any]:
    # Frequency-rank true layout breakpoints; em->px; drop noise & container-query px.
    agg: dict[int, int] = {}
    for value, count in freq.items():
        d = _parse_dim(value)
        if not d:
            continue
        px = d[0] * (16 if d[1] in ("em", "rem") else 1)
        if px < 320 or px > 1920:
            continue
        key = next((k for k in agg if abs(k - px) <= 2), round(px))
        agg[key] = agg.get(key, 0) + count
    ordered = sorted((k for k, _ in sorted(agg.items(), key=lambda kv: kv[1], reverse=True)[:6]))
    names = ["sm", "md", "lg", "xl", "2xl", "3xl"]
    return {f"breakpoint-{names[i] if i < len(names) else i}":
            {"$type": "dimension", "$value": {"value": k, "unit": "px"}}
            for i, k in enumerate(ordered)}


def _to_ms(value: str) -> float | None:
    value = value.strip()
    try:
        if value.endswith("ms"):
            return float(value[:-2])
        if value.endswith("s"):
            return float(value[:-1]) * 1000
    except ValueError:
        return None
    return None


def _duration_tokens(freq: dict[str, int]) -> dict[str, Any]:
    vals: dict[int, int] = {}
    for value, count in freq.items():
        ms = _to_ms(value)
        if ms is None:
            continue
        vals[round(ms)] = vals.get(round(ms), 0) + count
    top = sorted(vals.items(), key=lambda kv: kv[1], reverse=True)[:6]
    ordered = sorted(v for v, _ in top)
    names = ["instant", "fast", "normal", "slow", "slower", "slowest"]
    return {(names[i] if i < len(names) else f"duration-{i}"):
            {"$type": "duration", "$value": {"value": v, "unit": "ms"}}
            for i, v in enumerate(ordered)}


def _easing_tokens(freq: dict[str, int]) -> dict[str, Any]:
    top = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:6]
    out, i = {}, 1
    for value, _count in top:
        value = value.strip()
        arr = None
        m = re.match(r"cubic-bezier\(([^)]+)\)", value)
        if m:
            try:
                arr = [float(x) for x in m.group(1).split(",")]
            except ValueError:
                arr = None
        elif value in _NAMED_EASING:
            arr = _NAMED_EASING[value]
        if arr and len(arr) == 4:
            out[f"easing-{i}"] = {"$type": "cubicBezier", "$value": arr, "$description": value}
            i += 1
    return out


def _is_number(value: str) -> bool:
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False


# --- public API -------------------------------------------------------------
def build(raw: dict[str, Any], fonts_info: dict[str, Any] | None = None,
          color_threshold: float = 2.3) -> dict[str, Any]:
    entries = _type_entries(raw.get("typography", {}))
    weights = sorted({w for e in entries if (w := _int_weight(e["weight"]))})

    font_family: dict[str, Any] = {}
    if fonts_info:
        if fonts_info.get("primary_heading"):
            font_family["heading"] = {"$type": "fontFamily", "$value": [fonts_info["primary_heading"]]}
        if fonts_info.get("primary_body"):
            font_family["body"] = {"$type": "fontFamily", "$value": [fonts_info["primary_body"]]}

    tokens = {
        "color": _color_tokens(raw.get("colors", {}), color_threshold),
        "fontFamily": font_family,
        "fontSize": _font_size_scale(entries),
        "fontWeight": {f"weight-{w}": {"$type": "fontWeight", "$value": w} for w in weights},
        "typography": _typography_styles(entries),
        "spacing": _scale_tokens(raw.get("spacing", {}), "space", 12),
        "radius": _radius_tokens(raw.get("radii", {})),
        "shadow": _shadow_tokens(raw.get("shadows", {})),
        "zIndex": _zindex_tokens(raw.get("zIndex", {})),
        "breakpoint": _breakpoint_tokens(raw.get("breakpoints", {})),
        "duration": _duration_tokens(raw.get("motion", {}).get("durations", {})),
        "easing": _easing_tokens(raw.get("motion", {}).get("timings", {})),
    }
    meta = {
        "url": raw.get("url"),
        "title": raw.get("title"),
        "elements_scanned": raw.get("elementsScanned"),
        "stylesheets_captured": raw.get("stylesheetsCaptured"),
        "source_variables": raw.get("customProps", {}),
        "keyframes": raw.get("keyframes", []),
    }
    return {"tokens": tokens, "meta": meta}
