"""Draws a year of GitHub contributions as northern lights.

Each point along the aurora is a week: the curtains reach higher in busy
weeks, rays hang down where there were more active days, and the whole sky
ripples and shimmers.
"""

import json
import math
import os
import random
import sys
import urllib.request

USERNAME = "anuraaggg"
OUT = "dist/aurora.svg"

WIDTH, HEIGHT = 900, 300
HORIZON = 250
LOW, HIGH = 175, 40  # aurora top edge for a quiet week vs the busiest week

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

# Curtains, back to front: colour at the top edge, colour lower down, height, opacity
CURTAINS = [
    ("#8a5cff", "#2fd6a8", 1.00, 0.35),
    ("#3fe0b0", "#1a9e8f", 0.80, 0.45),
    ("#b8ffd9", "#2fd68a", 0.75, 0.5),
]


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
    return [[max(0, int(r.gauss(2 + 3 * math.sin(i / 6), 4))) for _ in range(7)] for i in range(53)]


def smooth(values, passes=2):
    for _ in range(passes):
        values = [
            (values[max(i - 1, 0)] + 2 * values[i] + values[min(i + 1, len(values) - 1)]) / 4
            for i in range(len(values))
        ]
    return values


def curve(points):
    """Smooth path through points (Catmull-Rom as cubic Beziers)."""
    d = f"M{points[0][0]:.1f},{points[0][1]:.1f}"
    for i in range(len(points) - 1):
        p0 = points[max(i - 1, 0)]
        p1, p2 = points[i], points[i + 1]
        p3 = points[min(i + 2, len(points) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def curtain_path(xs, tops, scale, phase, depth):
    top = [(x, HORIZON - (HORIZON - t) * scale + 6 * math.sin(x / 70 + phase)) for x, t in zip(xs, tops)]
    bottom = [(x, y + depth + 10 * math.sin(x / 50 + phase * 1.3)) for x, y in reversed(top)]
    return curve(top) + " L" + curve(bottom)[1:] + " Z"


def render(weeks):
    r = random.Random(USERNAME)
    totals = smooth([sum(w) for w in weeks])
    actives = [sum(1 for c in w if c) for w in weeks]
    peak = max(totals) or 1
    n = len(weeks)
    xs = [-20 + i * (WIDTH + 40) / (n - 1) for i in range(n)]
    tops = [LOW - (LOW - HIGH) * math.sqrt(t / peak) for t in totals]

    parts = [
        f'<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg">',
        "<defs>",
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#02030a"/><stop offset="1" stop-color="#071a1f"/></linearGradient>',
        '<filter id="blur" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="7"/></filter>',
        '<filter id="soft"><feGaussianBlur stdDeviation="1.2"/></filter>',
    ]
    for i, (top_c, low_c, _, _) in enumerate(CURTAINS):
        parts.append(
            f'<linearGradient id="c{i}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{top_c}" stop-opacity="0"/>'
            f'<stop offset="0.25" stop-color="{top_c}" stop-opacity="0.9"/>'
            f'<stop offset="0.7" stop-color="{low_c}" stop-opacity="0.25"/>'
            f'<stop offset="1" stop-color="{low_c}" stop-opacity="0"/></linearGradient>'
        )
    parts += [
        '<linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#c8ffe6" stop-opacity="0"/>'
        '<stop offset="0.3" stop-color="#c8ffe6" stop-opacity="0.7"/>'
        '<stop offset="1" stop-color="#2fd68a" stop-opacity="0"/></linearGradient>',
        "</defs>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>',
    ]

    for _ in range(90):
        sx, sy = r.uniform(0, WIDTH), r.uniform(0, HORIZON - 10)
        op = r.uniform(0.15, 0.7)
        parts.append(
            f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r.uniform(0.3, 0.9):.2f}" fill="#ffffff" opacity="{op:.2f}">'
            f'<animate attributeName="opacity" values="{op:.2f};{op * 0.2:.2f};{op:.2f}" dur="{r.uniform(3, 8):.1f}s" repeatCount="indefinite"/>'
            "</circle>"
        )

    # Curtains ripple by morphing between shapes with shifted waves
    for i, (_, _, scale, op) in enumerate(CURTAINS):
        depth = 55 + 10 * i
        frames = [curtain_path(xs, tops, scale, i * 1.7 + k * 1.3, depth) for k in range(4)]
        values = ";".join(frames + [frames[0]])
        dur = 14 + i * 4
        parts.append(
            f'<path d="{frames[0]}" fill="url(#c{i})" opacity="{op}" filter="url(#blur)">'
            f'<animate attributeName="d" values="{values}" dur="{dur}s" repeatCount="indefinite" calcMode="spline" '
            f'keySplines="{";".join(["0.45 0 0.55 1"] * 4)}"/>'
            f'<animate attributeName="opacity" values="{op};{op * 0.6:.2f};{op}" dur="{dur * 0.7:.1f}s" repeatCount="indefinite"/>'
            "</path>"
        )

    # Rays hang from the front curtain, longer and brighter in weeks with more active days
    for x, t, active in zip(xs, tops, actives):
        if not active:
            continue
        for _ in range(max(1, active // 2)):
            rx = x + r.uniform(-8, 8)
            ry = HORIZON - (HORIZON - t) * CURTAINS[-1][2] + r.uniform(-6, 6)
            length = 25 + 12 * active + r.uniform(0, 20)
            op = 0.06 + 0.04 * active
            dur = r.uniform(2, 5)
            parts.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{r.uniform(1, 2.5):.1f}" height="{length:.0f}" '
                f'fill="url(#ray)" opacity="{op:.2f}" filter="url(#soft)">'
                f'<animate attributeName="opacity" values="{op:.2f};{op * 0.2:.2f};{op * 1.4:.2f};{op:.2f}" '
                f'dur="{dur:.1f}s" begin="{r.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
                "</rect>"
            )

    # Distant hills on the horizon
    hills = [(x, HORIZON - 14 - 10 * math.sin(x / 90) - 6 * math.sin(x / 33 + 1)) for x in range(-20, WIDTH + 40, 30)]
    parts.append(f'<path d="{curve(hills)} L{WIDTH + 20},{HEIGHT} L-20,{HEIGHT} Z" fill="#03080a"/>')
    parts.append(f'<rect x="0" y="{HORIZON}" width="{WIDTH}" height="{HEIGHT - HORIZON}" fill="#020506"/>')

    total = sum(sum(w) for w in weeks)
    parts.append(
        f'<text x="24" y="{HEIGHT - 16}" fill="#c8ffe6" fill-opacity="0.35" '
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
