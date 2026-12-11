#!/usr/bin/env python3
"""Fetch the owner's GitHub statistics and refresh the profile poster.

Writes ``assets/stats.json`` (the single source of truth for every number in
the poster) and then re-renders the posters from that file.

Run from the repository root:  python3 tools/gen_stats.py
Requires GITHUB_TOKEN. Nothing here is hardcoded. On any fetch failure the
process prints to stderr and exits 1 without touching the assets.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import gen_assets

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
STATS = ASSETS / "stats.json"

LOGIN = "reneget"
ENDPOINT = "https://api.github.com/graphql"

QUERY = """
query ProfileStats {
  user(login: "%s") {
    createdAt
    followers { totalCount }
    contributionsCollection {
      contributionCalendar { totalContributions }
      totalPullRequestContributions
      totalIssueContributions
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


def summarise(user: dict) -> dict:
    """Build the stats document in a stable key order, integers only."""
    repos = user["repositories"]
    total = int(repos["totalCount"])
    nodes = repos.get("nodes") or []
    stars = sum(int(n.get("stargazerCount") or 0) for n in nodes)
    contributions = user["contributionsCollection"]

    counts: dict[str, int] = {}
    for node in nodes:
        lang = node.get("primaryLanguage")
        if not lang or not lang.get("name"):
            continue
        name = lang["name"]
        counts[name] = counts.get(name, 0) + 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:3]

    return {
        "repos": total,
        "stars": stars,
        "commits": int(contributions["contributionCalendar"]["totalContributions"]),
        "followers": int(user["followers"]["totalCount"]),
        "pull_requests": int(contributions["totalPullRequestContributions"]),
        "issues": int(contributions["totalIssueContributions"]),
        "since": int(str(user["createdAt"])[:4]),
        "languages": [[name, count] for name, count in ranked],
    }


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("error: GITHUB_TOKEN is not set", file=sys.stderr)
        return 1
    try:
        stats = summarise(fetch(token))
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError,
            KeyError, TypeError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    data = json.dumps(stats, ensure_ascii=False, indent=2) + "\n"
    ASSETS.mkdir(parents=True, exist_ok=True)
    STATS.write_text(data, encoding="utf-8")
    print(f"wrote assets/stats.json ({len(data.encode('utf-8'))} bytes)")

    gen_assets.render_all(stats)
    for path, size in gen_assets.WRITTEN:
        print(f"wrote {path} ({size} bytes)")
    print("data: " + json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
