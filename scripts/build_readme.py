#!/usr/bin/env python3
"""Rebuild README.md and data/clones.json from the public WordPress JSON endpoint.

WordPress (thedesigntools.site) is the single source of truth. This script is
read-only: it fetches the curated list and generates a grouped README table.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

ENDPOINT = os.environ.get(
    "TDT_CLONES_ENDPOINT",
    "https://thedesigntools.site/wp-json/tdt/v1/clones",
)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")
DATA = os.path.join(ROOT, "data", "clones.json")


def md_escape(text):
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def main():
    req = urllib.request.Request(
        ENDPOINT,
        headers={"Accept": "application/json", "User-Agent": "rust-design-clones-readme-bot"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    clones = data.get("clones", [])
    by_app = {}
    for c in clones:
        app = c.get("original_app", {}).get("name", "Unknown app")
        by_app.setdefault(app, []).append(c)

    lines = []
    lines.append("# Rust design clones")
    lines.append("")
    lines.append("A **curated, closed list** of open-source clones of famous design apps — starting with projects written in Rust. **Only quality projects are listed.**")
    lines.append("")
    lines.append("We scan GitHub every two months and add or remove projects by hand against a fixed quality bar (canonical public repo, OSI license, active development, at least two contributors, release history, plus a human closeness check). There is no public submission form and no paid placement.")
    lines.append("")
    lines.append(f"- Live hub: {data.get('page', 'https://thedesigntools.site/clones/')}")
    lines.append(f"- How we choose: {data.get('how_it_works', 'https://thedesigntools.site/clones/how-it-works/')}")
    lines.append(f"- Machine-readable list (source of truth): {ENDPOINT}")
    lines.append(f"- Markdown briefing for agents: {data.get('page', 'https://thedesigntools.site/clones/').rstrip('/')}.md")
    lines.append("")
    lines.append("> Not affiliated with the original brands. Downloads and installs are at your own risk. Product names and trademarks belong to their owners.")
    lines.append("")
    lines.append(f"*Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from the live endpoint. Do not edit the tables by hand — update the site and let the workflow rebuild this file.*")
    lines.append("")

    if not by_app:
        lines.append("No projects are listed yet.")
    for app in sorted(by_app, key=lambda k: (-len(by_app[k]), k)):
        group = by_app[app]
        lines.append(f"## {app} clones ({len(group)})")
        lines.append("")
        lines.append("| Project | Language | License | Closeness | Quality | Contributors | Stars | Last push | Latest release | Repository |")
        lines.append("|---|---|---|---:|---:|---:|---:|---|---|---|")
        for c in group:
            lr = c.get("latest_release") or {}
            release = f"{lr.get('tag', '')} ({str(lr.get('published_at', ''))[:10]})".strip()
            lines.append(
                "| {name} | {lang} | {lic} | {close}/4 | {quality}/100 | {contributors} | {stars} | {push} | {release} | [{repo}]({url}) |".format(
                    name=md_escape(c.get("name")),
                    lang=md_escape(c.get("language")),
                    lic=md_escape(c.get("license")),
                    close=c.get("closeness", {}).get("score", 0),
                    quality=c.get("quality_score", 0),
                    contributors=c.get("contributors", 0),
                    stars=c.get("stars", 0),
                    push=str(c.get("pushed_at", ""))[:10],
                    release=md_escape(release),
                    repo=md_escape(c.get("repository")),
                    url=c.get("repository_url", ""),
                )
            )
        lines.append("")

    lines.extend([
        "## What the columns mean",
        "",
        "- **Closeness (0–4):** interface layout (1), matching menus/tools (1), opens original files (1), openly links to the original by name (1). A project needs at least 1 interface point.",
        "- **Quality (0–100):** contributors (35), activity (35), community/stars (15), maintenance (15). Stars never add closeness points.",
        "- **License / Latest release / Stars / Last push:** refreshed from the GitHub API by the site.",
        "- Formatted files are marked *claimed* or *tested* on the live site. Details and drawbacks live at the hub and tool-review links.",
        "",
        "## Contributing",
        "",
        "This list is curated, not open-submission. Corrections, takedown requests and project suggestions are welcome via the [issue form](.github/ISSUE_TEMPLATE/correction.yml). See [CONTRIBUTING.md](CONTRIBUTING.md).",
        "",
        "## License",
        "",
        "- Scripts and workflow: [MIT](LICENSE).",
        "- List data and README text: [CC BY 4.0](LICENSE-DATA).",
        "",
    ])

    with open(README, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"Wrote README.md ({len(clones)} projects) and data/clones.json")


if __name__ == "__main__":
    main()
