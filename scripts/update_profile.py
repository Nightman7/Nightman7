#!/usr/bin/env python3
"""Refresh the dynamic section of the profile README using GitHub's REST API."""

import json
import os
import re
from urllib.request import Request, urlopen


USERNAME = "Nightman7"
PROFILE_REPO = f"{USERNAME}/{USERNAME}"
HIDDEN_REPOSITORIES = {f"{USERNAME}/self-directed-quant-finance"}
README_PATH = "README.md"
START_MARKER = "<!-- PROFILE-DASHBOARD:START -->"
END_MARKER = "<!-- PROFILE-DASHBOARD:END -->"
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


def clean_description(description):
    description = re.sub(r"\s+", " ", description or "").strip()
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|>])", r"\\\1", description)


def render_dashboard():
    user = api_get(f"/users/{USERNAME}")
    repositories = [
        repo for repo in get_repositories() if not repo["private"]
    ]

    stars = sum(repo["stargazers_count"] for repo in repositories)
    projects = [
        repo
        for repo in repositories
        if repo["full_name"] != PROFILE_REPO
        and repo["full_name"] not in HIDDEN_REPOSITORIES
        and not repo["fork"]
        and not repo["archived"]
    ]

    language_bytes = {}
    for repo in projects:
        languages = api_get(f"/repos/{repo['full_name']}/languages")
        for language, byte_count in languages.items():
            language_bytes[language] = language_bytes.get(language, 0) + byte_count

    total_language_bytes = sum(language_bytes.values())
    top_languages = sorted(
        language_bytes.items(), key=lambda item: item[1], reverse=True
    )[:5]

    lines = [
        "## `Nightman7` — live profile",
        "",
        "```text",
        "$ github --stats",
        (
            f"Public repositories: {len(repositories):<4} "
            f"Stars: {stars:<4} Followers: {user['followers']}"
        ),
        "",
        "$ github --languages",
    ]
    if top_languages:
        for language, byte_count in top_languages:
            percentage = byte_count / total_language_bytes * 100
            bar = "#" * round(percentage / 10)
            line = f"{language:<16} {percentage:5.1f}%"
            lines.append(f"{line}  {bar}" if bar else line)
    else:
        lines.append("No language data yet.")
    lines.extend(["```", "", "### Recently updated projects", ""])

    recent_projects = projects[:4]
    if recent_projects:
        for repo in recent_projects:
            name = repo["name"]
            description = clean_description(repo["description"])
            updated = repo["updated_at"][:10]
            detail = f" — {description}" if description else ""
            lines.append(
                f"- [{name}]({repo['html_url']}){detail} "
                f"(updated {updated})"
            )
    else:
        lines.append("No public projects to show yet.")

    lines.extend(
        [
            "",
            "_Updated daily by GitHub Actions. Stats exclude private repositories._",
        ]
    )
    return "\n".join(lines)


def main():
    with open(README_PATH, encoding="utf-8") as readme_file:
        readme = readme_file.read()

    if readme.count(START_MARKER) != 1 or readme.count(END_MARKER) != 1:
        raise ValueError("README must contain exactly one pair of dashboard markers.")

    start = readme.index(START_MARKER) + len(START_MARKER)
    end = readme.index(END_MARKER)
    if start > end:
        raise ValueError("Dashboard markers are out of order.")

    updated_readme = (
        readme[:start]
        + "\n"
        + render_dashboard()
        + "\n"
        + readme[end:]
    )
    if updated_readme != readme:
        with open(README_PATH, "w", encoding="utf-8") as readme_file:
            readme_file.write(updated_readme)


if __name__ == "__main__":
    main()
