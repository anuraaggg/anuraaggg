"""Draws a year of GitHub contributions as a city skyline at night.

Each building is a week: taller means more commits that week, and more lit
windows mean more days with commits. Windows flicker and a shooting star
crosses the sky now and then.
"""

import json
import math
import os
import random
import sys
import urllib.request

USERNAME = "anuraaggg"
OUT = "dist/skyline.svg"

WIDTH, HEIGHT = 900, 280
GROUND = HEIGHT - 24
MIN_H, MAX_H = 18, 190
SIDE = 24
GAP = 3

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


def fetch_weeks():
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
    return [[d["contributionCount"] for d in w["contributionDays"]] for w in weeks]


def sample_weeks():
    r = random.Random(7)
    return [[max(0, int(r.gauss(3, 4))) for _ in range(7)] for _ in range(53)]


def building(x, w, week, peak, r):
    total = sum(week)
    active = sum(1 for c in week if c)
    h = MIN_H + (MAX_H - MIN_H) * math.sqrt(total / peak) if peak else MIN_H
    h = round(h)
    top = GROUND - h
    shade = 0.10 + 0.08 * (total / peak if peak else 0)
    out = [f'<rect x="{x}" y="{top}" width="{w}" height="{h}" fill="#ffffff" fill-opacity="{shade:.3f}"/>']

    # A few tall buildings get an antenna with a blinking light
    if h > MAX_H * 0.7 and r.random() < 0.5:
        ax = x + w // 2
        out.append(f'<line x1="{ax}" y1="{top}" x2="{ax}" y2="{top - 10}" stroke="#ffffff" stroke-opacity="0.25"/>')
        out.append(
            f'<circle cx="{ax}" cy="{top - 10}" r="1.3" fill="#ff6b6b">'
            f'<animate attributeName="opacity" values="1;0.1;1" dur="{r.uniform(1.5, 2.5):.2f}s" repeatCount="indefinite"/>'
            "</circle>"
        )

    lit_chance = active / 7
    for wy in range(top + 5, GROUND - 4, 7):
        for wx in (x + 3, x + w - 6):
            if r.random() >= lit_chance:
                continue
            op = r.uniform(0.55, 0.95)
            win = f'<rect x="{wx}" y="{wy}" width="3" height="3" fill="#ffe9b0" opacity="{op:.2f}"'
            if r.random() < 0.12:
                dur = r.uniform(4, 12)
                begin = r.uniform(0, dur)
                win += (
                    f'><animate attributeName="opacity" values="{op:.2f};{op:.2f};0.05;{op:.2f}" '
                    f'keyTimes="0;0.7;0.8;1" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/></rect>'
                )
            else:
                win += "/>"
            out.append(win)
    return out


def render(weeks):
    r = random.Random(USERNAME)
    peak = max((sum(w) for w in weeks), default=0)
    bw = (WIDTH - 2 * SIDE - GAP * (len(weeks) - 1)) / len(weeks)
    w = max(6, int(bw))

    parts = [
        f'<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg">',
        "<defs>",
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#000000"/><stop offset="1" stop-color="#14141a"/></linearGradient>',
        '<linearGradient id="trail" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#ffffff"/></linearGradient>',
        "</defs>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>',
    ]

    for _ in range(60):
        sx, sy = r.uniform(0, WIDTH), r.uniform(0, GROUND - MAX_H)
        op = r.uniform(0.1, 0.5)
        parts.append(
            f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r.uniform(0.4, 1):.2f}" fill="#ffffff" opacity="{op:.2f}">'
            f'<animate attributeName="opacity" values="{op:.2f};{op * 0.2:.2f};{op:.2f}" dur="{r.uniform(3, 7):.1f}s" repeatCount="indefinite"/>'
            "</circle>"
        )

    # Shooting star: crosses in the first ~1.2s of every 9s
    parts.append(
        '<g opacity="0">'
        '<line x1="-60" y1="0" x2="0" y2="0" stroke="url(#trail)" stroke-width="1.5" stroke-linecap="round"/>'
        '<circle cx="0" cy="0" r="1.6" fill="#ffffff"/>'
        '<animateTransform attributeName="transform" type="translate" '
        'values="180 20;560 140;560 140" keyTimes="0;0.13;1" dur="9s" repeatCount="indefinite" additive="replace"/>'
        '<animateTransform attributeName="transform" type="rotate" values="17.5" dur="9s" repeatCount="indefinite" additive="sum"/>'
        '<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.06;0.13;1" dur="9s" repeatCount="indefinite"/>'
        "</g>"
    )

    for i, week in enumerate(weeks):
        x = round(SIDE + i * (bw + GAP))
        parts.extend(building(x, w, week, peak, r))

    parts.append(f'<rect x="0" y="{GROUND}" width="{WIDTH}" height="{HEIGHT - GROUND}" fill="#0a0a0d"/>')
    parts.append(f'<line x1="0" y1="{GROUND}" x2="{WIDTH}" y2="{GROUND}" stroke="#ffffff" stroke-opacity="0.12"/>')

    total = sum(sum(w) for w in weeks)
    parts.append(
        f'<text x="{SIDE}" y="{HEIGHT - 8}" fill="#ffffff" fill-opacity="0.35" '
        f'font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10">'
        f"{total} contributions in the last year</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts)


if __name__ == "__main__":
    weeks = sample_weeks() if "--sample" in sys.argv else fetch_weeks()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(weeks))
    print(f"Wrote {OUT}: {len(weeks)} weeks")
