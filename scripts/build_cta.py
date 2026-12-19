#!/usr/bin/env python3
"""Build the closing call-to-action panel (assets/cta.svg) to bookend the banner.

Usage: python3 scripts/build_cta.py
"""
from __future__ import annotations

from html import escape
from pathlib import Path

from build_banner import AMBER, AMBER_DEEP, BG, INK, LINE, font_face, text_width

ROOT = Path(__file__).resolve().parent.parent
W, H = 900, 160

# TODO: placeholder copy, replace with real details.
LINE_1 = "Have an idea?"
LINE_2 = "Let's talk."
BUTTON = "Book a call"


def build() -> str:
    faces = (font_face("Manrope", 800, LINE_1 + LINE_2)
             + font_face("Manrope", 700, BUTTON))
    D8, D7 = "'Manrope800',sans-serif", "'Manrope700',sans-serif"
    bw, bh = round(text_width("Manrope", 700, BUTTON, 17) + 74), 54
    bx, by = W - 56 - bw, (H - bh) / 2
    ax = bx + bw - 30  # arrow position
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(LINE_1)} {escape(LINE_2)} {escape(BUTTON)}.</title>
<defs>
  <radialGradient id="glowA" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({W - 120} {H + 60}) scale(460 260)">
    <stop offset="0" stop-color="{AMBER_DEEP}" stop-opacity=".5"/><stop offset=".55" stop-color="{AMBER_DEEP}" stop-opacity=".1"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="glowB" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(0 0) scale(300 180)">
    <stop offset="0" stop-color="{AMBER_DEEP}" stop-opacity=".2"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>
    <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .05 0"/>
  </filter>
  <filter id="shadow" x="-30%" y="-50%" width="160%" height="220%">
    <feGaussianBlur stdDeviation="12"/>
  </filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<style>
  {faces}
  .h {{ font: 800 36px {D8}; letter-spacing: -.045em; }}
  .btn {{ font: 700 17px {D7}; fill: #fff; letter-spacing: -.01em; }}
  .breathe {{ animation: breathe 7s cubic-bezier(.65,0,.35,1) infinite alternate; }}
  @keyframes breathe {{ from {{ opacity: .65 }} to {{ opacity: 1 }} }}
  .nudge {{ animation: nudge 1.6s cubic-bezier(.65,0,.35,1) infinite; }}
  @keyframes nudge {{ 50% {{ transform: translateX(4px) }} }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <rect class="breathe" width="{W}" height="{H}" fill="url(#glowA)"/>
  <rect width="{W}" height="{H}" fill="url(#glowB)"/>
  <rect width="{W}" height="{H}" filter="url(#grain)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="none" stroke="{LINE}"/>

<text class="h" x="56" y="74" fill="{INK}">{escape(LINE_1)}</text>
<text class="h" x="56" y="114" fill="{AMBER}">{escape(LINE_2)}</text>

<rect x="{bx}" y="{by + 10}" width="{bw}" height="{bh}" rx="14" fill="{AMBER_DEEP}" opacity=".55" filter="url(#shadow)"/>
<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="14" fill="{AMBER}"/>
<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="14" fill="url(#sheen)"/>
<text class="btn" x="{bx + 26}" y="{by + bh / 2 + 6}">{escape(BUTTON)}</text>
<g class="nudge"><path d="M{ax - 8} {by + bh / 2}h14M{ax} {by + bh / 2 - 6}l6 6-6 6" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>
</svg>
"""


def main() -> None:
    (ROOT / "assets" / "cta.svg").write_text(build())
    print("wrote assets/cta.svg")


if __name__ == "__main__":
    main()
