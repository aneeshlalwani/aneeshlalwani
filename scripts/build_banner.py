#!/usr/bin/env python3
"""Build assets/banner.svg, the profile header card, in the After Dark theme.

GitHub serves README images through a proxy that blocks external resources
inside SVGs, so the avatar and the fonts (Manrope, JetBrains Mono) are embedded
as base64 data URIs. Fonts are subset to the glyphs actually used.

Usage:
    python3 scripts/build_banner.py [--avatar path/to/avatar.jpg]
Without --avatar, assets/avatar.jpg is used (or the GitHub avatar if missing).
Needs: pip install pillow fonttools brotli
"""
from __future__ import annotations

import argparse
import base64
import functools
import io
import json
import urllib.request
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

USERNAME = "aneeshlalwani"
NAME = "Aneesh Lalwani"
GREETING = "Hey there, I'm"
TITLES = ["AI Native Full Stack Developer", "AI & Automation Engineer"]  # typed in turn under the name
TITLE_SIZE = 19
TITLE_SECONDS = 4  # per title

# After Dark tokens
BG, BG2, SURFACE, SURFACE2 = "#0c0c0f", "#111014", "#17161a", "#1e1c20"
LINE, LINE2 = "#2a272b", "#3a363a"
INK, INK2, INK3 = "#f3eee7", "#a8a199", "#7f7a73"
AMBER, AMBER_DEEP, LIVE = "#fc6a4f", "#fb411e", "#58d68d"  # from aneeshlalwani.me CSS tokens

W, H = 900, 216
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "banner.svg"
FONT_CACHE = Path(__file__).resolve().parent / ".fonts"
FONT_URLS = {
    "Manrope": "https://github.com/google/fonts/raw/main/ofl/manrope/Manrope%5Bwght%5D.ttf",
    "JetBrainsMono": "https://github.com/google/fonts/raw/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
}
UA = {"User-Agent": "profile-banner"}


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def font_face(family: str, weight: int, text: str) -> str:
    """Return an @font-face rule with a static, subset, woff2 instance."""
    FONT_CACHE.mkdir(exist_ok=True)
    src = FONT_CACHE / f"{family}.ttf"
    if not src.exists():
        src.write_bytes(fetch(FONT_URLS[family]))
    font = instancer.instantiateVariableFont(TTFont(src), {"wght": weight})
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{family}{weight}';"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")


def avatar_data_uri(path: str | None, avatar_url: str) -> str:
    local = Path(path) if path else ROOT / "assets" / "avatar.jpg"
    raw = local.read_bytes() if local.exists() else fetch(f"{avatar_url}&s=240")
    img = Image.open(io.BytesIO(raw)).convert("RGB").resize((220, 220), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


@functools.lru_cache(maxsize=None)
def _metrics(family: str, weight: int):
    font = instancer.instantiateVariableFont(TTFont(FONT_CACHE / f"{family}.ttf"), {"wght": weight})
    return font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm


def text_width(family: str, weight: int, text: str, size: float, tracking_em: float = 0) -> float:
    """Advance width of text in px, from the font's own metrics."""
    cmap, hmtx, upm = _metrics(family, weight)
    units = sum(hmtx[cmap[ord(c)]][0] for c in text)
    return units / upm * size + tracking_em * size * len(text)


def typing_titles(x: float, y: float) -> str:
    """Each title is revealed by a growing clip (typing), held, then erased; a caret follows the edge."""
    n, total = len(TITLES), TITLE_SECONDS * len(TITLES)
    widths = [text_width("Manrope", 600, t, TITLE_SIZE, -0.02) for t in TITLES]
    out, caret_kt, caret_v = [], [0.0], [0.0]
    for i, (title, w) in enumerate(zip(TITLES, widths)):
        a = i / n
        span = 1 / n
        typed, hold, erased = a + span * .35, a + span * .8, a + span * .92
        kt = sorted({0.0, a, typed, hold, erased, 1.0})
        val = {0.0: 0, a: 0, typed: w, hold: w, erased: 0, 1.0: 0}
        out.append(
            f'<clipPath id="tc{i}"><rect x="{x}" y="{y - 22}" width="0" height="30">'
            f'<animate attributeName="width" dur="{total}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{k:.4f}" for k in kt)}" values="{";".join(f"{val[k]:.1f}" for k in kt)}"/>'
            f'</rect></clipPath>'
            f'<text class="title" x="{x}" y="{y}" clip-path="url(#tc{i})">{escape(title)}</text>'
        )
        for k, v in ((typed, w), (hold, w), (erased, 0), (a + span, 0)):
            caret_kt.append(min(k, 1.0))
            caret_v.append(v)
    out.append(
        f'<rect class="caret" x="{x + 2}" y="{y - 16}" width="2" height="20" fill="{AMBER}">'
        f'<animateTransform attributeName="transform" type="translate" dur="{total}s" repeatCount="indefinite" '
        f'keyTimes="{";".join(f"{k:.4f}" for k in caret_kt)}" values="{";".join(f"{v:.1f} 0" for v in caret_v)}"/></rect>'
    )
    return "".join(out)


def build(avatar: str) -> str:
    # Text set per font, for subsetting.
    display_800 = NAME
    display_600 = "".join(TITLES)
    mono_500 = GREETING
    faces = "".join([
        font_face("Manrope", 800, display_800),
        font_face("Manrope", 600, display_600),
        font_face("JetBrainsMono", 500, mono_500),
    ])
    D8, D6, M5 = "'Manrope800',sans-serif", "'Manrope600',sans-serif", "'JetBrainsMono500',monospace"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{NAME}, {escape(" · ".join(TITLES))}</title>
<defs>
  <radialGradient id="glowA" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(110 {H + 20}) scale(420 260)">
    <stop offset="0" stop-color="{AMBER_DEEP}" stop-opacity=".55"/><stop offset=".55" stop-color="{AMBER_DEEP}" stop-opacity=".12"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="glowB" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(880 -20) scale(300 200)">
    <stop offset="0" stop-color="{AMBER_DEEP}" stop-opacity=".28"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="rim" cx=".5" cy=".5" r=".5">
    <stop offset=".74" stop-color="{AMBER_DEEP}" stop-opacity=".32"/><stop offset="1" stop-color="{AMBER_DEEP}" stop-opacity="0"/>
  </radialGradient>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>
    <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .05 0"/>
  </filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  <clipPath id="av"><circle cx="112" cy="104" r="54"/></clipPath>
</defs>
<style>
  {faces}
  .name {{ font: 800 58px {D8}; fill: {INK}; letter-spacing: -.055em; }}
  .greet {{ font: 500 14px {M5}; fill: {INK2}; letter-spacing: .04em; }}
  .title {{ font: 600 {TITLE_SIZE}px {D6}; fill: {AMBER}; letter-spacing: -.02em; }}
  .caret {{ animation: blink 1s steps(1) infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0 }} }}
  .breathe {{ animation: breathe 7s cubic-bezier(.65,0,.35,1) infinite alternate; }}
  @keyframes breathe {{ from {{ opacity: .7 }} to {{ opacity: 1 }} }}
  .orbit {{ transform-origin: 112px 104px; animation: spin 14s linear infinite; }}
  @keyframes spin {{ to {{ transform: rotate(360deg) }} }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <rect class="breathe" width="{W}" height="{H}" fill="url(#glowA)"/>
  <rect width="{W}" height="{H}" fill="url(#glowB)"/>
  <rect width="{W}" height="{H}" filter="url(#grain)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="none" stroke="{LINE}"/>

<circle cx="112" cy="104" r="76" fill="url(#rim)" class="breathe"/>
<image href="{avatar}" x="58" y="50" width="108" height="108" clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>
<circle cx="112" cy="104" r="62" fill="none" stroke="{LINE2}"/>
<g class="orbit"><path d="M112 42 A62 62 0 0 1 166 135" fill="none" stroke="{AMBER}" stroke-width="1.6" stroke-linecap="round"/><circle cx="166" cy="135" r="4" fill="{AMBER}"/></g>

<text class="greet" x="204" y="72">{escape(GREETING)}</text>
<text class="name" x="200" y="126">{NAME}</text>
{typing_titles(204, 162)}
</svg>
"""


# Link badges under the banner: two-segment badges (label | value) in the After Dark style.
# (file name, label, value, icon, value colour)
LINKS = [
    ("website", "WEBSITE", "aneeshlalwani.me", "globe", AMBER),
    ("linkedin", "LINKEDIN", "aneesh-lalwani", "linkedin", "#0a66c2"),
    ("email", "EMAIL", "Get in touch", "mail", "#ea4335"),
]
ICONS = {
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="M8 11v5M8 8v.01M12 16v-5M12 13.5a2.5 2.5 0 0 1 5 0V16"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M3.5 7.5 12 13l8.5-5.5"/>',
}


def build_link(label: str, value: str, icon: str, colour: str, faces: str) -> str:
    h, r, pad, isz, gap = 34, 9, 13, 14, 8
    lw = round(pad + isz + gap + text_width("JetBrainsMono", 500, label, 11, .1) + pad)
    vw = round(pad + text_width("Manrope", 700, value, 13.5, -.01) + pad)
    w = lw + vw
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label.title())}: {escape(value)}">
<style>{faces}
  .l {{ font: 500 11px 'JetBrainsMono500',monospace; letter-spacing: .1em; fill: {INK2}; }}
  .v {{ font: 700 13.5px 'Manrope700',sans-serif; letter-spacing: -.01em; fill: #fff; }}
</style>
<defs>
  <clipPath id="c"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>
  <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g clip-path="url(#c)">
  <rect width="{w}" height="{h}" fill="{SURFACE}"/>
  <rect x="{lw}" width="{vw}" height="{h}" fill="{colour}"/>
  <rect x="{lw}" width="{vw}" height="{h}" fill="url(#sheen)"/>
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{r - .5}" fill="none" stroke="{LINE2}"/>
<g transform="translate({pad} {(h - isz) / 2}) scale({isz / 24})" fill="none" stroke="{colour}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>
<text class="l" x="{pad + isz + gap}" y="{h / 2 + 4}">{escape(label)}</text>
<text class="v" x="{lw + vw / 2}" y="{h / 2 + 4.6}" text-anchor="middle">{escape(value)}</text>
</svg>
"""


def build_links() -> None:
    faces = (font_face("JetBrainsMono", 500, "".join(l for _, l, _, _, _ in LINKS))
             + font_face("Manrope", 700, "".join(v for _, _, v, _, _ in LINKS)))
    out = ROOT / "assets" / "links"
    out.mkdir(parents=True, exist_ok=True)
    for name, label, value, icon, colour in LINKS:
        (out / f"{name}.svg").write_text(build_link(label, value, icon, colour, faces))
    print(f"wrote {len(LINKS)} link badges to {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--avatar", help="local avatar image; default downloads the GitHub avatar")
    args = ap.parse_args()
    user = json.loads(fetch(f"https://api.github.com/users/{USERNAME}"))
    svg = build(avatar_data_uri(args.avatar, user["avatar_url"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg)
    print(f"wrote {OUT} ({len(svg) // 1024} KB)")
    build_links()


if __name__ == "__main__":
    main()
