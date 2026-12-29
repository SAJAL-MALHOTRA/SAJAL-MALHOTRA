#!/usr/bin/env python3
"""
Build adaptive Light & Dark Swiss-editorial GitHub profile hero SVGs for @SAJAL-MALHOTRA.

Pure vector SVG (~2.8 KB), zero external dependencies, zero photos, crisp on 4K and mobile.
"""

from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

THEMES = {
    "light": {
        "bg": "#FAFAFA",
        "border": "#D8DEE4",
        "dot": "#CBD5E1",
        "dot_opacity": "0.65",
        "divider": "#E4E8EE",
        "mark_stroke": "#D0D7DE",
        "mark_inner": "#09090B",
        "ink_primary": "#09090B",
        "ink_secondary": "#3F3F46",
        "ink_muted": "#57606A",
        "accent": "#D97706",
        "accent_dot": "#F59E0B",
    },
    "dark": {
        "bg": "#0D1117",
        "border": "#30363D",
        "dot": "#30363D",
        "dot_opacity": "0.7",
        "divider": "#21262D",
        "mark_stroke": "#30363D",
        "mark_inner": "#F0F6FC",
        "ink_primary": "#F0F6FC",
        "ink_secondary": "#C9D1D9",
        "ink_muted": "#8B949E",
        "accent": "#F59E0B",
        "accent_dot": "#F59E0B",
    },
}


def render_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    uid = f"sm-{theme_name}"

    font_sans = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    font_mono = "'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 226" width="880" height="226" role="img" aria-label="Sajal Malhotra — Building real-time web products and practical eval tools for AI agents.">
  <defs>
    <clipPath id="{uid}-card">
      <rect x="0.5" y="0.5" width="879" height="225" rx="14" />
    </clipPath>
    <pattern id="{uid}-dots" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="10" cy="10" r="0.85" fill="{t["dot"]}" opacity="{t["dot_opacity"]}" />
    </pattern>
    <linearGradient id="{uid}-dot-fade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0" />
      <stop offset="55%" stop-color="#ffffff" stop-opacity="0.12" />
      <stop offset="100%" stop-color="#ffffff" stop-opacity="1" />
    </linearGradient>
    <mask id="{uid}-dot-mask">
      <rect x="0" y="0" width="880" height="226" fill="url(#{uid}-dot-fade)" />
    </mask>
  </defs>

  <g clip-path="url(#{uid}-card)">
    <!-- Native GitHub-matched Surface -->
    <rect x="0" y="0" width="880" height="226" fill="{t["bg"]}" />
    <!-- Subtle Right-Weighted Architectural Dot Field -->
    <rect x="0" y="0" width="880" height="226" fill="url(#{uid}-dots)" mask="url(#{uid}-dot-mask)" />

    <!-- Minimal Abstract Geometric Mark (Top-Right, Pure Braun/Swiss Restraint) -->
    <g transform="translate(796, 66)" fill="none">
      <rect x="-26" y="-26" width="52" height="52" rx="12" stroke="{t["mark_stroke"]}" stroke-width="1" />
      <circle cx="0" cy="0" r="15" stroke="{t["mark_stroke"]}" stroke-width="1" stroke-dasharray="3 3" />
      <line x1="-22" y1="0" x2="-9" y2="0" stroke="{t["mark_stroke"]}" stroke-width="1" />
      <line x1="9" y1="0" x2="22" y2="0" stroke="{t["mark_stroke"]}" stroke-width="1" />
      <line x1="0" y1="-22" x2="0" y2="-9" stroke="{t["mark_stroke"]}" stroke-width="1" />
      <line x1="0" y1="9" x2="0" y2="22" stroke="{t["mark_stroke"]}" stroke-width="1" />
      <circle cx="0" cy="0" r="3.5" fill="{t["accent_dot"]}" />
    </g>

    <!-- Availability Status -->
    <circle cx="49" cy="44.5" r="7" fill="{t["accent_dot"]}" opacity="0.18" />
    <circle cx="49" cy="44.5" r="3.4" fill="{t["accent_dot"]}" />
    <text x="64" y="49" font-family="{font_sans}" font-size="14" font-weight="500" fill="{t["ink_muted"]}">Open to Summer &apos;27 SWE &amp; ML internships</text>

    <!-- Display Name -->
    <text x="44" y="106" font-family="{font_sans}" font-size="46" font-weight="700" letter-spacing="-1.5" fill="{t["ink_primary"]}">Sajal Malhotra</text>

    <!-- Plain-English 1-Liner -->
    <text x="44" y="140" font-family="{font_sans}" font-size="18.5" font-weight="400" fill="{t["ink_secondary"]}">Building real-time web products and practical eval tools for AI agents.</text>

    <!-- Crisp Hairline Rule -->
    <line x1="44" y1="166" x2="836" y2="166" stroke="{t["divider"]}" stroke-width="1" />

    <!-- Grounded Footer Row -->
    <text x="44" y="198" font-family="{font_mono}" font-size="13.5" fill="{t["ink_muted"]}">NIT Jalandhar &apos;29  ·  Jalandhar, IN</text>
    <text x="836" y="198" text-anchor="end" font-family="{font_mono}" font-size="13.5" font-weight="600" fill="{t["accent"]}">sajal-malhotra.github.io/sajalm ↗</text>
  </g>

  <!-- Crisp Outer Hairline Border -->
  <rect x="0.5" y="0.5" width="879" height="225" rx="14" fill="none" stroke="{t["border"]}" stroke-width="1" />
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        svg = render_svg(theme)
        out = ASSETS_DIR / f"hero-{theme}.svg"
        out.write_text(svg, encoding="utf-8", newline="\n")
        print(f"Wrote {out} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
