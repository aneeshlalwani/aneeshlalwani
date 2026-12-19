# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

This is Aneesh Lalwani's GitHub profile repo: the special repo named after the username. GitHub renders `README.md` on the profile page, but only from the `main` branch. There's no app and no tests. The only CI is a daily workflow (`.github/workflows/activity.yml`) that regenerates the activity charts. The only code is Python scripts that generate SVG images for the README.

## Commands

```bash
pip install pillow fonttools brotli        # one-time
python3 scripts/build_banner.py            # writes assets/banner.svg and assets/links/*.svg
python3 scripts/build_cta.py               # writes assets/cta.svg (closing call-to-action panel)
python3 scripts/build_sections.py          # writes assets/sections/*.svg (intro, stack)
GITHUB_TOKEN=$(gh auth token) python3 scripts/build_activity.py   # writes assets/sections/activity.svg (all three activity charts)
```

Re-run the matching script after editing its constants, and commit the regenerated SVGs. The README references the committed files, not the scripts.

## How the SVGs are built and why

- **Everything must be self-contained.** GitHub serves README images through its camo proxy, which blocks external resources inside SVGs. Fonts and the avatar are therefore embedded as base64 data URIs. Never reference external URLs, web fonts or `<image href="http…">` inside a generated SVG.
- **Fonts.**
  - `font_face(family, weight, text)` in `build_banner.py` downloads the variable TTF (Manrope or JetBrains Mono) into `scripts/.fonts/`, which is gitignored.
  - It then instances the requested weight, subsets it to only the characters in `text`, and emits a woff2 `@font-face` named `'<Family><weight>'`, e.g. `'Manrope800'`.
  - Any new text must be included in the string passed to `font_face`, or its glyphs will be missing.
- **Measuring text.** `text_width()` measures text from the font's metrics for layout: pill widths, button widths and the typing-animation clip. Its font instance is cached with `lru_cache`, so it is cheap to call repeatedly.
- **Shared module.** `build_banner.py` is the shared module. `build_cta.py` and `build_sections.py` import its After Dark colour tokens (`BG`, `INK*`, `AMBER*`, `LINE*`, `LIVE`, `SURFACE`), `font_face` and `text_width`. Keep new image scripts on the same tokens so the page stays visually consistent.
- **Animation.** CSS keyframes and SMIL both work in GitHub-rendered SVGs. The banner's typing titles use an animated `clipPath` rect width plus a moving caret.
- **Themeable content must be an SVG.** GitHub strips all styling from README HTML, so Markdown tables and HTML can't carry the theme. Anything that needs the theme has to be an SVG image.

## Content and design conventions

- **Theme.** "After Dark": near-black `#0c0c0f`, warm ink `#f3eee7`, amber accent `#fc6a4f` with `#fb411e` for glows. The tokens mirror the CSS variables on aneeshlalwani.me. Type is Manrope for display text and JetBrains Mono for small labels. The source design system lives outside this repo, in the user's portfolio project.
- **README direction.** Founder-led and voice-first, not template-like.
  - The banner opens the page and `assets/cta.svg` closes it.
  - In between are full-width themed panels from `build_sections.py`: intro and stack, with the activity charts from `build_activity.py` between them: one card holding a contribution heatmap, then the 4-axis activity overview (public repos only, log scale, real percentages as labels, at the user's request) and the weekly rhythm radial (monochrome simple-icons logos, cached in gitignored `scripts/.icons/`). Each `<img>` alt text carries the panel's full text; keep it in sync with the copy.
  - Avoid card grids, logo walls, streaks and snakes. The user rejected these as generic. Hosted stats widgets and trophies are out: their public servers are unreliable and the profile's star and follower counts are low. The contribution heatmap is built here instead.
- **Copy tone.** Professional and outcome-focused (time saved, less manual work). Avoid buzzy AI-slop phrasing. Don't mention the user's employer.
