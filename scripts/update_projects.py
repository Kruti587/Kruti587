import os
import re
import requests

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
GITHUB_USER = os.environ.get("GITHUB_USER", "Kruti587")
MAX_PROJECTS = int(os.environ.get("MAX_PROJECTS", "6"))
README_PATH = os.environ.get("README_PATH", "README.md")
MAX_DESC_LEN = 180

START_MARKER = "<!-- PROJECTS:START -->"
END_MARKER = "<!-- PROJECTS:END -->"


def _github_headers(accept="application/vnd.github+json"):
    headers = {"Accept": accept}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def fetch_repos():
    """Fetch public non-fork repositories sorted by most recently pushed."""
    url = f"https://api.github.com/users/{GITHUB_USER}/repos"
    params = {"type": "owner", "sort": "pushed", "direction": "desc", "per_page": 100}
    response = requests.get(url, headers=_github_headers(), params=params, timeout=30)
    response.raise_for_status()

    repos = []
    for repo in response.json():
        if repo.get("fork") or repo.get("archived"):
            continue
        if repo["name"].lower() == GITHUB_USER.lower():
            continue
        repos.append(repo)
    return repos[:MAX_PROJECTS]


def fetch_readme_text(repo_name):
    """Fetch raw README markdown for a repository, or None if missing."""
    url = f"https://api.github.com/repos/{GITHUB_USER}/{repo_name}/readme"
    response = requests.get(
        url,
        headers=_github_headers("application/vnd.github.raw+json"),
        timeout=20,
    )
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.text


def extract_readme_summary(markdown_text, max_len=MAX_DESC_LEN):
    """Extract a clean 1-2 line summary from a repository's README markdown."""
    if not markdown_text:
        return None

    # Remove fenced code blocks, HTML comments, and HTML tags
    text = re.sub(r"```[\s\S]*?```", " ", markdown_text)
    text = re.sub(r"<!--[\s\S]*?-->", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)

    # Remove markdown images (including badge links [![...](...) ](...))
    text = re.sub(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)

    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if lines:
                break  # stop after the first meaningful paragraph
            continue
        # Skip headings, horizontal rules, tables, blockquotes that are just badges
        if line.startswith(("#", "---", "***", "___", "|")):
            continue
        # Strip leading list markers or blockquote '>'
        line = re.sub(r"^([>*+-]|\d+\.)\s+", "", line)
        # Convert [label](url) -> label
        line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
        # Strip inline markdown formatting
        line = re.sub(r"[`*_~]", "", line)
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) < 12:
            continue
        lines.append(line)
        if len(" ".join(lines)) >= max_len:
            break

    summary = " ".join(lines).strip()
    if not summary:
        return None

    if len(summary) > max_len:
        summary = summary[: max_len - 1].rsplit(" ", 1)[0].rstrip(".,;:") + "…"
    return summary


def get_project_description(repo):
    """Use GitHub repo description if present, otherwise summarize its README."""
    desc = (repo.get("description") or "").strip()
    if desc:
        return desc
    readme = fetch_readme_text(repo["name"])
    summary = extract_readme_summary(readme)
    return summary or "No description provided yet"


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
        desc = sanitize_cell(get_project_description(repo))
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
