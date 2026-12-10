import html
import os
import requests

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
GITHUB_USER = os.environ.get("GITHUB_USER", "Kruti587")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def fetch_stats():
    """Fetch GitHub user contribution and language stats via GraphQL."""
    if not GITHUB_TOKEN:
        raise RuntimeError("GITHUB_TOKEN environment variable is required")

    headers = {"Authorization": f"Bearer {GITHUB_TOKEN}"}
    response = requests.post(
        "https://api.github.com/graphql",
        json={"query": QUERY, "variables": {"login": GITHUB_USER}},
        headers=headers,
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    if "errors" in payload:
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def generate_stats_svg(user_data, output_path="assets/stats.svg"):
    """Generate a dark-themed GitHub stats SVG card."""
    contrib = user_data["contributionsCollection"]
    total_contributions = contrib["contributionCalendar"]["totalContributions"]
    commits = contrib["totalCommitContributions"]
    prs = contrib["totalPullRequestContributions"]
    issues = contrib["totalIssueContributions"]

    repos = user_data["repositories"]
    repo_count = repos["totalCount"]
    total_stars = sum(node["stargazerCount"] for node in repos["nodes"])

    rows = [
        ("Total Contributions (1y)", str(total_contributions)),
        ("Commits (1y)", str(commits)),
        ("Pull Requests", str(prs)),
        ("Issues", str(issues)),
        ("Public Repositories", str(repo_count)),
        ("Total Stars", str(total_stars)),
    ]

    row_svg = []
    for idx, (label, value) in enumerate(rows):
        y = 72 + idx * 24
        row_svg.append(
            f'<text x="24" y="{y}" fill="#C9D1D9" font-size="13" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(label)}</text>'
            f'<text x="396" y="{y}" text-anchor="end" fill="#FFFFFF" font-size="13" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(value)}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="420" height="225" viewBox="0 0 420 225" role="img" aria-label="{html.escape(GITHUB_USER)} GitHub Stats">
  <rect x="0.5" y="0.5" width="419" height="224" rx="10" fill="#0D1117" stroke="#21262D"/>
  <text x="24" y="36" fill="#A78BFA" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(GITHUB_USER)}&apos;s GitHub Stats</text>
  <line x1="24" y1="48" x2="396" y2="48" stroke="#21262D" stroke-width="1"/>
  {"".join(row_svg)}
</svg>
"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)


def generate_langs_svg(user_data, output_path="assets/langs.svg"):
    """Generate a dark-themed Top Languages SVG card."""
    lang_sizes = {}
    lang_colors = {}

    for repo in user_data["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#A78BFA"
            lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]
            lang_colors[name] = color

    total_size = sum(lang_sizes.values()) or 1
    top_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)[:6]

    bar_width = 372
    bar_x = 24
    bar_segments = []
    curr_x = float(bar_x)
    for name, size in top_langs:
        pct = size / total_size
        seg_w = pct * bar_width
        color = lang_colors[name]
        bar_segments.append(
            f'<rect x="{curr_x:.2f}" y="62" width="{max(seg_w, 1.0):.2f}" height="10" fill="{html.escape(color)}"/>'
        )
        curr_x += seg_w

    legend_svg = []
    for idx, (name, size) in enumerate(top_langs):
        pct = (size / total_size) * 100
        col = idx % 2
        row = idx // 2
        x = 24 + col * 192
        y = 104 + row * 32
        color = lang_colors[name]
        legend_svg.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" r="5" fill="{html.escape(color)}"/>'
            f'<text x="{x + 16}" y="{y}" fill="#FFFFFF" font-size="12.5" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(name)} '
            f'<tspan fill="#8B949E">{pct:.1f}%</tspan></text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="420" height="225" viewBox="0 0 420 225" role="img" aria-label="{html.escape(GITHUB_USER)} Top Languages">
  <defs>
    <clipPath id="bar-clip">
      <rect x="24" y="62" width="{bar_width}" height="10" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="419" height="224" rx="10" fill="#0D1117" stroke="#21262D"/>
  <text x="24" y="36" fill="#A78BFA" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">Most Used Languages</text>
  <g clip-path="url(#bar-clip)">
    <rect x="24" y="62" width="{bar_width}" height="10" fill="#21262D"/>
    {"".join(bar_segments)}
  </g>
  {"".join(legend_svg)}
</svg>
"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    data = fetch_stats()
    generate_stats_svg(data)
    generate_langs_svg(data)
