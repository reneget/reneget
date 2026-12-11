"""Shared dot-matrix primitives for the reneget profile art.

Pure standard library, fully deterministic: no clocks, no randomness, no
external resources. Every SVG in ``assets/`` is produced from these helpers.
"""

from __future__ import annotations

# 5x7 bitmap glyphs, one string per row, "#" = lit dot.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "·": [".....", ".....", ".....", "..#..", ".....", ".....", "....."],
    "®": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}

ACCENT = "#D71921"

MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Design tokens, one set per GitHub theme.
THEMES = {
    "dark": {
        "bg": "#000000",
        "fg": "#FFFFFF",
        "hair": "#262626",
        "muted": "#9A9A9A",
    },
    "light": {
        "bg": "#FFFFFF",
        "fg": "#0A0A0A",
        "hair": "#E4E4E4",
        "muted": "#6B6B6B",
    },
}


def text_width(text: str, cell: float, gap: int = 1) -> float:
    """Width of a dot-matrix string in pixels (no trailing gap)."""
    n = len(text)
    if n == 0:
        return 0.0
    return n * 5 * cell + (n - 1) * gap * cell


def dots(
    text: str,
    x: float,
    y: float,
    cell: float,
    color: str,
    gap: int = 1,
    opacity: float = 1.0,
    r_ratio: float = 0.42,
) -> list[str]:
    """Render ``text`` as 5x7 dot-matrix circles, top-left at (x, y)."""
    out: list[str] = []
    r = cell * r_ratio
    cx = x
    for ch in text:
        glyph = FONT.get(ch.upper(), FONT[" "])
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "#":
                    out.append(
                        f'<circle cx="{cx + col * cell + cell / 2:.2f}" '
                        f'cy="{y + row * cell + cell / 2:.2f}" '
                        f'r="{r:.2f}" fill="{color}" opacity="{opacity}"/>'
                    )
        cx += 5 * cell + gap * cell
    return out


def dot_grid(
    width: int,
    height: int,
    color: str,
    pitch: int = 32,
    r: float = 1.3,
    opacity: float = 0.07,
) -> list[str]:
    """Background field of faint dots on a regular pitch."""
    out: list[str] = []
    for gx in range(pitch, width, pitch):
        for gy in range(pitch, height, pitch):
            out.append(
                f'<circle cx="{gx}" cy="{gy}" r="{r}" '
                f'fill="{color}" opacity="{opacity}"/>'
            )
    return out


def svg_open(width: int, height: int, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{label}">'
    )


def mono_line(
    x: float,
    y: float,
    text: str,
    size: float,
    fill: str,
    tracking: float,
    anchor: str = "start",
    opacity: float = 1.0,
) -> str:
    return (
        f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}" fill="{fill}" '
        f'opacity="{opacity}" font-family="{MONO}" font-size="{size:.0f}" '
        f'letter-spacing="{tracking:.0f}">{text}</text>'
    )
