#!/usr/bin/env python3
"""Update public GitHub activity & repos block in README.md (public data only)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
README_PATH = ROOT / "README.md"
USERNAME = os.environ.get("GITHUB_ACTOR_OVERRIDE", "wesup")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

START_MARKER = "<!-- ACTIVITY:START -->"
END_MARKER = "<!-- ACTIVITY:END -->"


def gh_get(url: str) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-sync",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = Request(url, headers=headers)
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_public_repos(user: str) -> list[dict]:
    data = gh_get(f"https://api.github.com/users/{user}/repos?type=owner&sort=updated&per_page=20")
    repos = []
    for r in data:
        if r.get("private") or r.get("archived"):
            continue
        if r["name"].lower() == user.lower():
            continue
        repos.append(r)
    # Show original repos first, then forks
    repos.sort(key=lambda r: (bool(r.get("fork")), -(r.get("stargazers_count") or 0), r.get("updated_at", "")))
    return repos[:6]


def fetch_recent_prs(user: str) -> list[dict]:
    url = f"https://api.github.com/search/issues?q=author:{user}+type:pr+is:public&sort=updated&order=desc&per_page=10"
    data = gh_get(url)
    items = []
    for it in data.get("items", []):
        repo_url = it.get("repository_url", "")
        repo_name = "/".join(repo_url.rstrip("/").split("/")[-2:])
        # Skip self-fork CI check PRs if upstream PRs exist
        if repo_name.lower().startswith(f"{user.lower()}/"):
            continue
        items.append({
            "repo": repo_name,
            "title": it["title"].strip(),
            "url": it["html_url"],
            "state": "merged" if it.get("pull_request", {}).get("merged_at") else it["state"],
            "date": (it.get("closed_at") or it.get("updated_at") or "")[:10],
        })
    return items[:5]


def shorten(text: str, limit: int = 92) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def render_block(repos: list[dict], prs: list[dict]) -> str:
    lines = [START_MARKER]

    own_repos = [r for r in repos if not r.get("fork")]
    if own_repos:
        lines.append("**Repositories**")
        lines.append("")
        for r in own_repos[:5]:
            desc = shorten(r.get("description") or "Public repository", 140)
            stars = r.get("stargazers_count") or 0
            star_str = f" · ★ {stars}" if stars else ""
            lang = f" `{r['language']}`" if r.get("language") else ""
            lines.append(f"- [**{r['name']}**]({r['html_url']}){lang}{star_str} — {desc}")
        lines.append("")

    if prs:
        lines.append("**Recent open-source PRs**")
        lines.append("")
        for pr in prs[:5]:
            title = shorten(pr["title"], 78)
            lines.append(f"- `{pr['state']}` [{pr['repo']}]({pr['url']}) — {title} <samp>({pr['date']})</samp>")
        lines.append("")

    if not own_repos and not prs:
        lines.append("_Public repositories and pull requests will appear here automatically._")
        lines.append("")

    lines.append(END_MARKER)
    return "\n".join(lines)


def update_readme(block: str) -> bool:
    text = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(text):
        raise RuntimeError("ACTIVITY markers not found in README.md")
    new_text = pattern.sub(block, text, count=1)
    if new_text == text:
        return False
    README_PATH.write_text(new_text, encoding="utf-8")
    return True


def main() -> int:
    repos = fetch_public_repos(USERNAME)
    prs = fetch_recent_prs(USERNAME)
    block = render_block(repos, prs)
    changed = update_readme(block)
    print(f"repos={len(repos)} prs={len(prs)} changed={changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
