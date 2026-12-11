#!/usr/bin/env python3
"""Render the reneget profile poster.

One SVG per language and width holds the whole profile: header band,
intro, spec sheet and statistics. The README embeds that single poster, so the
page is one canvas instead of a stack of block images.

Statistics are read from ``assets/stats.json``, written by
``tools/gen_stats.py``; when the file is missing the script fails instead of
inventing numbers.

Run from the repository root:  python3 tools/gen_assets.py
Pure standard library, deterministic: same inputs, byte-identical output.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from dots import (
    MONO,
    THEME,
    dot_grid,
    dots,
    mono_line,
    svg_open,
    text_width,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
STATS = ASSETS / "stats.json"

SANS = '-apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'

ACTIVE_LANGS: tuple[str, ...] = ("en", "ru")

WRITTEN: list[tuple[str, int]] = []

# Helvetica advance widths per 1000 units, close enough for the sans stack and
# used only to wrap paragraphs. Unknown characters fall back to 600.
WIDTHS = {
    "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556,
    "h": 556, "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "n": 556,
    "o": 556, "p": 556, "q": 556, "r": 333, "s": 500, "t": 278, "u": 556,
    "v": 500, "w": 722, "x": 500, "y": 500, "z": 500,
    "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778,
    "H": 722, "I": 278, "J": 500, "K": 667, "L": 556, "M": 833, "N": 722,
    "O": 778, "P": 667, "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722,
    "V": 667, "W": 944, "X": 667, "Y": 667, "Z": 611,
    "0": 556, "1": 556, "2": 556, "3": 556, "4": 556, "5": 556, "6": 556,
    "7": 556, "8": 556, "9": 556,
    " ": 278, ".": 278, ",": 278, ":": 278, ";": 278, "-": 333, "–": 556,
    "—": 1000, "/": 278, "(": 333, ")": 333, "«": 556, "»": 556, "·": 278,
    "%": 889, "+": 584, "&": 667, "@": 1015, "_": 556, "!": 278, "?": 556,
    "=": 584, "'": 191, '"': 355, "#": 556,
}

COPY = {
    "en": {
        "intro": (
            "Security-minded backend developer.",
            "I build CTF challenges and tools, and the infrastructure that keeps events fun.",
        ),
        "rows": [
            ("ROLE", "Security-minded backend developer"),
            ("FOCUS", "CTF infrastructure · Python services · traffic analysis"),
            ("STACK", "Python · Go · PostgreSQL · Docker · Linux"),
            ("NOW", "CTF tooling, packet-level analysis, protocol internals"),
            ("BASE", "Tomsk · TUSUR"),
        ],
        "alt": ("reneget — security-minded backend developer: role, focus, stack "
                "and profile statistics"),
    },
    "ru": {
        "intro": (
            "Backend-разработчик с уклоном в безопасность.",
            "Делаю CTF-задания и инструменты, а также инфраструктуру, без которой "
            "ивенты не бывают весёлыми.",
        ),
        "rows": [
            ("ROLE", "Backend-разработчик с фокусом на безопасность"),
            ("FOCUS", "CTF-инфраструктура · Python-сервисы · анализ трафика"),
            ("STACK", "Python · Go · PostgreSQL · Docker · Linux"),
            ("NOW", "Инструменты для CTF, разбор трафика на уровне пакетов, "
                    "внутренности протоколов"),
            ("BASE", "Томск · ТУСУР"),
        ],
        "alt": ("reneget — backend-разработчик с фокусом на безопасность: роль, "
                "фокус, стек и статистика профиля"),
    },
}

SECTION = ("01", "STATS", "UPDATED DAILY")


def emit(path: Path, markup: str) -> None:
    data = markup + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")
    WRITTEN.append((str(path.relative_to(ROOT)), len(data.encode("utf-8"))))


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def sans_width(text: str, size: float, bold: bool = False) -> float:
    units = sum(WIDTHS.get(ch, 600) for ch in text)
    width = units * size / 1000.0
    return width * 1.035 if bold else width


def wrap(runs: list[tuple[str, bool]], max_w: float,
         size: float) -> list[list[tuple[str, bool]]]:
    """Greedy word wrap over styled runs; returns lines of runs."""
    words: list[tuple[str, bool]] = []
    for text, bold in runs:
        for word in text.split(" "):
            if word:
                words.append((word, bold))
    space = sans_width(" ", size)
    lines: list[list[tuple[str, bool]]] = []
    cur: list[tuple[str, bool]] = []
    cur_w = 0.0
    for word, bold in words:
        width = sans_width(word, size, bold)
        if cur and cur_w + space + width > max_w:
            lines.append(cur)
            cur, cur_w = [(word, bold)], width
        else:
            if cur:
                cur.append((" ", False))
                cur_w += space
            cur.append((word, bold))
            cur_w += width
    if cur:
        lines.append(cur)
    return lines


def text_line(x: float, y: float, runs: list[tuple[str, bool]], size: float,
              color: str) -> str:
    spans = []
    for text, bold in runs:
        weight = ' font-weight="600"' if bold else ""
        spans.append(f"<tspan{weight}>{esc(text)}</tspan>")
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-family=\'{SANS}\' '
            f'font-size="{size}" fill="{color}">{"".join(spans)}</text>')


def para(x: float, y: float, runs: list[tuple[str, bool]], size: float,
         line_h: float, color: str, max_w: float) -> tuple[list[str], float]:
    lines = wrap(runs, max_w, size)
    parts = [text_line(x, y + i * line_h, line, size, color)
             for i, line in enumerate(lines)]
    return parts, y + (len(lines) - 1) * line_h


def hairline(x1: float, y: float, x2: float, t: dict) -> str:
    return (f'<line x1="{x1:.0f}" y1="{y:.0f}" x2="{x2:.0f}" y2="{y:.0f}" '
            f'stroke="{t["hair"]}"/>')


def load_stats() -> dict:
    """Read assets/stats.json; never invent numbers."""
    if not STATS.exists():
        print(f"error: {STATS.relative_to(ROOT)} is missing; "
              "run tools/gen_stats.py first", file=sys.stderr)
        raise SystemExit(1)
    try:
        data = json.loads(STATS.read_text(encoding="utf-8"))
        stats = {
            "repos": int(data["repos"]),
            "stars": int(data["stars"]),
            "commits": int(data["commits"]),
            "followers": int(data["followers"]),
            "pull_requests": int(data["pull_requests"]),
            "issues": int(data["issues"]),
            "since": int(data["since"]),
            "languages": [(str(name), int(count)) for name, count in data["languages"]],
        }
    except (ValueError, KeyError, TypeError) as exc:
        print(f"error: {STATS.name} is invalid: {exc}", file=sys.stderr)
        raise SystemExit(1)
    if not stats["languages"]:
        print(f"error: {STATS.name} has no languages", file=sys.stderr)
        raise SystemExit(1)
    return stats


def header(width: int, t: dict, mobile: bool) -> tuple[list[str], int]:
    """Header band: wordmark, red full stop, right block, hairline, glyph strip."""
    margin = 40 if mobile else 96
    parts: list[str] = []
    if mobile:
        cell = 12.0
        x = float(margin)
        y = 44.0
        tw = text_width("RENEGET", cell)
        parts.append("<g>" + "".join(dots("RENEGET", x, y, cell, t["fg"])) + "</g>")
        parts.append(
            f'<circle cx="{x + tw + cell:.1f}" cy="{y + 6.5 * cell:.1f}" '
            f'r="{cell * 0.5:.1f}" fill="{t["accent"]}"/>'
        )
        parts.append(mono_line(width - margin, 182, "PROFILE / 2026", 13, t["muted"], 3,
                               "end", 0.7))
        parts.append(mono_line(width - margin, 206, "TOMSK · TUSUR", 13, t["fg"], 3,
                               "end", 0.9))
        parts.append(hairline(margin, 236, width - margin, t))
        sx, cy, pitch, n = float(margin), 266.0, 24.0, 24
        strip = []
        for i in range(n):
            r = 4.0 if i % 4 == 0 else 2.4
            color = t["accent"] if i == 5 else t["fg"]
            op = 1.0 if i in (5, 15) else 0.35
            strip.append(f'<circle cx="{sx:.0f}" cy="{cy}" r="{r}" fill="{color}" '
                         f'opacity="{op}"/>')
            sx += pitch
        parts.append("<g>" + "".join(strip) + "</g>")
        return parts, 300

    cell = 22.0
    x = 96.0
    h = 400
    y = (h - 7 * cell) / 2 - 18
    tw = text_width("RENEGET", cell)
    parts.append("<g>" + "".join(dots("RENEGET", x, y, cell, t["fg"])) + "</g>")
    parts.append(
        f'<circle cx="{x + tw + cell:.1f}" cy="{y + 6.5 * cell:.1f}" '
        f'r="{cell * 0.5:.1f}" fill="{t["accent"]}"/>'
    )
    cy = y + 7 * cell / 2
    parts.append(mono_line(width - 96, cy - 6, "PROFILE / 2026", 15, t["muted"], 4,
                           "end", 0.7))
    parts.append(mono_line(width - 96, cy + 20, "TOMSK · TUSUR", 15, t["fg"], 4,
                           "end", 0.9))
    parts.append(hairline(96, 310, width - 96, t))
    sx = 96.0
    strip = []
    for i in range(38):
        r = 5.2 if i % 4 == 0 else 3.0
        color = t["accent"] if i == 9 else t["fg"]
        op = 1.0 if i in (9, 25) else 0.35
        strip.append(f'<circle cx="{sx}" cy="342" r="{r}" fill="{color}" '
                     f'opacity="{op}"/>')
        sx += 34
    parts.append("<g>" + "".join(strip) + "</g>")
    return parts, h


def spec_block(width: int, margin: int, y: float, rows: list[tuple[str, str]],
               t: dict, mobile: bool) -> tuple[list[str], float]:
    parts = [hairline(margin, y, width - margin, t)]
    label_x = float(margin)
    value_x = float(margin + (120 if mobile else 304))
    max_w = width - margin - value_x
    lsize = 13 if mobile else 15
    base_off = 30 if mobile else 34
    line_h = 32 if mobile else 36
    for label, value in rows:
        lines = wrap([(value, False)], max_w, 26)
        row_h = max(56 if mobile else 68, base_off - 6 + len(lines) * line_h)
        parts.append(mono_line(label_x, y + base_off, label, lsize, t["muted"], 3,
                               "start", 0.8))
        for i, line in enumerate(lines):
            parts.append(text_line(value_x, y + base_off + i * line_h, line, 26,
                                   t["fg"]))
        y += row_h
        parts.append(hairline(margin, y, width - margin, t))
    return parts, y


def section_band(width: int, margin: int, y: float, index: str, title: str,
                 label: str, t: dict, mobile: bool) -> tuple[list[str], float]:
    h = 140
    parts = [hairline(0, y, width, t)]
    if mobile:
        parts.append("<g>" + "".join(dots(index, margin, y + 58, 3.5, t["accent"])) + "</g>")
        parts.append("<g>" + "".join(
            dots(title, margin + 56, y + 52, 6, t["fg"])) + "</g>")
        parts.append(mono_line(width - margin, y + 34, label, 11, t["muted"], 3,
                               "end", 0.7))
    else:
        title_cell, idx_cell = 9, 5
        ttop = y + (h - 7 * title_cell) / 2
        itop = y + (h - 7 * idx_cell) / 2
        parts.append("<g>" + "".join(dots(index, margin, itop, idx_cell, t["accent"])) + "</g>")
        parts.append("<g>" + "".join(
            dots(title, margin + 84, ttop, title_cell, t["fg"])) + "</g>")
        parts.append(mono_line(width - margin, y + h / 2 + 4, label, 12, t["muted"], 3,
                               "end", 0.7))
    return parts, y + h


def dot_text(text: str, x: float, y: float, cell: float, color: str) -> str:
    return "<g>" + "".join(dots(text, x, y, cell, color)) + "</g>"


def metrics_desktop(width: int, y: float, stats: dict,
                    t: dict) -> tuple[list[str], float]:
    """Four dot-matrix metric groups on an equal four-column grid."""
    pitch = 352.0
    groups = (
        (str(stats["followers"]), "FOLLOWERS", 96.0),
        (str(stats["pull_requests"]), "PULL REQUESTS", 96.0 + pitch),
        (str(stats["issues"]), "ISSUES", 96.0 + 2 * pitch),
        (str(stats["since"]), "ACTIVE SINCE", 96.0 + 3 * pitch),
    )
    value_cell, label_cell = 7.0, 3.5
    value_h = 7 * value_cell
    label_h = 7 * label_cell
    right = float(width) - 96
    parts: list[str] = []
    for i, (value, label, x) in enumerate(groups):
        # A label may never reach the next column, and the last one must stay
        # inside the card margin; failing here is better than a ragged row.
        label_w = text_width(label, label_cell)
        assert x + label_w <= right, label
        if i + 1 < len(groups):
            assert groups[i + 1][2] - (x + label_w) >= 24, label
        parts.append(dot_text(value, x, y, value_cell, t["fg"]))
        parts.append(dot_text(label, x, y + value_h + 10, label_cell, t["muted"]))
    cy = y + value_h / 2
    for i in range(len(groups) - 1):
        _, label, x = groups[i]
        end = x + text_width(label, label_cell)
        nxt = groups[i + 1][2]
        parts.append(
            f'<circle cx="{(end + nxt) / 2:.1f}" cy="{cy:.1f}" r="4" '
            f'fill="{t["accent"]}"/>'
        )
    return parts, y + value_h + 10 + label_h


def metrics_mobile(width: int, y: float, stats: dict,
                   t: dict) -> tuple[list[str], float]:
    """The same four groups as a two-by-two grid, every label on one line."""
    value_cell, label_cell = 10.0, 3.2
    value_h = 7 * value_cell
    label_h = 7 * label_cell
    row_gap = 60.0
    rows = (
        ((str(stats["followers"]), "FOLLOWERS", 40.0),
         (str(stats["pull_requests"]), "PULL REQUESTS", 360.0)),
        ((str(stats["issues"]), "ISSUES", 40.0),
         (str(stats["since"]), "ACTIVE SINCE", 360.0)),
    )
    parts: list[str] = []
    top = y
    for row in rows:
        for value, label, x in row:
            assert x + text_width(label, label_cell) <= width - 8, label
            parts.append(dot_text(value, x, top, value_cell, t["fg"]))
            parts.append(dot_text(label, x, top + value_h + 10, label_cell,
                                  t["muted"]))
        top += value_h + 10 + label_h + row_gap
    return parts, top - row_gap


def stats_block(width: int, margin: int, y: float, stats: dict, t: dict,
                mobile: bool) -> tuple[list[str], float]:
    total = stats["repos"]
    parts: list[str] = []

    if mobile:
        columns = [(stats["repos"], "PUBLIC REPOS", 40),
                   (stats["stars"], "STARS", 227),
                   (stats["commits"], "COMMITS / 12 MO", 413)]
        for value, label, x in columns:
            parts.append("<g>" + "".join(dots(str(value), x, y, 10, t["fg"])) + "</g>")
            parts.append(mono_line(x, y + 100, label, 15, t["muted"], 3, "start", 0.7))
        block, y = metrics_mobile(width, y + 140, stats, t)
        parts += block
        y += 44
        parts.append(mono_line(margin, y, "LANGUAGES · BY PRIMARY LANGUAGE", 16,
                               t["muted"], 3, "start", 0.65))
        y += 46
        step = 92
        for i, (name, count) in enumerate(stats["languages"]):
            row = y + i * step
            pct = round(count / total * 100) if total else 0
            parts.append(mono_line(margin, row, name.upper(), 18, t["fg"], 3,
                                   "start", 0.9))
            parts.append(mono_line(width - margin, row, f"{pct}%", 18, t["fg"], 3,
                                   "end", 0.9))
            parts += bar(margin, width - margin, row + 24, count, total, t,
                         pitch=(width - 2 * margin) / 28)
        return parts, y + (len(stats["languages"]) - 1) * step + 24 + 8

    columns = [(stats["repos"], "PUBLIC REPOS", 96),
               (stats["stars"], "STARS", 460),
               (stats["commits"], "COMMITS / 12 MO", 824)]
    for value, label, x in columns:
        parts.append("<g>" + "".join(dots(str(value), x, y, 13, t["fg"])) + "</g>")
        parts.append(mono_line(x, y + 119, label, 12, t["muted"], 3, "start", 0.7))

    x0, x1 = 1152.0, float(width - margin)
    parts.append(mono_line(x0, y + 12, "LANGUAGES / BY PRIMARY LANGUAGE", 14,
                           t["muted"], 3, "start", 0.65))
    for i, (name, count) in enumerate(stats["languages"]):
        row = y + 60 + i * 62
        pct = round(count / total * 100) if total else 0
        parts.append(mono_line(x0, row, name.upper(), 14, t["fg"], 3, "start", 0.9))
        parts.append(mono_line(x1, row, f"{pct}%", 14, t["fg"], 3, "end", 0.9))
        parts += bar(x0, x1, row + 22, count, total, t, pitch=(x1 - x0) / 28)
    block, end = metrics_desktop(width, y + 230, stats, t)
    parts += block
    return parts, end


def bar(x0: float, x1: float, y: float, count: int, total: int, t: dict,
        pitch: float) -> list[str]:
    slots = 28
    filled = round(count / total * slots) if total else 0
    r = pitch * 0.24
    out = []
    for j in range(slots):
        color = t["accent"] if j < filled else t["hair"]
        out.append(f'<circle cx="{x0 + pitch * (j + 0.5):.1f}" cy="{y:.1f}" '
                   f'r="{r:.2f}" fill="{color}" opacity="1"/>')
    return out


def bottom(width: int, margin: int, y: float, t: dict,
           mobile: bool) -> tuple[list[str], int]:
    parts = [hairline(margin, y, width - margin, t)]
    pitch = 24.0 if mobile else 40.0
    n = 24
    total = (n - 1) * pitch
    sx = (width - total) / 2
    cy = y + 34
    strip = []
    for i in range(n):
        r = 4.0 if mobile else 5.2
        if i % 4 != 0:
            r = 2.4 if mobile else 3.0
        color = t["accent"] if i == 5 else t["fg"]
        op = 1.0 if i in (5, 15) else 0.35
        strip.append(f'<circle cx="{sx:.0f}" cy="{cy:.0f}" r="{r}" fill="{color}" '
                     f'opacity="{op}"/>')
        sx += pitch
    parts.append("<g>" + "".join(strip) + "</g>")
    return parts, int(round(cy + 6 + 48))


def poster(lang: str, width: int, stats: dict) -> str:
    t = THEME
    copy = COPY[lang]
    mobile = width < 900
    margin = 40 if mobile else 96
    parts: list[str] = []

    head, y = header(width, t, mobile)
    parts += head

    # Intro: lead line in primary, explanation in muted.
    y += 44 if mobile else 56
    line_h = 34 if mobile else 38
    lead = wrap([(copy["intro"][0], True)], width - 2 * margin, 26)
    for i, line in enumerate(lead):
        parts.append(text_line(margin, y + i * line_h, line, 26, t["fg"]))
    y += (len(lead) - 1) * line_h
    block, last = para(margin, y + line_h, [(copy["intro"][1], False)], 26, line_h,
                       t["muted"], width - 2 * margin)
    parts += block
    y = last

    # Spec sheet.
    y += 38 if mobile else 52
    block, y = spec_block(width, margin, y, copy["rows"], t, mobile)
    parts += block

    # 01 STATS.
    y += 48 if mobile else 64
    block, y = section_band(width, margin, y, SECTION[0], SECTION[1], SECTION[2],
                            t, mobile)
    parts += block
    y += 36 if mobile else 48
    block, y = stats_block(width, margin, y, stats, t, mobile)
    parts += block

    # Bottom hairline, glyph strip, padding.
    y += 48 if mobile else 58
    block, height = bottom(width, margin, y, t, mobile)
    parts += block

    # Rounded card: everything paints inside the clip, the edge stays
    # transparent so the page background shows through, then two neutral
    # strokes (outer muted, inner hairline) draw the border.
    radius = 20 if mobile else 28
    inner = radius - 6
    head_parts = [
        svg_open(width, height, copy["alt"]),
        f'<defs><clipPath id="card"><rect x="0" y="0" width="{width}" '
        f'height="{height}" rx="{radius}" ry="{radius}"/></clipPath></defs>',
        '<g clip-path="url(#card)">',
        f'<rect width="{width}" height="{height}" fill="{t["bg"]}"/>',
        "<g>" + "".join(dot_grid(width, height, t["fg"])) + "</g>",
    ]
    tail_parts = [
        "</g>",
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" '
        f'rx="{radius - 1}" ry="{radius - 1}" fill="none" stroke="{t["muted"]}" '
        f'stroke-width="2" opacity="0.45"/>',
        f'<rect x="6" y="6" width="{width - 12}" height="{height - 12}" '
        f'rx="{inner}" ry="{inner}" fill="none" stroke="{t["hair"]}" '
        f'stroke-width="1"/>',
        "</svg>",
    ]
    return "".join(head_parts + parts + tail_parts)


def render_all(stats: dict | None = None,
               langs: tuple[str, ...] = ACTIVE_LANGS) -> None:
    WRITTEN.clear()
    if stats is None:
        stats = load_stats()
    for lang in langs:
        emit(ASSETS / f"poster-{lang}.svg", poster(lang, 1600, stats))
        emit(ASSETS / f"poster-mobile-{lang}.svg", poster(lang, 640, stats))


def main() -> int:
    render_all()
    for path, size in WRITTEN:
        print(f"wrote {path} ({size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
