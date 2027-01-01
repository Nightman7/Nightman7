#!/usr/bin/env python3
"""Generate the live telemetry and system information SVG cards."""

import html
import json
import os
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen


USERNAME = "Nightman7"
PROFILE_REPO = f"{USERNAME}/{USERNAME}"
HIDDEN_REPOSITORIES = {f"{USERNAME}/self-directed-quant-finance"}
TELEMETRY_PATH = "assets/telemetry.svg"
SYSINFO_PATH = "assets/sysinfo.svg"
API_URL = "https://api.github.com"
LANGUAGE_LIMIT = 5
BAR_SEGMENTS = 24


def api_get(path, processing_retries=0):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-dashboard",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"{API_URL}{path}", headers=headers)
    for attempt in range(processing_retries + 1):
        with urlopen(request, timeout=30) as response:
            if response.status == 202:
                if attempt < processing_retries:
                    time.sleep(attempt + 1)
                    continue
                raise RuntimeError(f"GitHub is still calculating statistics for {path}.")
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


def get_line_change_totals(repositories):
    additions = 0
    deletions = 0
    for repo in repositories:
        contributors = api_get(
            f"/repos/{repo['full_name']}/stats/contributors",
            processing_retries=3,
        )
        for contributor in contributors:
            author = contributor.get("author")
            if author and author.get("login", "").casefold() == USERNAME.casefold():
                additions += sum(week["a"] for week in contributor["weeks"])
                deletions += sum(week["d"] for week in contributor["weeks"])
    return additions, deletions


def escape(value):
    return html.escape(str(value), quote=True)


def render_telemetry(public_repo_count, total_commits, active_since, languages, sync_date):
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
                f'  <text x="34" y="{y + 6}" fill="#e6edf3" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="12">{escape(language)}</text>'
            )
            for segment in range(BAR_SEGMENTS):
                color = "#c9d1d9" if segment < filled_segments else "#21262d"
                x = 245 + segment * 20
                rows.append(
                    f'  <rect x="{x}" y="{y - 5}" width="15" height="8" fill="{color}"/>'
                )
            rows.append(
                f'  <text x="786" y="{y + 6}" text-anchor="end" fill="#6e7681" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="12">{percentage:4.1f}%</text>'
            )
    else:
        rows.append(
            '  <text x="34" y="216" fill="#6e7681" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="12">NO_LANGUAGE_DATA</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {height}" role="img" aria-labelledby="title desc">
  <title id="title">NIGHTMAN7 monochrome telemetry</title>
  <desc id="desc">Public repository count, commit count, system uptime date, language distribution, and last sync date.</desc>
  <defs>
    <pattern id="grid" width="12" height="12" patternUnits="userSpaceOnUse">
      <path d="M12 0H0V12" fill="none" stroke="#21262d" stroke-opacity=".45" stroke-width=".5"/>
    </pattern>
  </defs>
  <rect x="1" y="1" width="818" height="{height - 2}" rx="3" fill="#0d1117" stroke="#2b313a"/>
  <rect x="2" y="2" width="816" height="{height - 4}" fill="url(#grid)"/>
  <path d="M18 30V18H30 M790 18H802V30" fill="none" stroke="#6e7681" stroke-width="1"/>
  <text x="34" y="34" fill="#b1bac4" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="1">TELEMETRY // PUBLIC_REPOS // 0x01</text>
  <path d="M24 49H796" stroke="#2b313a"/>
  <rect x="24" y="63" width="244" height="74" rx="3" fill="#12161c" stroke="#2b313a"/>
  <rect x="288" y="63" width="244" height="74" rx="3" fill="#12161c" stroke="#2b313a"/>
  <rect x="552" y="63" width="244" height="74" rx="3" fill="#12161c" stroke="#2b313a"/>
  <text x="38" y="85" fill="#6e7681" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="10" letter-spacing="1">REPOS //</text>
  <text x="38" y="120" fill="#e6edf3" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="28" font-weight="700">{public_repo_count:02d}</text>
  <text x="302" y="85" fill="#6e7681" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="10" letter-spacing="1">COMMITS //</text>
  <text x="302" y="120" fill="#e6edf3" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="28" font-weight="700">{total_commits:,}</text>
  <text x="566" y="85" fill="#6e7681" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="10" letter-spacing="1">SYS_UPTIME //</text>
  <text x="566" y="120" fill="#e6edf3" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="20" font-weight="700">{escape(active_since)}</text>
  <text x="34" y="178" fill="#b1bac4" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="1">LANGUAGE DISTRIBUTION // CORE</text>
{chr(10).join(rows)}
  <path d="M24 {height - 39}H796" stroke="#2b313a"/>
  <text x="34" y="{height - 18}" fill="#6e7681" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="10">// last_sync: {escape(sync_date)}</text>
</svg>
"""


def render_sysinfo(repo_count, commit_count, line_count, additions, deletions):
    rows = [
        ("nightman7@core_sys", None, "header"),
        (". OS:", "Windows 11, Android", "entry"),
        (". IDE:", "VS Code", "entry"),
        (". Stack.Core:", "Kotlin, Python, TypeScript", "entry"),
        (". Stack.Data:", "Polars, DuckDB, PyArrow", "entry"),
        (". Stack.Mobile:", "Jetpack Compose, React Native", "entry"),
        (". Focus:", "Android Systems, Market Data, Local AI", "entry"),
        ("- GitHub Stats", None, "header"),
        (". Repos:", f"{repo_count:02d}", "entry"),
        (". Commits:", f"{commit_count:02d}", "entry"),
        (
            ". Lines of Code:",
            f"{line_count:,} ( {additions:,}++ / {deletions:,}-- )",
            "entry",
        ),
    ]

    left_pad = 24
    right_pad = 24
    viewbox_width = 820
    right_x = viewbox_width - right_pad
    font_size = 13
    char_width = font_size * 0.6
    text_rows = []
    for index, (key, value, row_type) in enumerate(rows):
        y = 37 + index * 22
        key_width = len(key) * char_width
        if row_type == "header":
            line_start = left_pad + key_width + 12
            text_rows.append(
                f'  <line x1="{line_start:.1f}" y1="{y - 4}" x2="{right_x}" y2="{y - 4}" stroke="#30363d"/>'
            )
            text_rows.append(
                f'  <text x="{left_pad}" y="{y}" fill="#e6edf3" font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace" font-size="{font_size}">{escape(key)}</text>'
            )
            continue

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

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {viewbox_width} 284" role="img" aria-labelledby="title desc">
  <title id="title">NIGHTMAN7 core system information</title>
  <desc id="desc">Monochrome system profile with automatically refreshed repository, commit, and line-change metrics.</desc>
  <rect x="1" y="1" width="{viewbox_width - 2}" height="282" rx="3" fill="#0d1117" stroke="#2b313a"/>
{chr(10).join(text_rows)}
</svg>
"""


def main():
    now = datetime.now(timezone.utc)
    sync_date = now.strftime("%Y-%m-%d UTC")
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
    additions, deletions = get_line_change_totals(portfolio_repositories)
    net_lines = max(0, additions - deletions)
    public_non_fork_count = sum(not repo["fork"] for repo in public_repositories)

    os.makedirs(os.path.dirname(TELEMETRY_PATH), exist_ok=True)
    with open(TELEMETRY_PATH, "w", encoding="utf-8") as svg_file:
        svg_file.write(
            render_telemetry(
                public_repo_count=len(public_repositories),
                total_commits=total_commits,
                active_since=active_since,
                languages=languages,
                sync_date=sync_date,
            )
        )
    with open(SYSINFO_PATH, "w", encoding="utf-8") as svg_file:
        svg_file.write(
            render_sysinfo(
                repo_count=public_non_fork_count,
                commit_count=total_commits,
                line_count=net_lines,
                additions=additions,
                deletions=deletions,
            )
        )


if __name__ == "__main__":
    main()
