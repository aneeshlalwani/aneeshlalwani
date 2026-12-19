#!/usr/bin/env python3
"""Build the GitHub activity panels from last year's contributions.

- assets/sections/activity.svg: contribution heatmap and three figures.
- assets/sections/insights.svg: activity overview (four axes, like GitHub's own chart) on the
  left and weekly rhythm (contributions by weekday) on the right.

Data comes from the GitHub GraphQL API, so a token is required:
    GITHUB_TOKEN=$(gh auth token) python3 scripts/build_activity.py
The daily workflow (.github/workflows/activity.yml) runs this and commits the result.
Private contributions are counted in the calendar when the profile's "include private
contributions" setting is on. GitHub splits only public activity into commits, PRs, issues and
reviews, so the overview uses that, on a log scale so small values stay visible.
"""
from __future__ import annotations

import json
import math
import os
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

from build_banner import AMBER, AMBER_DEEP, BG, INK, INK2, INK3, LINE, SURFACE2, USERNAME, font_face

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "sections" / "activity.svg"
OUT_INSIGHTS = ROOT / "assets" / "sections" / "insights.svg"
W, PAD = 900, 56
CELL, GAP = 11, 2.6
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
LEVEL_FILL = [SURFACE2, AMBER_DEEP, AMBER_DEEP, AMBER, AMBER]
LEVEL_OPACITY = [1, .35, .65, .8, 1]

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  totalCommitContributions totalIssueContributions totalPullRequestContributions
  totalPullRequestReviewContributions
  contributionCalendar { totalContributions weeks { contributionDays {
    date contributionCount contributionLevel } } } } } }"""

D8, D6, M5 = "'Manrope800',sans-serif", "'Manrope600',sans-serif", "'JetBrainsMono500',monospace"


def fetch_data() -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is not set (locally: GITHUB_TOKEN=$(gh auth token) ...)")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-activity"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]


def build(cc: dict) -> str:
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    total = cal["totalContributions"]
    active = sum(1 for d in days if d["contributionCount"])
    best = max(days, key=lambda d: d["contributionCount"])

    # Heatmap
    step = CELL + GAP
    gx = W - PAD - len(weeks) * step + GAP  # right-aligned to the card edge
    gy = 104
    cells, months, last_month = [], [], None
    for wi, week in enumerate(weeks):
        x = gx + wi * step
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and first.day <= 7 and wi < len(weeks) - 2:
            months.append(f'<text class="mono" x="{x:.1f}" y="{gy - 10}">{first.strftime("%b").upper()}</text>')
            last_month = first.month
        for d in week["contributionDays"]:
            wd = (date.fromisoformat(d["date"]).weekday() + 1) % 7  # Sunday first, like GitHub
            lv = LEVELS[d["contributionLevel"]]
            cells.append(f'<rect x="{x:.1f}" y="{gy + wd * step:.1f}" width="{CELL}" height="{CELL}" rx="2.5" '
                         f'fill="{LEVEL_FILL[lv]}" fill-opacity="{LEVEL_OPACITY[lv]}"/>')
    grid_bottom = gy + 7 * step - GAP
    for i, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        months.append(f'<text class="mono" x="{PAD}" y="{gy + i * step + 9.5:.1f}">{name}</text>')
    ly = grid_bottom + 26
    legend = [f'<text class="mono" x="{W - PAD - 5 * step - 40:.1f}" y="{ly + 9}" text-anchor="end">LESS</text>']
    for lv in range(5):
        legend.append(f'<rect x="{W - PAD - (5 - lv) * step - 32:.1f}" y="{ly}" width="{CELL}" height="{CELL}" rx="2.5" '
                      f'fill="{LEVEL_FILL[lv]}" fill-opacity="{LEVEL_OPACITY[lv]}"/>')
    legend.append(f'<text class="mono" x="{W - PAD}" y="{ly + 9}" text-anchor="end">MORE</text>')

    # Figures under the heatmap
    top = ly + 30
    figs = [
        (f"{total:,}", "CONTRIBUTIONS IN THE LAST YEAR"),
        (f"{active}", "ACTIVE DAYS"),
        (f"{best['contributionCount']}", f"BUSIEST DAY · {date.fromisoformat(best['date']).strftime('%d %b %Y').upper()}"),
    ]
    col = (W - 2 * PAD) / len(figs)
    fig_svg = []
    for i, (num, label) in enumerate(figs):
        x = PAD + i * col
        if i:
            fig_svg.append(f'<line x1="{x - 24:.1f}" y1="{top + 26}" x2="{x - 24:.1f}" y2="{top + 82}" stroke="{LINE}"/>')
        fig_svg.append(f'<text class="num" x="{x:.1f}" y="{top + 60}">{num}</text>'
                       f'<text class="mono" x="{x:.1f}" y="{top + 80}">{escape(label)}</text>')

    h = round(top + 112)
    mono_text = "ACTIVITYLESSMOREMONWEDFRI" + "JANFEBMARAPRMAYJUNJULAUGSEPOCTNOVDEC" + "".join(l for _, l in figs) + "0123456789"
    faces = (font_face("Manrope", 800, "".join(n for n, _ in figs) + "0123456789,")
             + font_face("JetBrainsMono", 500, mono_text))
    title = (f"GitHub activity for {USERNAME}: {total:,} contributions in the last year, "
             f"{active} active days, busiest day {best['contributionCount']} contributions.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t">
<title id="t">{escape(title)}</title>
<defs>
  <radialGradient id="glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({W + 40} {h}) scale(380 260)">
    <stop offset="0" stop-color="{AMBER_DEEP}" stop-opacity=".3"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="card"><rect width="{W}" height="{h}" rx="22"/></clipPath>
</defs>
<style>
  {faces}
  .label {{ font: 500 11px {M5}; fill: {INK3}; letter-spacing: .14em; }}
  .mono {{ font: 500 9.5px {M5}; fill: {INK3}; letter-spacing: .1em; }}
  .num {{ font: 800 30px {D8}; fill: {INK}; letter-spacing: -.03em; }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{h}" fill="{BG}"/>
  <rect width="{W}" height="{h}" fill="url(#glow)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="22" fill="none" stroke="{LINE}"/>
<text class="label" x="{PAD}" y="48">ACTIVITY</text>
<line x1="{PAD}" y1="66" x2="{W - PAD}" y2="66" stroke="{LINE}"/>
{"".join(months)}
{"".join(cells)}
{"".join(legend)}
<line x1="{PAD}" y1="{ly + 30}" x2="{W - PAD}" y2="{ly + 30}" stroke="{LINE}"/>
{"".join(fig_svg)}
</svg>
"""


def build_insights(cc: dict) -> str:
    h, half = 364, W / 2
    cy = 212

    # Left: activity overview. Log scale so a 4-PR month still shows next to 54 commits.
    split = [  # (name, value, direction: left/up/right/down)
        ("Commits", cc["totalCommitContributions"], (-1, 0)),
        ("Code review", cc["totalPullRequestReviewContributions"], (0, -1)),
        ("Issues", cc["totalIssueContributions"], (1, 0)),
        ("Pull requests", cc["totalPullRequestContributions"], (0, 1)),
    ]
    tot = sum(v for _, v, _ in split) or 1
    top = max(v for _, v, _ in split) or 1
    qx, r = half / 2, 74
    pts = []
    for name, v, (dx, dy) in split:
        k = math.log1p(v) / math.log1p(top)
        pts.append((qx + dx * r * k, cy + dy * r * k))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    q = [f'<line x1="{qx - r}" y1="{cy}" x2="{qx + r}" y2="{cy}" stroke="{LINE}" stroke-width="1.5"/>',
         f'<line x1="{qx}" y1="{cy - r}" x2="{qx}" y2="{cy + r}" stroke="{LINE}" stroke-width="1.5"/>']
    for f in (.5, 1):
        rr = r * f
        q.append(f'<polygon points="{qx - rr},{cy} {qx},{cy - rr} {qx + rr},{cy} {qx},{cy + rr}" fill="none" '
                 f'stroke="{LINE}" stroke-dasharray="2 4"/>')
    q.append(f'<polygon class="grow" points="{poly}" fill="{AMBER}" fill-opacity=".24" stroke="{AMBER}" '
             f'stroke-width="2" stroke-linejoin="round" style="transform-origin:{qx}px {cy}px"/>')
    for x, y in pts:
        q.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{BG}" stroke="{AMBER}" stroke-width="2"/>')
    for name, v, (dx, dy) in split:
        p = f"{round(v / tot * 100)}%"
        if dy:  # top / bottom
            y = cy + dy * (r + 18)
            py, ny = (y - 14, y) if dy < 0 else (y + 2, y + 16)
            q.append(f'<text class="qp" x="{qx}" y="{py}" text-anchor="middle">{p}</text>'
                     f'<text class="qn" x="{qx}" y="{ny}" text-anchor="middle">{name}</text>')
        else:
            x, anchor = qx + dx * (r + 14), ("end" if dx < 0 else "start")
            q.append(f'<text class="qp" x="{x}" y="{cy - 4}" text-anchor="{anchor}">{p}</text>'
                     f'<text class="qn" x="{x}" y="{cy + 12}" text-anchor="{anchor}">{name}</text>')

    # Right: weekly rhythm, contributions by weekday (private included).
    names = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    by_day = [0] * 7
    for w in cc["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            by_day[date.fromisoformat(d["date"]).weekday()] += d["contributionCount"]
    peak = max(by_day) or 1
    peak_i = by_day.index(peak)
    share = round(peak / (sum(by_day) or 1) * 100)
    rx, inner, length = half + half / 2, 30, 64
    bars = [f'<circle cx="{rx}" cy="{cy}" r="{inner + length}" fill="none" stroke="{LINE}" stroke-dasharray="2 4"/>',
            f'<circle cx="{rx}" cy="{cy}" r="{inner - 6}" fill="none" stroke="{LINE}"/>']
    for i, v in enumerate(by_day):
        a = math.radians(i * 360 / 7 - 90)
        ca, sa = math.cos(a), math.sin(a)
        L = max(length * v / peak, 2)
        x0, y0 = rx + ca * inner, cy + sa * inner
        x1, y1 = rx + ca * (inner + L), cy + sa * (inner + L)
        hot = i == peak_i
        bars.append(f'<line x1="{rx + ca * inner:.1f}" y1="{cy + sa * inner:.1f}" x2="{rx + ca * (inner + length):.1f}" '
                    f'y2="{cy + sa * (inner + length):.1f}" stroke="{SURFACE2}" stroke-width="15" stroke-linecap="round"/>')
        bars.append(f'<line class="bar" style="animation-delay:{.15 + i * .08:.2f}s" x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
                    f'stroke="{AMBER}" stroke-opacity="{1 if hot else .35 + .45 * v / peak:.2f}" stroke-width="15" stroke-linecap="round"/>')
        lr = inner + length + 20
        bars.append(f'<text class="day" x="{rx + ca * lr:.1f}" y="{cy + sa * lr + 3.5:.1f}" text-anchor="middle"'
                    f'{" style=" + chr(34) + "fill:" + AMBER + chr(34) if hot else ""}>{names[i]}</text>')
    bars.append(f'<text class="peak" x="{rx}" y="{cy + 5}" text-anchor="middle">{share}%</text>')

    caption_r = f"MOST ACTIVE ON {['MONDAYS','TUESDAYS','WEDNESDAYS','THURSDAYS','FRIDAYS','SATURDAYS','SUNDAYS'][peak_i]}"
    mono = "ACTIVITY OVERVIEWWEEKLY RHYTHM" + "".join(names)
    faces = (font_face("Manrope", 800, "0123456789%")
             + font_face("Manrope", 600, "".join(n for n, _, _ in split) + "0123456789%")
             + font_face("JetBrainsMono", 500, mono))
    title = ("Activity overview, public repos: " + ", ".join(f"{n} {round(v / tot * 100)}%" for n, v, _ in split)
             + f". Weekly rhythm: most active on {caption_r[15:].title()}, {share}% of contributions.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t">
<title id="t">{escape(title)}</title>
<defs>
  <radialGradient id="glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({rx} {cy}) scale(220 180)">
    <stop offset="0" stop-color="{AMBER_DEEP}" stop-opacity=".16"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="card"><rect width="{W}" height="{h}" rx="22"/></clipPath>
</defs>
<style>
  {faces}
  .label {{ font: 500 11px {M5}; fill: {INK3}; letter-spacing: .14em; }}
  .day {{ font: 500 10px {M5}; fill: {INK2}; letter-spacing: .08em; }}
  .qp {{ font: 800 15px {D8}; fill: {INK}; letter-spacing: -.02em; }}
  .qn {{ font: 600 11.5px {D6}; fill: {INK2}; }}
  .peak {{ font: 800 15px {D8}; fill: {INK}; letter-spacing: -.02em; }}
  .bar {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: draw .7s cubic-bezier(.65,0,.35,1) forwards; }}
  @keyframes draw {{ to {{ stroke-dashoffset: 0 }} }}
  .grow {{ animation: grow .9s cubic-bezier(.34,1.4,.64,1) both; }}
  @keyframes grow {{ from {{ transform: scale(0) }} to {{ transform: scale(1) }} }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{h}" fill="{BG}"/>
  <rect width="{W}" height="{h}" fill="url(#glow)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="22" fill="none" stroke="{LINE}"/>
<text class="label" x="{PAD}" y="48">ACTIVITY OVERVIEW</text>
<text class="label" x="{half + 28}" y="48">WEEKLY RHYTHM</text>
<line x1="{PAD}" y1="66" x2="{W - PAD}" y2="66" stroke="{LINE}"/>
<line x1="{half}" y1="66" x2="{half}" y2="{h - 28}" stroke="{LINE}"/>
{"".join(q)}
{"".join(bars)}
</svg>
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cc = fetch_data()
    OUT.write_text(build(cc))
    OUT_INSIGHTS.write_text(build_insights(cc))
    print(f"wrote {OUT} and {OUT_INSIGHTS}")


if __name__ == "__main__":
    main()
