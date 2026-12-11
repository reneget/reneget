#!/usr/bin/env python3
"""Generate every static SVG used by the reneget profile README.

Run from the repository root:  python3 tools/gen_assets.py
Pure standard library, deterministic: two runs produce byte-identical files.
"""

from __future__ import annotations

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
    ("signal", "01", "SIGNAL", "UPDATED DAILY"),
    ("principles", "02", "PRINCIPLES", "03 RULES"),
    ("offclock", "03", "OFF THE CLOCK", "OPTIONAL"),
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


def banner_mobile(theme: str) -> str:
    """Art-directed 800x300 banner: wordmark, grid and glyph strip, no labels."""
    t = THEMES[theme]
    w, h = 800, 300
    cell = 18.0
    tw = text_width("RENEGET", cell)
    x = (w - (tw + cell + cell * 0.5)) / 2
    y = (h - 7 * cell) / 2 - 7

    parts = [svg_open(w, h, "reneget")]
    parts.append(f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>')
    parts.append("<g>" + "".join(dot_grid(w, h, t["fg"], pitch=24, r=1.1,
                                         opacity=0.07)) + "</g>")
    parts.append("<g>" + "".join(dots("RENEGET", x, y, cell, t["fg"])) + "</g>")
    parts.append(
        f'<circle cx="{x + tw + cell:.1f}" cy="{y + 6.5 * cell:.1f}" '
        f'r="{cell * 0.5:.1f}" fill="{ACCENT}"/>'
    )
    parts.append(f'<line x1="24" y1="226" x2="{w - 24}" y2="226" stroke="{t["hair"]}"/>')
    strip = []
    sx = 24.0
    for i in range(38):
        r = 4.0 if i % 4 == 0 else 2.4
        color = ACCENT if i == 9 else t["fg"]
        op = 1.0 if i in (9, 25) else 0.35
        strip.append(f'<circle cx="{sx:.0f}" cy="260" r="{r}" fill="{color}" opacity="{op}"/>')
        sx += 20
    parts.append("<g>" + "".join(strip) + "</g>")
    parts.append("</svg>")
    return "".join(parts)


def main() -> None:
    for theme in ("dark", "light"):
        emit(ASSETS / f"banner-{theme}.svg", banner(theme))
        emit(ASSETS / f"banner-mobile-{theme}.svg", banner_mobile(theme))
        for slug, index, title, label in SECTIONS:
            emit(ASSETS / f"section-{slug}-{theme}.svg", section(theme, index, title, label))

    for path, size in WRITTEN:
        print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
