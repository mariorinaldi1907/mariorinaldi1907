"""Draw the GitHub stats and top languages cards for the profile README.

Uses only the Python standard library and public GitHub data.
"""
import json
import os
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path

USER = "mariorinaldi1907"
HIDE = {"Jupyter Notebook", "HTML", "CSS", "Makefile", "CMake", "Shell"}
# Python-Lab is filled by an automated job, so its size would swamp the hand-written projects.
SKIP_LANGUAGES = {"Python-Lab"}
OUT = Path(__file__).resolve().parent.parent / "assets"
BG, TITLE, ACCENT, TEXT = "#0d1117", "#ff7e5f", "#ffb347", "#c9d1d9"
COLORS = {
    "Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "C++": "#f34b7d",
    "C": "#8b949e", "Java": "#b07219", "Shell": "#89e051", "PLpgSQL": "#336790",
    "CMake": "#DA3434", "EJS": "#a91e50", "Objective-C++": "#6866fb", "Dockerfile": "#4d7f99",
}
SPARE = ["#ff7e5f", "#ffb347", "#7ee787", "#a5d6ff", "#d2a8ff", "#79c0ff", "#ffa198", "#56d4dd"]


def get(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def count(kind, query):
    return get(f"/search/{kind}?per_page=1&q={urllib.parse.quote(query)}")["total_count"]


def collect():
    repos, page = [], 1
    while True:
        batch = get(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    # Public repos only, so a private repo's languages can never appear.
    repos = [r for r in repos if not r["fork"] and not r["private"]]
    langs = {}
    for r in repos:
        if r["name"] in SKIP_LANGUAGES:
            continue
        for name, size in get(f"/repos/{r['full_name']}/languages").items():
            if name not in HIDE:
                langs[name] = langs.get(name, 0) + size
    return build_stats(repos, count("commits", f"author:{USER}"), langs, get(f"/users/{USER}")), langs


def build_stats(repos, commits, langs, user):
    stars = sum(r["stargazers_count"] for r in repos)
    return [
        ("Public repositories", f"{len(repos):,}"),
        ("Commits", f"{commits:,}"),
        ("Stars earned", f"{stars:,}") if stars else ("Languages used", str(len(langs))),
        ("On GitHub since", user["created_at"][:4]),
    ]


def card(width, title, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="170" viewBox="0 0 {width} 170" '
        f'role="img" aria-label="{escape(title)}" font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif">'
        f'<rect width="{width}" height="170" rx="10" fill="{BG}"/>'
        f'<text x="24" y="34" font-size="18" font-weight="600" fill="{TITLE}">{escape(title)}</text>{body}</svg>\n'
    )


def stats_card(stats):
    rows = ""
    for i, (label, value) in enumerate(stats):
        y = 66 + i * 27
        rows += (
            f'<circle cx="29" cy="{y - 5}" r="4" fill="{ACCENT}"/>'
            f'<text x="44" y="{y}" font-size="14" fill="{TEXT}">{escape(label)}</text>'
            f'<text x="336" y="{y}" font-size="14" font-weight="700" fill="#ffffff" text-anchor="end">{escape(value)}</text>'
        )
    return card(360, "GitHub stats", rows)


def languages_card(langs):
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:8]
    total = sum(size for _, size in top) or 1
    x, bar, keys = 24.0, "", ""
    for i, (name, size) in enumerate(top):
        share = size / total
        colour = COLORS.get(name, SPARE[i])
        bar += f'<rect x="{x:.1f}" y="50" width="{share * 312:.1f}" height="9" fill="{colour}"/>'
        x += share * 312
        kx, ky = 24 + (i % 2) * 160, 84 + (i // 2) * 23
        keys += (
            f'<circle cx="{kx + 5}" cy="{ky - 4}" r="5" fill="{colour}"/>'
            f'<text x="{kx + 17}" y="{ky}" font-size="12.5" fill="{TEXT}">{escape(name)} {share:.1%}</text>'
        )
    clip = '<clipPath id="r"><rect x="24" y="50" width="312" height="9" rx="4.5"/></clipPath>'
    return card(360, "Top languages", f'{clip}<g clip-path="url(#r)">{bar}</g>{keys}')


if __name__ == "__main__":
    stats, langs = collect()
    OUT.mkdir(exist_ok=True)
    (OUT / "stats.svg").write_text(stats_card(stats), encoding="utf-8")
    (OUT / "languages.svg").write_text(languages_card(langs), encoding="utf-8")
    print(stats, langs)
