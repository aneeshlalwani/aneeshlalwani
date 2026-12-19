#!/usr/bin/env python3
"""Build the README's middle panels (assets/sections/*.svg) in the After Dark theme.

Panels, top to bottom: intro, stack. They sit between the banner
and the CTA, and share their card treatment so the page reads as one piece.

Usage: python3 scripts/build_sections.py
Brand icons come from simple-icons (CC0) and are cached in scripts/.icons/.
"""
from __future__ import annotations

import re
from html import escape
from pathlib import Path
from urllib.error import HTTPError

from build_banner import (AMBER, AMBER_DEEP, BG, INK, INK2, INK3, LINE,
                          fetch, font_face, text_width)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "sections"
ICON_CACHE = Path(__file__).resolve().parent / ".icons"
SIMPLE_ICONS = "https://cdn.jsdelivr.net/npm/simple-icons@{}/icons/{}.svg"
SIMPLE_ICONS_VERSION = "16.41.0"
W, PAD = 900, 56

# ---- Copy -------------------------------------------------------------------

INTRO_SUB = ("I'm an AI Automation Engineer focused on building smarter ways for businesses to work. "
             "I build AI agents and automated workflows that help businesses scale without growing their "
             "back office. I also work with Shopify and e-commerce, bringing technology and business needs "
             "together to solve practical problems.")


# (group, [(name, simple-icons slug)])
STACK = [
    ("AI", [("Claude", "claude"), ("ChatGPT", "openai@13"), ("Gemini", "googlegemini"),
            ("Perplexity", "perplexity"), ("MCP", "modelcontextprotocol")]),
    ("AUTOMATE", [("n8n", "n8n"), ("Make", "make"), ("Zapier", "zapier")]),
    ("ECOMMERCE", [("Shopify", "shopify")]),
    ("BUILD", [("Next.js", "nextdotjs"), ("TypeScript", "typescript"), ("Python", "python"),
               ("PostgreSQL", "postgresql"), ("Cloudflare", "cloudflare")]),
]


D8, D6, M5 = "'Manrope800',sans-serif", "'Manrope600',sans-serif", "'JetBrainsMono500',monospace"

# ---- Shared card ------------------------------------------------------------


def card(h: int, label: str, faces: str, css: str, body: str, glow: tuple[float, float]) -> str:
    gx, gy = glow
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t">
<title id="t">{escape(label)}</title>
<defs>
  <radialGradient id="glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({gx} {gy}) scale(380 240)">
    <stop offset="0" stop-color="{AMBER_DEEP}" stop-opacity=".32"/><stop offset=".6" stop-color="{AMBER_DEEP}" stop-opacity=".06"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>
    <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .05 0"/>
  </filter>
  <clipPath id="card"><rect width="{W}" height="{h}" rx="22"/></clipPath>
</defs>
<style>
  {faces}
  .label {{ font: 500 11px {M5}; fill: {INK3}; letter-spacing: .14em; }}
  .breathe {{ animation: breathe 7s cubic-bezier(.65,0,.35,1) infinite alternate; }}
  @keyframes breathe {{ from {{ opacity: .6 }} to {{ opacity: 1 }} }}
{css}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{h}" fill="{BG}"/>
  <rect class="breathe" width="{W}" height="{h}" fill="url(#glow)"/>
  <rect width="{W}" height="{h}" filter="url(#grain)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="22" fill="none" stroke="{LINE}"/>
{body}
</svg>
"""


def faces_for(d8: str = "", d6: str = "", m5: str = "") -> str:
    out = []
    if d8:
        out.append(font_face("Manrope", 800, d8))
    if d6:
        out.append(font_face("Manrope", 600, d6))
    if m5:
        out.append(font_face("JetBrainsMono", 500, m5))
    return "".join(out)


# ---- Panels -----------------------------------------------------------------


def wrap(text: str, family: str, weight: int, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(family, weight, trial, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def intro() -> str:
    size, lead = 14, 23
    lines = wrap(INTRO_SUB, "Manrope", 600, size, W - 2 * PAD - 60)
    y0 = 100
    h = round(y0 + lead * (len(lines) - 1) + 38)
    css = f"""  .sub {{ font: 600 {size}px {D6}; fill: {INK2}; }}"""
    sub = "".join(f'<text class="sub" x="{PAD}" y="{y0 + k * lead}">{escape(l)}</text>' for k, l in enumerate(lines))
    body = (f'<text class="label" x="{PAD}" y="48">ABOUT</text>'
            f'<line x1="{PAD}" y1="66" x2="{W - PAD}" y2="66" stroke="{LINE}"/>' + sub)
    label = f"About. {INTRO_SUB}"
    return card(h, label, faces_for("", INTRO_SUB, "ABOUT"), css, body, (W - 60, -40))


def icon_paths(slug: str) -> list[str]:
    ICON_CACHE.mkdir(exist_ok=True)
    # "slug@version" pins an older release, for logos later removed from simple-icons (OpenAI).
    name, _, version = slug.partition("@")
    f = ICON_CACHE / f"{name}{'@' + version if version else ''}.svg"
    if not f.exists():
        try:
            f.write_bytes(fetch(SIMPLE_ICONS.format(version or SIMPLE_ICONS_VERSION, name)))
        except HTTPError as e:
            if e.code != 404:
                raise
            f.write_text("")  # brand not in simple-icons: shown as a wordmark instead
    return re.findall(r'\bd="([^"]+)"', f.read_text())


def stack() -> str:
    top, row, size, col0, step = 66, 88, 26, 220, 126
    h = top + row * len(STACK) + 6
    css = f"""  .name {{ font: 600 12px {D6}; fill: {INK2}; }}
  .word {{ font: 800 17px {D8}; fill: {INK}; letter-spacing: -.03em; }}"""
    parts = [f'<text class="label" x="{PAD}" y="48">STACK</text>']
    names = bold = ""
    for i, (group, tools) in enumerate(STACK):
        y = top + i * row
        mid = y + row / 2
        parts.append(f'<line x1="{PAD}" y1="{y}" x2="{W - PAD}" y2="{y}" stroke="{LINE}"/>')
        parts.append(f'<text class="label" x="{PAD}" y="{mid + 4}" style="fill:{INK2}">{group}</text>')
        for j, (name, slug) in enumerate(tools):
            cx = col0 + j * step + step / 2
            paths = "".join(f'<path d="{d}"/>' for d in icon_paths(slug))
            if paths:
                parts.append(f'<g transform="translate({cx - size / 2} {mid - 24}) scale({size / 24})" fill="{INK}">{paths}</g>'
                             f'<text class="name" x="{cx}" y="{mid + 26}" text-anchor="middle">{escape(name)}</text>')
            else:
                parts.append(f'<text class="word" x="{cx}" y="{mid + 6}" text-anchor="middle">{escape(name)}</text>')
                bold += name
            names += name
    groups = "".join(g for g, _ in STACK) + "STACK"
    label = "Stack. " + " ".join(f"{g.title()}: {', '.join(n for n, _ in t)}." for g, t in STACK)
    return card(h, label, faces_for(bold, names, groups), css, "".join(parts), (-40, h))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in [("intro", intro), ("stack", stack)]:
        (OUT / f"{name}.svg").write_text(fn())
    print(f"wrote 2 panels to {OUT}")


if __name__ == "__main__":
    main()
