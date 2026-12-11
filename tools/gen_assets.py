#!/usr/bin/env python3
"""Generate every static SVG used by the reneget profile README.

Run from the repository root:  python3 tools/gen_assets.py
Pure standard library, deterministic: two runs produce byte-identical files.
"""

from __future__ import annotations

import math
from pathlib import Path

from dots import (
    ACCENT,
    MONO,
    THEMES,
    dot_grid,
    dots,
    mono_line,
    svg_open,
    text_width,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
BADGES = ASSETS / "badges"

WRITTEN: list[tuple[str, int]] = []


def emit(path: Path, markup: str) -> None:
    data = markup + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")
    WRITTEN.append((str(path.relative_to(ROOT)), len(data.encode("utf-8"))))


def banner(theme: str) -> str:
    t = THEMES[theme]
    w, h = 1600, 400
    cell = 22.0
    x = 96.0
    y = (h - 7 * cell) / 2 - 18
    tw = text_width("RENEGET", cell)

    parts = [svg_open(w, h, "reneget — security-minded backend developer")]
    parts.append(f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>')
    parts.append("<g>" + "".join(dot_grid(w, h, t["fg"])) + "</g>")

    parts.append("<g>" + "".join(dots("RENEGET", x, y, cell, t["fg"])) + "</g>")

    # Red full stop on the baseline, right after the last glyph.
    parts.append(
        f'<circle cx="{x + tw + cell:.1f}" cy="{y + 6.5 * cell:.1f}" '
        f'r="{cell * 0.5:.1f}" fill="{ACCENT}"/>'
    )

    # Right-aligned, vertically centred two-line block.
    cy = y + 7 * cell / 2
    parts.append(mono_line(w - 96, cy - 6, "PROFILE / 2026", 15, t["muted"], 4,
                           "end", 0.7))
    parts.append(mono_line(w - 96, cy + 20, "TOMSK · TUSUR", 15, t["fg"], 4,
                           "end", 0.9))

    # Hairline and glyph strip.
    parts.append(f'<line x1="96" y1="310" x2="{w - 96}" y2="310" stroke="{t["hair"]}"/>')
    strip = []
    sx = 96
    for i in range(38):
        r = 5.2 if i % 4 == 0 else 3.0
        color = ACCENT if i == 9 else t["fg"]
        op = 1.0 if i in (9, 25) else 0.35
        strip.append(f'<circle cx="{sx}" cy="342" r="{r}" fill="{color}" opacity="{op}"/>')
        sx += 34
    parts.append("<g>" + "".join(strip) + "</g>")
    parts.append("</svg>")
    return "".join(parts)


SECTIONS = [
    ("work", "01", "SELECTED WORK", "03 REPOSITORIES"),
    ("signal", "02", "SIGNAL", "UPDATED DAILY"),
    ("principles", "03", "PRINCIPLES", "03 RULES"),
    ("offclock", "04", "OFF THE CLOCK", "OPTIONAL"),
]


def section(theme: str, index: str, title: str, label: str) -> str:
    t = THEMES[theme]
    w, h = 1600, 120
    top = 25.0  # title cell 10 -> 70 px tall, centred in 120
    parts = [svg_open(w, h, f"{index} — {title.title()}")]
    parts.append(f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>')
    parts.append(f'<line x1="0" y1="1" x2="{w}" y2="1" stroke="{t["hair"]}"/>')
    parts.append("<g>" + "".join(dots(index, 96, top, 6, ACCENT)) + "</g>")
    parts.append("<g>" + "".join(dots(title, 180, top, 10, t["fg"])) + "</g>")
    parts.append(mono_line(1504, 64, label, 12, t["muted"], 4, "end", 0.6))
    parts.append("</svg>")
    return "".join(parts)


def mark(theme: str) -> str:
    t = THEMES[theme]
    size = 192
    cx = cy = size / 2
    parts = [svg_open(size, size, "reneget mark")]
    for radius in (24, 42, 60, 78):
        count = max(10, round(2 * math.pi * radius / 13))
        for i in range(count):
            angle = 2 * math.pi * i / count
            px = cx + radius * math.cos(angle)
            py = cy + radius * math.sin(angle)
            # Clear a slot for the red dot on the outer ring (3 o'clock).
            if radius == 78 and abs(angle) < 0.3:
                continue
            parts.append(
                f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2.2" '
                f'fill="{t["fg"]}" opacity="0.9"/>'
            )
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="3.5" fill="{t["fg"]}"/>')
    parts.append(f'<circle cx="{cx + 78:.0f}" cy="{cy:.0f}" r="5.0" fill="{ACCENT}"/>')
    parts.append("</svg>")
    return "".join(parts)


BADGE_ROWS = [
    ("python", "PYTHON 3.12"),
    ("ctfd", "CTFD 3.8.x"),
    ("tests", "TESTS 57"),
    ("mit", "LICENSE MIT"),
    ("docker", "DOCKER"),
    ("selfhosted", "SELF-HOSTED"),
]


def badge(label: str) -> str:
    text_w = len(label) * 6.2
    w = max(70, round(18 + text_w + 18))
    h = 24
    parts = [svg_open(w, h, label)]
    parts.append(
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" '
        f'fill="#111111" stroke="#2A2A2A"/>'
    )
    parts.append('<rect x="8" y="9.5" width="5" height="5" fill="#D71921"/>')
    parts.append(
        f'<text x="18" y="15.6" fill="#FFFFFF" font-family="{MONO}" '
        f'font-size="10" letter-spacing="1">{label}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def main() -> None:
    for theme in ("dark", "light"):
        emit(ASSETS / f"banner-{theme}.svg", banner(theme))
        emit(ASSETS / f"mark-{theme}.svg", mark(theme))
        for slug, index, title, label in SECTIONS:
            emit(ASSETS / f"section-{slug}-{theme}.svg", section(theme, index, title, label))
    for name, label in BADGE_ROWS:
        emit(BADGES / f"{name}.svg", badge(label))

    for path, size in WRITTEN:
        print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
