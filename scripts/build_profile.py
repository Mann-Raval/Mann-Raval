"""Generate a GitHub-compatible profile using Python's standard library only."""
import argparse
import html
import hashlib
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from terminal_dashboard import render
from contributions import fetch_contributions
from stats_dashboard import render_stats_dashboard

ROOT = Path(__file__).resolve().parents[1]


def text(x, y, value, size=16, color="#fff4df", weight="400"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" font-family="Consolas,monospace">'
            f'{html.escape(str(value))}</text>')


def svg(body, height, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" role="img" aria-label="{html.escape(title, quote=True)}">'
            f'<title>{html.escape(title)}</title>'
            f'<rect width="960" height="{height}" rx="4" fill="#352a40"/>' + body + '</svg>\n')


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-dashboard"}
    if os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    with urlopen(Request("https://api.github.com/" + path, headers=headers), timeout=30) as response:
        return json.load(response)


def fetch_stats(username):
    user = api(f"users/{username}")
    repos = []
    page = 1
    while True:
        batch = api(f"users/{username}/repos?per_page=100&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    original = [r for r in repos if not r["fork"]]
    language_bytes = Counter()
    for repo in original:
        language_bytes.update(api(f"repos/{username}/{repo['name']}/languages"))
    return {"username": username, "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "repos": user["public_repos"], "followers": user["followers"],
            "stars": sum(r["stargazers_count"] for r in original),
            "joined": user['created_at'][:10],
            "language_bytes": dict(language_bytes),
            "languages": dict(Counter(r["language"] for r in original if r["language"])),
            "contributions": fetch_contributions(username),
            "recent": [{"name": r['name'], "description": r['description'] or '',
                        "language": r['language'] or 'Mixed', "pushed": r['pushed_at'][:10]}
                       for r in sorted(original, key=lambda r: r['pushed_at'] or '', reverse=True)
                       if not r['archived'] and r['name'].lower() != username.lower()][:4]}


def build(config, stats):
    username = config["username"]
    base = f"https://github.com/{username}"
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    render(config, stats, assets)
    render_stats_dashboard(config, stats, assets)
    dashboard_version = hashlib.sha256((assets / 'dashboard.svg').read_bytes()).hexdigest()[:12]
    # One complete header; keep terminal.svg as a compatibility alias.
    header = (assets / 'terminal.svg').read_bytes()
    (assets / 'header.svg').write_bytes(header)
    header_version = hashlib.sha256(header).hexdigest()[:12]
    body = text(32, 42, "GITHUB / PUBLIC SNAPSHOT", 14, "#e5cdee", "600")
    if stats:
        for x, label, value in [(32, "Public repositories", stats["repos"]), (352, "Stars on original repos", stats["stars"]), (672, "Followers", stats["followers"])]:
            body += text(x, 104, value, 42, weight="700") + text(x, 136, label, 16, "#e9decd")
        languages = sorted(stats["languages"].items(), key=lambda pair: (-pair[1], pair[0]))
        body += text(32, 187, "Primary repo languages: " + " · ".join(f"{k} ({v})" for k, v in languages[:4]), 14, "#e0d4c6")
        body += text(32, 220, f"Updated {stats['updated']} UTC · Public data · Forks excluded from stars and languages", 12, "#d5cabc")
    else:
        body += text(32, 108, "Your next chapter starts with a commit.", 28, weight="600")
        body += text(32, 157, "Run the profile workflow to load your public GitHub stats.", 17, "#e9decd")
    (assets / "stats.svg").write_text(svg(body, 250, "Public GitHub statistics"), encoding="utf-8")
    activity = (stats or {}).get('contributions')
    streak = text(32, 40, 'CONTRIBUTION STREAK / GITHUB CALENDAR', 15, '#cbd39b')
    if activity:
        for x, label, value in [(32, 'Contributions in period', activity['total']),
                                (352, 'Current streak / days', activity['current']),
                                (672, 'Longest in period / days', activity['longest'])]:
            streak += text(x, 104, value, 42, '#e5cdee', '700') + text(x, 141, label, 15, '#e9decd')
        streak += text(32, 192, f"Calendar period: {activity['start']} to {activity['end']}", 13, '#e9decd')
        streak += text(32, 219, 'Includes GitHub contributions, not only commits. Today may still be in progress.', 12, '#d5cabc')
    else:
        streak += text(32, 110, 'Run the refresh workflow to load your contribution streak.', 17)
    (assets / 'streak.svg').write_text(svg(streak, 250, 'GitHub contribution streak'), encoding='utf-8')
    esc = html.escape
    badges = []
    badge_colors = ('594565', '565C38', '704B3B')
    for index, group in enumerate(config["stack_groups"]):
        images = []
        for label, logo, _ in group["items"]:
            query = urlencode({"style": "for-the-badge", "logo": logo, "logoColor": "FFF1D9",
                               "label": "", "message": label, "color": badge_colors[index % len(badge_colors)]})
            images.append(f'<img alt="{esc(label)}" src="https://img.shields.io/static/v1?{esc(query, quote=True)}" />')
        badges.append(f'<h3 align="center">{esc(group["name"])}</h3>\n<p align="center">' + '\n'.join(images) + '</p>')
    links = " &nbsp; / &nbsp; ".join(f'<a href="{esc(url, quote=True)}">{esc(label)}</a>' for label, url in config["links"].items())
    readme = f'''<!-- Generated from profile.json by scripts/build_profile.py. Edit the config, then rebuild. -->
<p align="center">
  <img src="assets/header.svg?v={header_version}" width="100%" alt="{esc(config['name'])} — {esc(' / '.join(config['roles']))}" />
</p>

<p align="center"><strong>{links} &nbsp; / &nbsp; <a href="{base}?tab=repositories">Repositories ↗</a></strong></p>

{config['about']}

## Toolkit

{'\n'.join(badges)}

## GitHub activity

<img src="assets/dashboard.svg?v={dashboard_version}" width="100%" alt="GitHub activity for {username} including streaks, contributions and languages" />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/github-snake-dark.svg" />
  <img alt="Snake moving across {username}'s contribution calendar" src="assets/github-snake.svg" width="100%" />
</picture>
'''
    (ROOT / "README.md").write_text(readme, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true", help="Refresh public statistics from GitHub")
    args = parser.parse_args()
    config = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", config["username"]):
        raise ValueError("Invalid GitHub username")
    cache = ROOT / "assets" / "stats.json"
    stats = None
    if args.fetch:
        stats = fetch_stats(config["username"])
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    elif cache.exists():
        stats = json.loads(cache.read_text(encoding="utf-8"))
        if stats.get("username") != config["username"]:
            stats = None
    build(config, stats)
    print("Generated README.md, assets/header.svg, and assets/stats.svg")


if __name__ == "__main__":
    main()
