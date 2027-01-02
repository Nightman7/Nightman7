#!/usr/bin/env python3
"""Generate the system information SVG card."""

import html
import json
import os
from urllib.request import Request, urlopen


USERNAME = "Nightman7"
PROFILE_REPO = f"{USERNAME}/{USERNAME}"
SYSINFO_PATH = "assets/sysinfo.svg"
API_URL = "https://api.github.com"


def api_get(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-dashboard",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"{API_URL}{path}", headers=headers)
    with urlopen(request, timeout=30) as response:
        if response.status == 204:
            return []
        return json.load(response)


def get_repositories():
    repositories = []
    page = 1
    while True:
        batch = api_get(
            f"/users/{USERNAME}/repos?type=owner&sort=updated&per_page=100&page={page}"
        )
        if not batch:
            return repositories
        repositories.extend(batch)
        page += 1


def get_total_commits(repositories):
    total = 0
    for repo in repositories:
        page = 1
        while True:
            contributors = api_get(
                f"/repos/{repo['full_name']}/contributors?anon=0&per_page=100&page={page}"
            )
            if not contributors:
                break
            for contributor in contributors:
                if contributor.get("login", "").casefold() == USERNAME.casefold():
                    total += contributor["contributions"]
            page += 1
    return total


def escape(value):
    return html.escape(str(value), quote=True)


def render_sysinfo(repo_count, commit_count):
    rows = [
        (". OS:", "Windows 11, Android"),
        (". IDE:", "VS Code"),
        (". Stack.Core:", "Kotlin, Python, TypeScript"),
        (". Stack.Data:", "Polars, DuckDB, PyArrow"),
        (". Stack.Mobile:", "Jetpack Compose, React Native"),
        (". Focus:", "Android Systems, Market Data, Local AI"),
        (". Repos:", f"{repo_count:02d}"),
        (". Commits:", f"{commit_count:02d}"),
    ]

    left_pad = 24
    right_pad = 24
    viewbox_width = 820
    viewbox_height = 218
    right_x = viewbox_width - right_pad
    font_size = 13
    char_width = font_size * 0.6
    text_rows = []
    for index, (key, value) in enumerate(rows):
        y = 37 + index * 22
        key_width = len(key) * char_width
        value_width = len(value) * char_width
        leader_start = left_pad + key_width + 8
        leader_end = right_x - value_width - 8
        text_rows.extend(
            [
                f'  <line x1="{leader_start:.1f}" y1="{y - 4}" x2="{leader_end:.1f}" y2="{y - 4}" stroke="#30363d" stroke-dasharray="2 5"/>',
                f'  <text x="{left_pad}" y="{y}" text-anchor="start" fill="#b1bac4" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="{font_size}">{escape(key)}</text>',
                f'  <text x="{right_x}" y="{y}" text-anchor="end" fill="#e6edf3" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="{font_size}">{escape(value)}</text>',
            ]
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {viewbox_width} {viewbox_height}" role="img" aria-labelledby="title desc">
  <title id="title">NIGHTMAN7 core system information</title>
  <desc id="desc">Monochrome system profile with automatically refreshed repository and commit counts.</desc>
  <rect x="1" y="1" width="{viewbox_width - 2}" height="{viewbox_height - 2}" rx="3" fill="#0d1117" stroke="#2b313a"/>
{chr(10).join(text_rows)}
</svg>
"""


def main():
    public_repositories = [
        repo for repo in get_repositories() if not repo["private"]
    ]
    portfolio_repositories = [
        repo
        for repo in public_repositories
        if repo["full_name"] != PROFILE_REPO
        and not repo["fork"]
    ]
    total_commits = get_total_commits(portfolio_repositories)
    public_non_fork_count = len(portfolio_repositories)

    os.makedirs(os.path.dirname(SYSINFO_PATH), exist_ok=True)
    with open(SYSINFO_PATH, "w", encoding="utf-8") as svg_file:
        svg_file.write(
            render_sysinfo(
                repo_count=public_non_fork_count,
                commit_count=total_commits,
            )
        )


if __name__ == "__main__":
    main()
