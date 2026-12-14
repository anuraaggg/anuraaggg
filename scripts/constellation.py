"""Draws a year of GitHub contributions as twelve constellations, one per month.

Every star is a day I committed, brighter for more commits. Each month's stars
are joined into a constellation that draws itself in, and today's star pulses.
"""

import json
import math
import os
import random
import sys
import urllib.request
from datetime import date, timedelta

USERNAME = "anuraaggg"
OUT = "dist/constellation.svg"

WIDTH, HEIGHT = 900, 300
SPREAD = 46  # how far a month's stars wander from its centre
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { contributionCount date } }
      }
    }
  }
}
"""


def fetch_days():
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
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def sample_days():
    r = random.Random(7)
    today = date.today()
    return [((today - timedelta(days=i)).isoformat(), max(0, int(r.gauss(1, 4)))) for i in range(365, -1, -1)]


def tree(points):
    """Minimum spanning tree, so each month reads as one connected figure."""
    if len(points) < 2:
        return []
    joined, edges = {0}, []
    while len(joined) < len(points):
        a, b = min(
            ((i, j) for i in joined for j in range(len(points)) if j not in joined),
            key=lambda e: math.dist(points[e[0]], points[e[1]]),
        )
        joined.add(b)
        edges.append((a, b))
    return edges


def render(days):
    today = days[-1][0]
    total = sum(c for _, c in days)

    # Group active days by month, oldest month first
    months = {}
    for d, c in days:
        months.setdefault(d[:7], [])
        if c:
            months[d[:7]].append((d, c))
    keys = sorted(months)[-12:]

    cols, rows = 6, 2
    cell_w, cell_h = WIDTH / cols, (HEIGHT - 40) / rows
    parts = [
        f'<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg">',
        '<defs><radialGradient id="halo"><stop offset="0" stop-color="#ffffff" stop-opacity="0.9"/>'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient></defs>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#000000"/>',
    ]

    # Faint dust in the background
    r = random.Random(USERNAME)
    for _ in range(70):
        op = r.uniform(0.05, 0.2)
        parts.append(
            f'<circle cx="{r.uniform(0, WIDTH):.1f}" cy="{r.uniform(0, HEIGHT):.1f}" r="0.5" fill="#ffffff" opacity="{op:.2f}">'
            f'<animate attributeName="opacity" values="{op:.2f};0.02;{op:.2f}" dur="{r.uniform(4, 9):.1f}s" repeatCount="indefinite"/>'
            "</circle>"
        )

    for m, key in enumerate(keys):
        col, row = m % cols, m // cols
        cx = cell_w * (col + 0.5)
        cy = 6 + cell_h * (row + 0.5)
        stars = []
        for d, c in months[key]:
            sr = random.Random(d)
            angle, dist = sr.uniform(0, 2 * math.pi), SPREAD * math.sqrt(sr.random())
            stars.append((cx + dist * math.cos(angle) * 1.3, cy + dist * math.sin(angle) * 0.8, c, d))

        delay = 0.3 + m * 0.25
        for a, b in tree([(x, y) for x, y, _, _ in stars]):
            (x1, y1), (x2, y2) = stars[a][:2], stars[b][:2]
            length = math.dist((x1, y1), (x2, y2))
            parts.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#ffffff" stroke-opacity="0.14" '
                f'stroke-width="0.6" stroke-dasharray="{length:.1f}" stroke-dashoffset="{length:.1f}">'
                f'<animate attributeName="stroke-dashoffset" from="{length:.1f}" to="0" dur="1.6s" begin="{delay:.2f}s" fill="freeze"/>'
                "</line>"
            )

        for x, y, c, d in stars:
            sr = random.Random(d + "twinkle")
            size = min(2.4, 0.7 + 0.35 * math.sqrt(c))
            op = min(1, 0.35 + 0.12 * c)
            dur = sr.uniform(3, 7)
            if d == today:
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="url(#halo)">'
                    '<animate attributeName="r" values="3;12;3" dur="2.4s" repeatCount="indefinite"/>'
                    '<animate attributeName="opacity" values="0.6;0;0.6" dur="2.4s" repeatCount="indefinite"/>'
                    "</circle>"
                )
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size:.2f}" fill="#ffffff" opacity="{op:.2f}">'
                f'<animate attributeName="opacity" values="{op:.2f};{op * 0.35:.2f};{op:.2f}" dur="{dur:.1f}s" '
                f'begin="{-sr.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
                "</circle>"
            )

        month_name = MONTHS[int(key[5:]) - 1]
        parts.append(
            f'<text x="{cx:.1f}" y="{cy + SPREAD + 12:.1f}" text-anchor="middle" fill="#ffffff" fill-opacity="0.22" '
            f'font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="9" letter-spacing="2">{month_name}</text>'
        )

    # A shooting star once every 11 seconds
    parts.append(
        '<g opacity="0"><line x1="-50" y1="0" x2="0" y2="0" stroke="#ffffff" stroke-opacity="0.6" stroke-width="0.8"/>'
        '<animateTransform attributeName="transform" type="translate" values="620 10;820 75;820 75" keyTimes="0;0.08;1" '
        'dur="11s" begin="3s" repeatCount="indefinite"/>'
        '<animateTransform attributeName="transform" type="rotate" values="18" dur="11s" begin="3s" repeatCount="indefinite" additive="sum"/>'
        '<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.03;0.08;1" dur="11s" begin="3s" repeatCount="indefinite"/></g>'
    )

    parts.append(
        f'<text x="{WIDTH / 2}" y="{HEIGHT - 10}" text-anchor="middle" fill="#ffffff" fill-opacity="0.3" '
        f'font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="9" letter-spacing="2">'
        f"{total} CONTRIBUTIONS · {sum(1 for _, c in days if c)} DAYS</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts)


if __name__ == "__main__":
    days = sample_days() if "--sample" in sys.argv else fetch_days()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(days))
    print(f"Wrote {OUT}")
