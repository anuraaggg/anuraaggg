"""Draws the repos I've been building as a row of lava lamps.

One lamp per repo from the last year. More commits means more wax in the
lamp, and the more recently I committed, the faster the wax moves. Lamps
I haven't touched in a while cool down and dim.
"""

import json
import math
import os
import random
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape

USERNAME = "anuraaggg"
OUT = "dist/lava.svg"
MAX_LAMPS = 5

WIDTH, HEIGHT = 900, 320
GLASS_TOP, GLASS_BOTTOM = 52, 250

COLOURS = [
    ("#ff6a3d", "#ffb36b"),
    ("#ff3d8b", "#ff9ac4"),
    ("#2fd6c4", "#9dfff0"),
    ("#8a5cff", "#c7b1ff"),
    ("#c6f23d", "#ecffa6"),
]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      commitContributionsByRepository(maxRepositories: 25) {
        repository { name isPrivate }
        contributions(first: 1, orderBy: {field: OCCURRED_AT, direction: DESC}) {
          totalCount
          nodes { occurredAt }
        }
      }
    }
  }
}
"""


def fetch_repos():
    body = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as res:
        data = json.load(res)
    now = datetime.now(timezone.utc)
    repos = []
    for item in data["data"]["user"]["contributionsCollection"]["commitContributionsByRepository"]:
        repo = item["repository"]
        if repo["isPrivate"] or repo["name"] == USERNAME:
            continue
        nodes = item["contributions"]["nodes"]
        last = datetime.fromisoformat(nodes[0]["occurredAt"].replace("Z", "+00:00")) if nodes else now
        repos.append((repo["name"], item["contributions"]["totalCount"], (now - last).days))
    # Most recently touched first, then the busiest
    repos.sort(key=lambda r: (r[2], -r[1]))
    return repos[:MAX_LAMPS]


def sample_repos():
    return [("CourtConverge", 84, 1), ("HireWise", 52, 6), ("VaultLink", 31, 20), ("StandupAI", 18, 45), ("LeetNote", 9, 120)]


def lamp(i, cx, name, commits, days, peak, r):
    wax, light = COLOURS[i % len(COLOURS)]
    warmth = max(0.15, 1 / (1 + days / 20))  # cools down when untouched
    top_w, mid_w, bot_w = 26, 52, 40
    mid_y = GLASS_TOP + (GLASS_BOTTOM - GLASS_TOP) * 0.72
    glass = (
        f"M{cx - top_w},{GLASS_TOP} L{cx + top_w},{GLASS_TOP} "
        f"Q{cx + mid_w + 4},{mid_y - 40} {cx + mid_w},{mid_y} "
        f"L{cx + bot_w},{GLASS_BOTTOM} L{cx - bot_w},{GLASS_BOTTOM} "
        f"L{cx - mid_w},{mid_y} Q{cx - mid_w - 4},{mid_y - 40} {cx - top_w},{GLASS_TOP} Z"
    )
    out = [
        f'<ellipse cx="{cx}" cy="{mid_y}" rx="95" ry="130" fill="url(#glow{i})" opacity="{0.55 * warmth:.2f}"/>',
        f'<clipPath id="glass{i}"><path d="{glass}"/></clipPath>',
        f'<path d="{glass}" fill="url(#liquid{i})" opacity="{0.3 + 0.7 * warmth:.2f}"/>',
        f'<g clip-path="url(#glass{i})"><g filter="url(#goo)" fill="{wax}" opacity="{0.55 + 0.45 * warmth:.2f}">',
        # Pools of wax resting at the bottom and top
        f'<ellipse cx="{cx}" cy="{GLASS_BOTTOM + 4}" rx="{bot_w + 6}" ry="16"/>',
        f'<ellipse cx="{cx}" cy="{GLASS_TOP - 4}" rx="{top_w}" ry="6"/>',
    ]

    blobs = 2 + round(6 * math.sqrt(commits / peak))
    slowness = 1 + days / 7
    for _ in range(blobs):
        rad = r.uniform(9, 17)
        x = cx + r.uniform(-20, 20)
        low, high = GLASS_BOTTOM - 4, GLASS_TOP + 22
        dur = min(90, r.uniform(9, 16) * slowness)
        begin = -r.uniform(0, dur)
        sway = r.uniform(6, 14)
        out.append(
            f'<circle cx="{x:.1f}" cy="{low}" r="{rad:.1f}">'
            f'<animate attributeName="cy" values="{low};{high};{low}" dur="{dur:.1f}s" begin="{begin:.1f}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"/>'
            f'<animate attributeName="cx" values="{x:.1f};{x + sway:.1f};{x - sway:.1f};{x:.1f}" dur="{dur * 0.8:.1f}s" '
            f'begin="{begin:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="r" values="{rad:.1f};{rad * 0.75:.1f};{rad:.1f}" dur="{dur:.1f}s" '
            f'begin="{begin:.1f}s" repeatCount="indefinite"/>'
            "</circle>"
        )
    out.append("</g></g>")

    # Glass shine, cap and base
    out += [
        f'<path d="M{cx - top_w + 8},{GLASS_TOP + 10} Q{cx - mid_w + 4},{mid_y - 30} {cx - mid_w + 10},{mid_y + 10}" '
        f'stroke="#ffffff" stroke-opacity="0.18" stroke-width="3" fill="none" stroke-linecap="round"/>',
        f'<path d="{glass}" fill="none" stroke="{light}" stroke-opacity="0.25"/>',
        f'<path d="M{cx - 14},{GLASS_TOP - 26} L{cx + 14},{GLASS_TOP - 26} L{cx + top_w + 2},{GLASS_TOP} '
        f'L{cx - top_w - 2},{GLASS_TOP} Z" fill="url(#metal)"/>',
        f'<path d="M{cx - bot_w - 2},{GLASS_BOTTOM} L{cx + bot_w + 2},{GLASS_BOTTOM} L{cx + bot_w + 16},{GLASS_BOTTOM + 34} '
        f'L{cx - bot_w - 16},{GLASS_BOTTOM + 34} Z" fill="url(#metal)"/>',
        f'<text x="{cx}" y="{GLASS_BOTTOM + 56}" text-anchor="middle" fill="{light}" fill-opacity="{0.4 + 0.4 * warmth:.2f}" '
        f'font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11">{escape(name)}</text>',
    ]
    return out


def render(repos):
    r = random.Random(USERNAME)
    peak = max((c for _, c, _ in repos), default=1) or 1
    spacing = WIDTH / max(len(repos), 1)

    defs = [
        '<filter id="goo" x="-50%" y="-50%" width="200%" height="200%">'
        '<feGaussianBlur stdDeviation="6"/>'
        '<feColorMatrix values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 22 -10"/></filter>',
        '<linearGradient id="metal" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#2a2a30"/><stop offset="0.45" stop-color="#6b6b74"/>'
        '<stop offset="1" stop-color="#1c1c21"/></linearGradient>',
    ]
    for i in range(len(repos)):
        wax, light = COLOURS[i % len(COLOURS)]
        defs.append(
            f'<radialGradient id="glow{i}"><stop offset="0" stop-color="{wax}" stop-opacity="0.35"/>'
            f'<stop offset="1" stop-color="{wax}" stop-opacity="0"/></radialGradient>'
        )
        defs.append(
            f'<linearGradient id="liquid{i}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{wax}" stop-opacity="0.08"/>'
            f'<stop offset="1" stop-color="{wax}" stop-opacity="0.3"/></linearGradient>'
        )

    parts = [
        f'<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg">',
        "<defs>", *defs, "</defs>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#07070a"/>',
    ]
    for i, (name, commits, days) in enumerate(repos):
        parts += lamp(i, round(spacing * (i + 0.5)), name, commits, days, peak, r)
    parts.append("</svg>")
    return "\n".join(parts)


if __name__ == "__main__":
    repos = sample_repos() if "--sample" in sys.argv else fetch_repos()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(repos))
    print(f"Wrote {OUT}: {', '.join(name for name, _, _ in repos)}")
