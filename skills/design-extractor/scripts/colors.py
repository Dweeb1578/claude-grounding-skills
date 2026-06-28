"""Color parsing + perceptual clustering (CIELAB / CIEDE2000), pure-python.

Computed styles yield hundreds of near-identical colors. Clustering in a
perceptually-uniform space (Lab) with the CIEDE2000 distance collapses
imperceptible duplicates (deltaE < ~2.3) into the handful of colors that are
actually the design's palette.
"""
from __future__ import annotations

import math
import re
from typing import Any

_RGB_RE = re.compile(r"rgba?\(([^)]+)\)", re.IGNORECASE)
_HEX_RE = re.compile(r"#([0-9a-fA-F]{3,8})$")


def parse_color(value: str) -> tuple[float, float, float, float] | None:
    """Parse a CSS color into (r, g, b, a) with r/g/b in 0-255, a in 0-1."""
    if not value:
        return None
    s = value.strip().lower()
    m = _RGB_RE.match(s)
    if m:
        parts = [p for p in re.split(r"[,\s/]+", m.group(1).strip()) if p]
        try:
            r, g, b = float(parts[0]), float(parts[1]), float(parts[2])
            a = float(parts[3]) if len(parts) > 3 else 1.0
        except (ValueError, IndexError):
            return None
        return (r, g, b, a)
    m = _HEX_RE.match(s)
    if m:
        h = m.group(1)
        if len(h) == 3:
            r, g, b = (int(c * 2, 16) for c in h)
            return (r, g, b, 1.0)
        if len(h) in (6, 8):
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
            return (r, g, b, a)
    return None


def to_hex(r: float, g: float, b: float) -> str:
    return "#%02x%02x%02x" % (round(r), round(g), round(b))


def _srgb_to_linear(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_to_lab(r: float, g: float, b: float) -> tuple[float, float, float]:
    rl, gl, bl = _srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b)
    # linear sRGB -> XYZ (D65)
    x = rl * 0.4124 + gl * 0.3576 + bl * 0.1805
    y = rl * 0.2126 + gl * 0.7152 + bl * 0.0722
    z = rl * 0.0193 + gl * 0.1192 + bl * 0.9505
    # normalise by D65 white
    x, y, z = x / 0.95047, y / 1.0, z / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else (7.787 * t + 16 / 116)

    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def ciede2000(lab1: tuple[float, float, float], lab2: tuple[float, float, float]) -> float:
    l1, a1, b1 = lab1
    l2, a2, b2 = lab2
    avg_lp = (l1 + l2) / 2
    c1 = math.hypot(a1, b1)
    c2 = math.hypot(a2, b2)
    avg_c = (c1 + c2) / 2
    g = 0.5 * (1 - math.sqrt(avg_c**7 / (avg_c**7 + 25**7))) if avg_c else 0.0
    a1p, a2p = a1 * (1 + g), a2 * (1 + g)
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    avg_cp = (c1p + c2p) / 2

    def hp(ap: float, bp: float) -> float:
        if ap == 0 and bp == 0:
            return 0.0
        ang = math.degrees(math.atan2(bp, ap))
        return ang + 360 if ang < 0 else ang

    h1p, h2p = hp(a1p, b1), hp(a2p, b2)

    dlp = l2 - l1
    dcp = c2p - c1p
    if c1p * c2p == 0:
        dhp = 0.0
    elif abs(h2p - h1p) <= 180:
        dhp = h2p - h1p
    elif h2p - h1p > 180:
        dhp = h2p - h1p - 360
    else:
        dhp = h2p - h1p + 360
    dHp = 2 * math.sqrt(c1p * c2p) * math.sin(math.radians(dhp) / 2)

    if c1p * c2p == 0:
        avg_hp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        avg_hp = (h1p + h2p) / 2
    elif h1p + h2p < 360:
        avg_hp = (h1p + h2p + 360) / 2
    else:
        avg_hp = (h1p + h2p - 360) / 2

    t = (1 - 0.17 * math.cos(math.radians(avg_hp - 30))
         + 0.24 * math.cos(math.radians(2 * avg_hp))
         + 0.32 * math.cos(math.radians(3 * avg_hp + 6))
         - 0.20 * math.cos(math.radians(4 * avg_hp - 63)))
    sl = 1 + (0.015 * (avg_lp - 50) ** 2) / math.sqrt(20 + (avg_lp - 50) ** 2)
    sc = 1 + 0.045 * avg_cp
    sh = 1 + 0.015 * avg_cp * t
    dtheta = 30 * math.exp(-(((avg_hp - 275) / 25) ** 2))
    rc = 2 * math.sqrt(avg_cp**7 / (avg_cp**7 + 25**7)) if avg_cp else 0.0
    rt = -rc * math.sin(math.radians(2 * dtheta))
    return math.sqrt(
        (dlp / sl) ** 2 + (dcp / sc) ** 2 + (dHp / sh) ** 2 + rt * (dcp / sc) * (dHp / sh)
    )


def rgb_to_hsl(r: float, g: float, b: float) -> tuple[float, float, float]:
    r, g, b = r / 255, g / 255, b / 255
    mx, mn = max(r, g, b), min(r, g, b)
    l = (mx + mn) / 2
    if mx == mn:
        return (0.0, 0.0, l)
    d = mx - mn
    s = d / (2 - mx - mn) if l > 0.5 else d / (mx + mn)
    if mx == r:
        h = (g - b) / d + (6 if g < b else 0)
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return (h * 60, s, l)


def cluster_colors(
    freq: dict[str, int], threshold: float = 2.3, max_colors: int = 24
) -> list[dict[str, Any]]:
    """Greedy frequency-weighted clustering. Returns clusters sorted by count."""
    items = []
    for value, count in freq.items():
        parsed = parse_color(value)
        if not parsed:
            continue
        r, g, b, a = parsed
        if a == 0:
            continue
        items.append((rgb_to_lab(r, g, b), (r, g, b), count))
    items.sort(key=lambda t: t[2], reverse=True)

    clusters: list[dict[str, Any]] = []
    for lab, rgb, count in items:
        for cl in clusters:
            if ciede2000(lab, cl["lab"]) < threshold:
                cl["count"] += count
                break
        else:
            h, s, light = rgb_to_hsl(*rgb)
            clusters.append(
                {"lab": lab, "rgb": rgb, "count": count, "hex": to_hex(*rgb),
                 "hue": round(h), "sat": round(s, 3), "light": round(light, 3)}
            )
    clusters.sort(key=lambda c: c["count"], reverse=True)
    for cl in clusters:
        cl.pop("lab", None)
    return clusters[:max_colors]
