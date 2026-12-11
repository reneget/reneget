#!/usr/bin/env python3
"""Fetch the owner's GitHub statistics and render them as dot-matrix SVGs.

Run from the repository root:  python3 tools/gen_stats.py
Requires GITHUB_TOKEN. Numbers are data: nothing here is hardcoded. On any
failure the process prints to stderr and exits 1 without touching the assets.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from dots import (
    ACCENT,
    THEMES,
    dot_grid,
    dots,
    mono_line,
    svg_open,
    text_width,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

LOGIN = "reneget"
ENDPOINT = "https://api.github.com/graphql"

QUERY = """
query ProfileStats {
  user(login: "%s") {
    contributionsCollection {
      contributionCalendar { totalContributions }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        primaryLanguage { name }
      }
    }
  }
}
""" % LOGIN

WRITTEN: list[tuple[str, int]] = []


def fetch(token: str) -> dict:
    body = json.dumps({"query": QUERY}).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "reneget-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError("GraphQL errors: " + json.dumps(payload["errors"]))
    user = (payload.get("data") or {}).get("user")
    if not user:
        raise RuntimeError("GraphQL response has no user object")
    return user


def summarise(user: dict) -> tuple[int, int, int, list[tuple[str, int]]]:
    repos = user["repositories"]
    total = int(repos["totalCount"])
    nodes = repos.get("nodes") or []
    stars = sum(int(n.get("stargazerCount") or 0) for n in nodes)
    commits = int(user["contributionsCollection"]["contributionCalendar"]["totalContributions"])

    counts: dict[str, int] = {}
    for node in nodes:
        lang = node.get("primaryLanguage")
        if not lang or not lang.get("name"):
            continue
        name = lang["name"]
        counts[name] = counts.get(name, 0) + 1

    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:3]
    return total, stars, commits, ranked


def number_block(value: int, x: float, label: str, t: dict, max_w: float) -> list[str]:
    text = str(value)
    cell = 14.0
    if text_width(text, cell) > max_w:
        cell = max_w / (len(text) * 5 + max(0, len(text) - 1))
    parts = ["<g>" + "".join(dots(text, x, 70, cell, t["fg"])) + "</g>"]
    parts.append(mono_line(x, 210, label, 12, t["muted"], 3, "start", 0.7))
    return parts


def language_block(ranked: list[tuple[str, int]], total: int, t: dict) -> list[str]:
    parts: list[str] = []
    x = 1200.0
    pitch = 11.0
    slots = 28
    for i, (name, count) in enumerate(ranked):
        label_y = 100 + i * 64
        bar_y = 116 + i * 64
        pct = round(count / total * 100) if total else 0
        label = f"{name.upper()[:12]}  {pct}%"
        parts.append(mono_line(x, label_y, label, 11, t["muted"], 2, "start", 0.8))
        filled = round(count / total * slots) if total else 0
        for j in range(slots):
            color = ACCENT if j < filled else t["hair"]
            parts.append(
                f'<circle cx="{x + j * pitch:.1f}" cy="{bar_y}" r="2.6" '
                f'fill="{color}" opacity="1"/>'
            )
    return parts


def stat_svg(total: int, stars: int, commits: int,
             ranked: list[tuple[str, int]], theme: str, alt: str) -> str:
    t = THEMES[theme]
    w, h = 1600, 340
    parts = [svg_open(w, h, alt)]
    parts.append(f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>')
    parts.append("<g>" + "".join(dot_grid(w, h, t["fg"])) + "</g>")
    parts.append(f'<line x1="0" y1="1" x2="{w}" y2="1" stroke="{t["hair"]}"/>')

    parts.append(mono_line(1200, 70, "LANGUAGES / BY PRIMARY LANGUAGE", 14,
                           t["muted"], 0.5, "start", 0.65))

    columns = [(total, "PUBLIC REPOS"), (stars, "STARS"), (commits, "COMMITS / 12 MO")]
    for i, (value, label) in enumerate(columns):
        parts += number_block(value, 96 + i * 364, label, t, 330)
    parts += language_block(ranked, total, t)

    parts.append(f'<line x1="96" y1="296" x2="{w - 96}" y2="296" stroke="{t["hair"]}"/>')
    parts.append(mono_line(w - 96, 319, "SOURCE / GITHUB GRAPHQL", 10, t["muted"], 3,
                           "end", 0.55))
    parts.append("</svg>")
    return "".join(parts)



def mobile_svg(total: int, stars: int, commits: int,
               ranked: list[tuple[str, int]], theme: str, alt: str) -> str:
    """Art-directed 640x600 sheet: stacked metrics and wide language rows."""
    t = THEMES[theme]
    w, h = 640, 600
    parts = [svg_open(w, h, alt)]
    parts.append(f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>')
    parts.append("<g>" + "".join(dot_grid(w, h, t["fg"], pitch=24, r=1.1,
                                         opacity=0.07)) + "</g>")
    parts.append(f'<line x1="0" y1="1" x2="{w}" y2="1" stroke="{t["hair"]}"/>')

    columns = [(total, "PUBLIC REPOS", 40), (stars, "STARS", 220),
               (commits, "COMMITS / 12 MO", 390)]
    for value, label, x in columns:
        text = str(value)
        cell = 12.0
        if text_width(text, cell) > 200:
            cell = 200 / (len(text) * 5 + max(0, len(text) - 1))
        parts.append("<g>" + "".join(dots(text, x, 60, cell, t["fg"])) + "</g>")
        parts.append(mono_line(x, 180, label, 17, t["muted"], 2, "start", 0.75))

    parts.append(f'<line x1="40" y1="220" x2="{w - 40}" y2="220" stroke="{t["hair"]}"/>')
    parts.append(mono_line(40, 256, "LANGUAGES · BY PRIMARY LANGUAGE", 18,
                           t["muted"], 1.0, "start", 0.65))

    pitch = 9.0
    slots = 22
    for i, (name, count) in enumerate(ranked):
        label_y = 330 + i * 100
        bar_y = label_y + 20
        pct = round(count / total * 100) if total else 0
        parts.append(mono_line(40, label_y, name.upper()[:12], 20, t["fg"], 2,
                               "start", 0.9))
        parts.append(mono_line(w - 40, label_y, f"{pct}%", 20, t["fg"], 2,
                               "end", 0.9))
        filled = round(count / total * slots) if total else 0
        for j in range(slots):
            color = ACCENT if j < filled else t["hair"]
            parts.append(
                f'<circle cx="{40 + j * pitch:.1f}" cy="{bar_y}" r="{pitch * 0.42:.2f}" '
                f'fill="{color}" opacity="1"/>'
            )
    parts.append("</svg>")
    return "".join(parts)

def emit(path: Path, markup: str) -> None:
    data = markup + "\n"
    path.write_text(data, encoding="utf-8")
    WRITTEN.append((str(path.relative_to(ROOT)), len(data.encode("utf-8"))))


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("error: GITHUB_TOKEN is not set", file=sys.stderr)
        return 1
    try:
        user = fetch(token)
        total, stars, commits, ranked = summarise(user)
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError,
            KeyError, TypeError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    alt = ("profile statistics: public repositories, stars, commits in the last "
           "12 months, top languages")
    emit(ASSETS / "stats-dark.svg", stat_svg(total, stars, commits, ranked, "dark", alt))
    emit(ASSETS / "stats-light.svg", stat_svg(total, stars, commits, ranked, "light", alt))
    emit(ASSETS / "stats-mobile-dark.svg",
         mobile_svg(total, stars, commits, ranked, "dark", alt))
    emit(ASSETS / "stats-mobile-light.svg",
         mobile_svg(total, stars, commits, ranked, "light", alt))

    for path, size in WRITTEN:
        print(f"wrote {path} ({size} bytes)")
    print(f"data: repos={total} stars={stars} commits={commits} languages={ranked}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
