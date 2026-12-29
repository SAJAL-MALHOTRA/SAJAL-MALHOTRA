#!/usr/bin/env python3
"""
Build adaptive Light & Dark editorial GitHub profile hero SVGs for @SAJAL-MALHOTRA.

Zero external dependencies (Python 3 stdlib only).
Embeds assets/portrait-editorial.jpg as a self-contained data URI so GitHub renders it reliably.
"""

from __future__ import annotations

import base64
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
PORTRAIT_PATH = ASSETS_DIR / "portrait-editorial.jpg"

THEMES = {
    "light": {
        "bg": "#FAFAFA",
        "border": "#D8DEE4",
        "photo_mat_border": "#D0D7DE",
        "dot": "#CBD5E1",
        "dot_opacity": "0.45",
        "divider": "#E4E8EE",
        "ink_primary": "#09090B",
        "ink_secondary": "#3F3F46",
        "ink_muted": "#57606A",
        "accent": "#D97706",
        "accent_dot": "#F59E0B",
    },
    "dark": {
        "bg": "#0D1117",
        "border": "#30363D",
        "photo_mat_border": "#30363D",
        "dot": "#30363D",
        "dot_opacity": "0.45",
        "divider": "#21262D",
        "ink_primary": "#F0F6FC",
        "ink_secondary": "#C9D1D9",
        "ink_muted": "#8B949E",
        "accent": "#F59E0B",
        "accent_dot": "#F59E0B",
    },
}


def load_portrait_data_uri() -> str:
    if not PORTRAIT_PATH.exists():
        raise FileNotFoundError(f"Missing portrait at {PORTRAIT_PATH}")
    b64 = base64.b64encode(PORTRAIT_PATH.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def render_svg(theme_name: str, portrait_uri: str) -> str:
    t = THEMES[theme_name]
    uid = f"smh-{theme_name}"

    font_sans = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    font_mono = "'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 880 268" width="880" height="268" role="img" aria-label="Sajal Malhotra — Building real-time web products and practical eval tools for AI agents.">
  <defs>
    <clipPath id="{uid}-card">
      <rect x="0.5" y="0.5" width="879" height="267" rx="14" />
    </clipPath>
    <clipPath id="{uid}-photo">
      <rect x="20" y="20" width="188" height="228" rx="10" />
    </clipPath>
    <pattern id="{uid}-dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="11" cy="11" r="0.8" fill="{t["dot"]}" opacity="{t["dot_opacity"]}" />
    </pattern>
  </defs>

  <!-- Card Background + Subtle Editorial Dot Texture -->
  <g clip-path="url(#{uid}-card)">
    <rect x="0" y="0" width="880" height="268" fill="{t["bg"]}" />
    <rect x="218" y="0" width="662" height="268" fill="url(#{uid}-dots)" />

    <!-- Inset Framed Editorial Monochrome Portrait (Face-First Crop) -->
    <g clip-path="url(#{uid}-photo)">
      <rect x="20" y="20" width="188" height="228" fill="#111317" />
      <image href="{portrait_uri}" xlink:href="{portrait_uri}" x="20" y="20" width="188" height="228" preserveAspectRatio="xMidYMid slice" />
    </g>
    <rect x="20.5" y="20.5" width="187" height="227" rx="10" fill="none" stroke="{t["photo_mat_border"]}" stroke-width="1" />

    <!-- Right Editorial Column (Wide 604px measure, mobile-legible type) -->
    <!-- Availability Status -->
    <circle cx="250" cy="52.5" r="7" fill="{t["accent_dot"]}" opacity="0.18" />
    <circle cx="250" cy="52.5" r="3.4" fill="{t["accent_dot"]}" />
    <text x="265" y="57" font-family="{font_sans}" font-size="14" font-weight="500" fill="{t["ink_muted"]}">Open to Summer &apos;27 SWE &amp; ML internships</text>

    <!-- Display Name -->
    <text x="244" y="116" font-family="{font_sans}" font-size="44" font-weight="700" letter-spacing="-1.4" fill="{t["ink_primary"]}">Sajal Malhotra</text>

    <!-- Plain-English 1-Liner -->
    <text x="244" y="152" font-family="{font_sans}" font-size="18" font-weight="400" fill="{t["ink_secondary"]}">Building real-time web products and practical eval tools for AI agents.</text>

    <!-- Clean Hairline Divider -->
    <line x1="244" y1="184" x2="848" y2="184" stroke="{t["divider"]}" stroke-width="1" />

    <!-- Grounded Metadata + Portfolio CTA -->
    <text x="244" y="220" font-family="{font_mono}" font-size="13.5" fill="{t["ink_muted"]}">NIT Jalandhar &apos;29  ·  Jalandhar, IN</text>
    <text x="848" y="220" text-anchor="end" font-family="{font_mono}" font-size="13.5" font-weight="600" fill="{t["accent"]}">sajal-malhotra.github.io/sajalm ↗</text>
  </g>

  <!-- Crisp Outer Hairline Border -->
  <rect x="0.5" y="0.5" width="879" height="267" rx="14" fill="none" stroke="{t["border"]}" stroke-width="1" />
</svg>
'''


def main() -> None:
    portrait_uri = load_portrait_data_uri()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        svg = render_svg(theme, portrait_uri)
        out = ASSETS_DIR / f"hero-{theme}.svg"
        out.write_text(svg, encoding="utf-8", newline="\n")
        print(f"Wrote {out} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
