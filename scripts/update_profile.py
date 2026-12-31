#!/usr/bin/env python3
"""Generate the live SVG telemetry card and README sync timestamp."""

import html
import json
import os
from datetime import datetime, timezone
from urllib.request import Request, urlopen


USERNAME = "Nightman7"
PROFILE_REPO = f"{USERNAME}/{USERNAME}"
HIDDEN_REPOSITORIES = {f"{USERNAME}/self-directed-quant-finance"}
README_PATH = "README.md"
README_SYNC_START = "<!-- PROFILE-SYNC:START -->"
README_SYNC_END = "<!-- PROFILE-SYNC:END -->"
TELEMETRY_PATH = "assets/telemetry.svg"
API_URL = "https://api.github.com"
LANGUAGE_LIMIT = 5
BAR_SEGMENTS = 24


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


def get_language_totals(repositories):
    totals = {}
    for repo in repositories:
        languages = api_get(f"/repos/{repo['full_name']}/languages")
        for language, byte_count in languages.items():
            totals[language] = totals.get(language, 0) + byte_count
    return totals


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


def render_telemetry(public_repo_count, total_commits, active_since, languages, sync_time):
    top_languages = sorted(languages.items(), key=lambda item: item[1], reverse=True)[
        :LANGUAGE_LIMIT
    ]
    language_total = sum(languages.values())
    height = 238 + max(1, len(top_languages)) * 27

    rows = []
    if top_languages and language_total:
        for index, (language, byte_count) in enumerate(top_languages):
            percentage = byte_count / language_total * 100
            filled_segments = round(percentage / 100 * BAR_SEGMENTS)
            y = 210 + index * 27
            rows.append(
                f'  <text x="34" y="{y + 6}" fill="#f0eee9" font-family="JetBrains Mono, Consolas, monospace" font-size="12">{escape(language)}</text>'
            )
            for segment in range(BAR_SEGMENTS):
                color = "#ff2a3c" if segment < filled_segments else "#29292f"
                x = 245 + segment * 20
                rows.append(
                    f'  <rect x="{x}" y="{y - 5}" width="15" height="8" fill="{color}"/>'
                )
            rows.append(
                f'  <text x="755" y="{y + 6}" fill="#6e6e78" font-family="JetBrains Mono, Consolas, monospace" font-size="12">{percentage:4.1f}%</text>'
            )
    else:
        rows.append(
            '  <text x="34" y="216" fill="#6e6e78" font-family="JetBrains Mono, Consolas, monospace" font-size="12">NO_LANGUAGE_DATA</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {height}" role="img" aria-labelledby="title desc">
  <title id="title">Nightman7 live GitHub telemetry</title>
  <desc id="desc">Public repositories, total commits, active since date, language breakdown, and last sync timestamp.</desc>
  <defs>
    <pattern id="grid" width="12" height="12" patternUnits="userSpaceOnUse">
      <path d="M12 0H0V12" fill="none" stroke="#f0eee9" stroke-opacity=".025" stroke-width=".5"/>
    </pattern>
  </defs>
  <rect x="1" y="1" width="818" height="{height - 2}" rx="2" fill="#070709" stroke="#303037"/>
  <rect x="2" y="2" width="816" height="{height - 4}" fill="url(#grid)"/>
  <path d="M18 30V18H30 M790 18H802V30" fill="none" stroke="#ff2a3c" stroke-width="1"/>
  <text x="34" y="34" fill="#ff2a3c" font-family="JetBrains Mono, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="2">TELEMETRY // PUBLIC FEED</text>
  <text x="786" y="34" text-anchor="end" fill="#6e6e78" font-family="JetBrains Mono, Consolas, monospace" font-size="10">LIVE / UTC</text>
  <path d="M24 49H796" stroke="#303037"/>
  <rect x="24" y="63" width="244" height="74" fill="#141418" stroke="#303037"/>
  <rect x="288" y="63" width="244" height="74" fill="#141418" stroke="#303037"/>
  <rect x="552" y="63" width="244" height="74" fill="#141418" stroke="#303037"/>
  <text x="38" y="85" fill="#6e6e78" font-family="JetBrains Mono, Consolas, monospace" font-size="10" letter-spacing="1">PUBLIC_REPOS</text>
  <text x="38" y="120" fill="#f0eee9" font-family="JetBrains Mono, Consolas, monospace" font-size="28" font-weight="700">{public_repo_count}</text>
  <text x="302" y="85" fill="#6e6e78" font-family="JetBrains Mono, Consolas, monospace" font-size="10" letter-spacing="1">TOTAL_COMMITS</text>
  <text x="302" y="120" fill="#ff2a3c" font-family="JetBrains Mono, Consolas, monospace" font-size="28" font-weight="700">{total_commits:,}</text>
  <text x="566" y="85" fill="#6e6e78" font-family="JetBrains Mono, Consolas, monospace" font-size="10" letter-spacing="1">ACTIVE_SINCE</text>
  <text x="566" y="120" fill="#f0eee9" font-family="JetBrains Mono, Consolas, monospace" font-size="20" font-weight="700">{escape(active_since)}</text>
  <text x="34" y="178" fill="#ff2a3c" font-family="JetBrains Mono, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="1">LANG_BREAKDOWN</text>
{chr(10).join(rows)}
  <path d="M24 {height - 39}H796" stroke="#303037"/>
  <text x="34" y="{height - 18}" fill="#6e6e78" font-family="JetBrains Mono, Consolas, monospace" font-size="10">// LAST_SYNC: {escape(sync_time)}</text>
  <text x="786" y="{height - 18}" text-anchor="end" fill="#ff2a3c" font-family="JetBrains Mono, Consolas, monospace" font-size="10">GITHUB_ACTIONS</text>
</svg>
"""


def update_readme_sync(sync_time):
    with open(README_PATH, encoding="utf-8") as readme_file:
        readme = readme_file.read()
    if readme.count(README_SYNC_START) != 1 or readme.count(README_SYNC_END) != 1:
        raise ValueError("README must contain exactly one pair of sync markers.")

    start = readme.index(README_SYNC_START) + len(README_SYNC_START)
    end = readme.index(README_SYNC_END)
    if start > end:
        raise ValueError("README sync markers are out of order.")

    sync_line = f"\n<sub><code>// last_sync: {sync_time} via github-actions</code></sub>\n"
    updated = readme[:start] + sync_line + readme[end:]
    if updated != readme:
        with open(README_PATH, "w", encoding="utf-8") as readme_file:
            readme_file.write(updated)


def main():
    now = datetime.now(timezone.utc)
    sync_time = now.strftime("%Y-%m-%d %H:%M UTC")
    public_repositories = [
        repo for repo in get_repositories() if not repo["private"]
    ]
    portfolio_repositories = [
        repo
        for repo in public_repositories
        if repo["full_name"] != PROFILE_REPO
        and repo["full_name"] not in HIDDEN_REPOSITORIES
        and not repo["fork"]
    ]
    active_since = min(
        (repo["created_at"][:10] for repo in portfolio_repositories),
        default="N/A",
    )
    languages = get_language_totals(portfolio_repositories)
    total_commits = get_total_commits(portfolio_repositories)

    os.makedirs(os.path.dirname(TELEMETRY_PATH), exist_ok=True)
    with open(TELEMETRY_PATH, "w", encoding="utf-8") as svg_file:
        svg_file.write(
            render_telemetry(
                public_repo_count=len(public_repositories),
                total_commits=total_commits,
                active_since=active_since,
                languages=languages,
                sync_time=sync_time,
            )
        )
    update_readme_sync(sync_time)


if __name__ == "__main__":
    main()
