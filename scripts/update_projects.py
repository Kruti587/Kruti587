import os
import re
import requests

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
GITHUB_USER = os.environ.get("GITHUB_USER", "Kruti587")
MAX_PROJECTS = int(os.environ.get("MAX_PROJECTS", "6"))
README_PATH = os.environ.get("README_PATH", "README.md")

START_MARKER = "<!-- PROJECTS:START -->"
END_MARKER = "<!-- PROJECTS:END -->"


def fetch_repos():
    """Fetch public non-fork repositories sorted by most recently pushed."""
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    url = f"https://api.github.com/users/{GITHUB_USER}/repos"
    params = {"type": "owner", "sort": "pushed", "direction": "desc", "per_page": 100}
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()

    repos = []
    for repo in response.json():
        if repo.get("fork") or repo.get("archived"):
            continue
        if repo["name"].lower() == GITHUB_USER.lower():
            continue
        repos.append(repo)
    return repos[:MAX_PROJECTS]


def format_stack(repo):
    """Build a concise stack string from repository topics or primary language."""
    topics = repo.get("topics") or []
    if topics:
        return ", ".join(topics[:4])
    return repo.get("language") or "—"


def sanitize_cell(text):
    """Escape pipes and collapse whitespace for Markdown table cells."""
    if not text:
        return "—"
    return re.sub(r"\s+", " ", text).strip().replace("|", "\\|")


def build_table(repos):
    """Render repositories as a Markdown table."""
    lines = [
        "| Project | What it is | Stack |",
        "| --- | --- | --- |",
    ]
    for repo in repos:
        name = sanitize_cell(repo["name"])
        url = repo["html_url"]
        desc = sanitize_cell(repo.get("description") or "No description provided yet")
        stack = sanitize_cell(format_stack(repo))
        lines.append(f"| [{name}]({url}) | {desc} | {stack} |")
    return "\n".join(lines)


def update_readme(table_md):
    """Replace the PROJECTS marker block in README.md."""
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(
        f"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError(f"Markers {START_MARKER} / {END_MARKER} not found in {README_PATH}")

    replacement = f"{START_MARKER}\n{table_md}\n{END_MARKER}"
    updated = pattern.sub(replacement, content, count=1)

    if updated != content:
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated)


if __name__ == "__main__":
    repos = fetch_repos()
    table = build_table(repos)
    update_readme(table)
