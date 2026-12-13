"""Update live GitHub telemetry inside assets/terminal.svg."""

import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "arjunmishra7880")
SVG_PATH = Path(__file__).resolve().parent.parent / "assets" / "terminal.svg"


def github_get(url: str) -> object:
    """Fetch JSON from GitHub REST API with optional token auth."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "devos-telemetry"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_stats(username: str) -> tuple[int, int, int]:
    """Return (public_repos, followers, total_stars) for a GitHub user."""
    user = github_get(f"https://api.github.com/users/{username}")
    repos = github_get(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner")
    stars = sum(int(repo.get("stargazers_count", 0)) for repo in repos)
    return int(user.get("public_repos", 0)), int(user.get("followers", 0)), stars


def main() -> None:
    repos, followers, stars = fetch_stats(USERNAME)
    summary = f"Repos: {repos}  |  Stars: {stars}  |  Followers: {followers}  |  Synced live ↓"

    svg = SVG_PATH.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"<!-- TELEMETRY_START -->.*?<!-- TELEMETRY_END -->",
        f"<!-- TELEMETRY_START -->{summary}<!-- TELEMETRY_END -->",
        svg,
        flags=re.DOTALL,
    )
    if count != 1:
        raise RuntimeError("Could not find TELEMETRY markers in assets/terminal.svg")

    if updated != svg:
        SVG_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated telemetry: {summary}")
    else:
        print("Telemetry unchanged.")


if __name__ == "__main__":
    main()
