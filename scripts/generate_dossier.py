#!/usr/bin/env python3
"""
Generate adaptive Light & Dark CAD Engineering Dossier SVGs for @SAJAL-MALHOTRA.

Zero external dependencies (Python 3 stdlib only).
Uses GITHUB_TOKEN env var in GitHub Actions, or falls back to `gh auth token` locally.
"""

from __future__ import annotations

import calendar
import datetime as dt
import json
import math
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = "SAJAL-MALHOTRA"
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "light": {
        "outer_text": "#52525B",
        "outer_muted": "#71717A",
        "card_bg": "#FAFAFA",
        "card_border": "#E4E4E7",
        "grid_dot": "#CBD0D8",
        "grid_opacity": "0.65",
        "plate_bg": "#FFFFFF",
        "plate_border": "#D4D4D8",
        "plate_dot": "#D4D4D8",
        "crosshair": "#71717A",
        "handle_stroke": "#09090B",
        "divider": "#E4E4E7",
        "guide_line": "#E4E4E7",
        "baseline": "#D4D4D8",
        "ink_primary": "#09090B",
        "ink_secondary": "#3F3F46",
        "ink_muted": "#71717A",
        "ink_faint": "#A1A1AA",
        "accent": "#D97706",
        "accent_bright": "#F59E0B",
        "accent_soft": "#F59E0B",
        "envelope_fill": "#09090B",
        "envelope_opacity": "0.045",
        "curve_secondary": "#A1A1AA",
        "bar_fill": "#27272A",
        "bar_zero": "#D4D4D8",
    },
    "dark": {
        "outer_text": "#A1A1AA",
        "outer_muted": "#71717A",
        "card_bg": "#09090B",
        "card_border": "#27272A",
        "grid_dot": "#27272A",
        "grid_opacity": "0.85",
        "plate_bg": "#111114",
        "plate_border": "#2E2E36",
        "plate_dot": "#27272A",
        "crosshair": "#71717A",
        "handle_stroke": "#FAFAFA",
        "divider": "#22242A",
        "guide_line": "#1E1E24",
        "baseline": "#2E2E36",
        "ink_primary": "#FAFAFA",
        "ink_secondary": "#D4D4D8",
        "ink_muted": "#A1A1AA",
        "ink_faint": "#71717A",
        "accent": "#F59E0B",
        "accent_bright": "#F59E0B",
        "accent_soft": "#F59E0B",
        "envelope_fill": "#FAFAFA",
        "envelope_opacity": "0.055",
        "curve_secondary": "#52525B",
        "bar_fill": "#D4D4D8",
        "bar_zero": "#27272A",
    },
}

SPEC_ROWS = [
    ("BASE", "NIT Jalandhar (IT '29) · Jalandhar, India"),
    ("CODE", "TypeScript · Python · C++ · SQL"),
    ("WEB", "Next.js 16 · React 19 · Tailwind v4 · Three.js / WebGL2"),
    ("SYSTEMS", "FastAPI · Node.js · Supabase (RLS / Realtime) · Docker"),
    ("AI / EVAL", "PyTorch · FAISS · BM25 + RRF · Conformal & Sequential CI"),
]

# Deterministic registration sparkle coords inside the right CAD plate (248x230)
PLATE_SPARKLES = [
    (606, 108),
    (774, 102),
    (638, 134),
    (792, 146),
    (614, 214),
    (758, 224),
    (696, 240),
    (786, 198),
]


def get_github_token() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    try:
        out = subprocess.check_output(
            ["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL
        )
        return out.strip()
    except Exception as exc:
        raise RuntimeError(
            "No GITHUB_TOKEN env var found and `gh auth token` failed."
        ) from exc


def rolling_12_month_window(now_utc: dt.datetime) -> tuple[dt.datetime, dt.datetime, list[tuple[int, int]]]:
    """Return (start_dt, end_dt, [(year, month), ...]) for the 12 calendar months ending in now_utc."""
    end_dt = now_utc
    months: list[tuple[int, int]] = []
    y, m = now_utc.year, now_utc.month
    for _ in range(12):
        months.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    months.reverse()
    start_y, start_m = months[0]
    start_dt = dt.datetime(start_y, start_m, 1, 0, 0, 0, tzinfo=dt.timezone.utc)
    return start_dt, end_dt, months


def fetch_contribution_stats(token: str, now_utc: dt.datetime) -> dict:
    start_dt, end_dt, months = rolling_12_month_window(now_utc)
    payload = json.dumps(
        {
            "query": GRAPHQL_QUERY,
            "variables": {
                "login": USERNAME,
                "from": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "to": end_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "sajal-dossier-generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {err.code}: {detail}") from err

    if "errors" in body:
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")

    cc = body["data"]["user"]["contributionsCollection"]
    cal = cc["contributionCalendar"]

    month_counts: dict[str, int] = {f"{y:04d}-{m:02d}": 0 for y, m in months}
    active_days = 0
    best_streak = 0
    cur_streak = 0
    seen_dates: set[str] = set()

    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            date_str = day["date"]
            if date_str in seen_dates:
                continue
            seen_dates.add(date_str)
            count = int(day["contributionCount"])
            ym = date_str[:7]
            if ym in month_counts:
                month_counts[ym] += count
            if count > 0:
                active_days += 1
                cur_streak += 1
                best_streak = max(best_streak, cur_streak)
            else:
                cur_streak = 0

    monthly_series = [
        {
            "ym": f"{y:04d}-{m:02d}",
            "label": calendar.month_abbr[m],
            "count": month_counts[f"{y:04d}-{m:02d}"],
        }
        for y, m in months
    ]

    total = int(cal["totalContributions"])
    peak_count = max((item["count"] for item in monthly_series), default=0)
    date_range_label = (
        f"{calendar.month_abbr[months[0][1]].upper()} {months[0][0]}"
        f" – "
        f"{calendar.month_abbr[months[-1][1]].upper()} {months[-1][0]}"
    )

    return {
        "total": total,
        "active_days": active_days,
        "best_streak": best_streak,
        "peak_count": peak_count,
        "date_range": date_range_label,
        "synced_date": now_utc.strftime("%Y-%m-%d"),
        "months": monthly_series,
    }


def render_svg(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    uid = f"d-{theme_name}"

    font_sans = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    font_mono = "'JetBrains Mono', 'SFMono-Regular', 'Cascadia Code', Consolas, 'Liberation Mono', Menlo, monospace"

    # Build spec rows SVG
    spec_svg_lines: list[str] = []
    for idx, (k, v) in enumerate(SPEC_ROWS):
        y = 180 + idx * 24
        spec_svg_lines.append(
            f'  <text x="58" y="{y}" font-family="{font_mono}" font-size="10" font-weight="600" '
            f'letter-spacing="0.9" fill="{t["ink_muted"]}">{escape(k)}</text>'
        )
        spec_svg_lines.append(
            f'  <text x="140" y="{y}" font-family="{font_sans}" font-size="12.2" font-weight="400" '
            f'fill="{t["ink_secondary"]}">{escape(v)}</text>'
        )
    spec_block = "\n".join(spec_svg_lines)

    # Build plate sparkles
    sparkle_svg = "\n".join(
        f'    <circle cx="{sx}" cy="{sy}" r="1.2" fill="{t["ink_muted"]}" opacity="0.55" />'
        for sx, sy in PLATE_SPARKLES
    )

    # Build 12-month segmented architectural bar chart
    months = stats["months"]
    max_count = max((m["count"] for m in months), default=1) or 1
    peak_count = stats["peak_count"]

    chart_left = 60.0
    chart_right = 820.0
    col_step = (chart_right - chart_left) / 12.0
    bar_w = 36.0
    baseline_y = 466.0
    max_segments = 16
    seg_h = 3.5
    seg_gap = 2.0
    seg_pitch = seg_h + seg_gap  # 5.5px per segment -> 16 * 5.5 = 88px max height

    bars_svg_parts: list[str] = []
    for idx, item in enumerate(months):
        cx = chart_left + col_step * (idx + 0.5)
        bx = cx - bar_w / 2.0
        count = item["count"]
        label = item["label"]
        is_peak = count > 0 and count == peak_count

        if count == 0:
            # Subtle baseline hairline tick
            bars_svg_parts.append(
                f'    <rect x="{bx:.1f}" y="{baseline_y - 2:.1f}" width="{bar_w:.1f}" height="2" '
                f'rx="1" fill="{t["bar_zero"]}" />'
            )
            bars_svg_parts.append(
                f'    <text x="{cx:.1f}" y="{baseline_y - 9:.1f}" text-anchor="middle" '
                f'font-family="{font_mono}" font-size="9.5" fill="{t["ink_faint"]}">0</text>'
            )
        else:
            n_segs = max(1, min(max_segments, round((count / max_count) * max_segments)))
            base_fill = t["accent"] if is_peak else t["bar_fill"]
            for s in range(n_segs):
                sy = baseline_y - seg_h - s * seg_pitch
                # Subtle architectural luminance ramp: brighter at top, calmer at base
                frac = (s + 1) / n_segs
                op = (0.58 + 0.42 * frac) if is_peak else (0.45 + 0.45 * frac)
                bars_svg_parts.append(
                    f'    <rect x="{bx:.1f}" y="{sy:.1f}" width="{bar_w:.1f}" height="{seg_h:.1f}" '
                    f'rx="1" fill="{base_fill}" opacity="{op:.2f}" />'
                )
            top_y = baseline_y - n_segs * seg_pitch
            count_fill = t["accent"] if is_peak else t["ink_secondary"]
            count_weight = "700" if is_peak else "500"
            bars_svg_parts.append(
                f'    <text x="{cx:.1f}" y="{top_y - 6:.1f}" text-anchor="middle" '
                f'font-family="{font_mono}" font-size="10" font-weight="{count_weight}" '
                f'fill="{count_fill}">{count}</text>'
            )

        label_fill = t["accent"] if is_peak else t["ink_muted"]
        label_weight = "600" if is_peak else "400"
        bars_svg_parts.append(
            f'    <text x="{cx:.1f}" y="486" text-anchor="middle" '
            f'font-family="{font_mono}" font-size="10" font-weight="{label_weight}" '
            f'fill="{label_fill}">{escape(label)}</text>'
        )

    bars_block = "\n".join(bars_svg_parts)

    # Chart horizontal axis guide ticks (x-axis tick lines along CAD plate bottom)
    plate_ticks = "\n".join(
        f'    <line x1="{596 + i * 21}" y1="244" x2="{596 + i * 21}" y2="248" stroke="{t["plate_border"]}" stroke-width="1" />'
        for i in range(11)
    )

    total_str = f"{stats['total']:,}"
    active_str = str(stats["active_days"])
    streak_str = f"{stats['best_streak']}d"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 546" width="880" height="546" role="img" aria-label="Sajal Malhotra — Engineering Dossier and 12-Month Activity Cadence">
  <defs>
    <!-- Main 20x20 CAD dot-grid -->
    <pattern id="{uid}-dots" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="10" cy="10" r="0.85" fill="{t["grid_dot"]}" opacity="{t["grid_opacity"]}" />
    </pattern>

    <!-- Fine 12x12 inner plate micro-dot grid -->
    <pattern id="{uid}-plate-dots" width="12" height="12" patternUnits="userSpaceOnUse">
      <circle cx="6" cy="6" r="0.65" fill="{t["plate_dot"]}" opacity="0.65" />
    </pattern>

    <!-- Clip paths -->
    <clipPath id="{uid}-card-clip">
      <rect x="28" y="28" width="824" height="488" rx="14" />
    </clipPath>
    <clipPath id="{uid}-plate-clip">
      <rect x="576" y="54" width="248" height="232" rx="10" />
    </clipPath>

    <!-- Fading crosshair tip gradients -->
    <linearGradient id="{uid}-fade-l" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t["crosshair"]}" stop-opacity="0" />
      <stop offset="100%" stop-color="{t["crosshair"]}" stop-opacity="0.7" />
    </linearGradient>
    <linearGradient id="{uid}-fade-r" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t["crosshair"]}" stop-opacity="0.7" />
      <stop offset="100%" stop-color="{t["crosshair"]}" stop-opacity="0" />
    </linearGradient>
    <linearGradient id="{uid}-fade-t" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t["crosshair"]}" stop-opacity="0" />
      <stop offset="100%" stop-color="{t["crosshair"]}" stop-opacity="0.7" />
    </linearGradient>
    <linearGradient id="{uid}-fade-b" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t["crosshair"]}" stop-opacity="0.7" />
      <stop offset="100%" stop-color="{t["crosshair"]}" stop-opacity="0" />
    </linearGradient>
  </defs>

  <!-- Floating CAD Coordinate & Dimension Header -->
  <text x="32" y="18" font-family="{font_mono}" font-size="9.5" letter-spacing="0.4" fill="{t["outer_text"]}">824 × 488 · SPEC // SM-NITJ-2029</text>
  <text x="848" y="18" text-anchor="end" font-family="{font_mono}" font-size="9.5" letter-spacing="0.4" fill="{t["outer_muted"]}">31.39°N 75.53°E · JALANDHAR, IN</text>

  <!-- Fading Dashed CAD Crosshair Extensions (extending beyond chassis corners) -->
  <g stroke-width="1" stroke-dasharray="3 3" fill="none">
    <!-- Top-left corner -->
    <line x1="4" y1="28" x2="28" y2="28" stroke="url(#{uid}-fade-l)" />
    <line x1="28" y1="6" x2="28" y2="28" stroke="url(#{uid}-fade-t)" />
    <!-- Top-right corner -->
    <line x1="852" y1="28" x2="876" y2="28" stroke="url(#{uid}-fade-r)" />
    <line x1="852" y1="6" x2="852" y2="28" stroke="url(#{uid}-fade-t)" />
    <!-- Bottom-left corner -->
    <line x1="4" y1="516" x2="28" y2="516" stroke="url(#{uid}-fade-l)" />
    <line x1="28" y1="516" x2="28" y2="538" stroke="url(#{uid}-fade-b)" />
    <!-- Bottom-right corner -->
    <line x1="852" y1="516" x2="876" y2="516" stroke="url(#{uid}-fade-r)" />
    <line x1="852" y1="516" x2="852" y2="538" stroke="url(#{uid}-fade-b)" />
  </g>

  <!-- Main Dossier Chassis -->
  <g clip-path="url(#{uid}-card-clip)">
    <rect x="28" y="28" width="824" height="488" fill="{t["card_bg"]}" />
    <rect x="28" y="28" width="824" height="488" fill="url(#{uid}-dots)" />
  </g>
  <rect x="28" y="28" width="824" height="488" rx="14" fill="none" stroke="{t["card_border"]}" stroke-width="1" />

  <!-- Four 6x6px Amber CAD Corner Handles (BlueprintReveal signature) -->
  <g fill="{t["accent_bright"]}" stroke="{t["handle_stroke"]}" stroke-width="1.25">
    <rect x="25" y="25" width="6" height="6" />
    <rect x="849" y="25" width="6" height="6" />
    <rect x="25" y="513" width="6" height="6" />
    <rect x="849" y="513" width="6" height="6" />
  </g>

  <!-- =================================================================== -->
  <!-- SECTION 01: IDENTITY & SPEC LEDGER (LEFT)                           -->
  <!-- =================================================================== -->

  <!-- Live Status Eyebrow -->
  <circle cx="62" cy="60" r="6" fill="{t["accent_soft"]}" opacity="0.2" />
  <circle cx="62" cy="60" r="3" fill="{t["accent_bright"]}" />
  <text x="75" y="63.5" font-family="{font_mono}" font-size="10" letter-spacing="0.85"><tspan fill="{t["accent"]}" font-weight="600">01 //</tspan><tspan fill="{t["ink_muted"]}" font-weight="500"> DOSSIER · OPEN TO SWE &amp; ML INTERNSHIPS</tspan></text>

  <!-- Name & Positioning -->
  <text x="58" y="109" font-family="{font_sans}" font-size="33" font-weight="700" letter-spacing="-0.85" fill="{t["ink_primary"]}">Sajal Malhotra</text>
  <text x="58" y="135" font-family="{font_sans}" font-size="14" font-weight="400" fill="{t["ink_muted"]}">Real-time web products &amp; statistically evaluated AI systems.</text>

  <!-- Left Column Rule -->
  <line x1="58" y1="154" x2="544" y2="154" stroke="{t["divider"]}" stroke-width="1" />

  <!-- Spec Ledger -->
{spec_block}

  <!-- =================================================================== -->
  <!-- RIGHT PANEL: ARCHITECTURAL CAD SPECIMEN PLATE (248 × 232)           -->
  <!-- =================================================================== -->
  <g clip-path="url(#{uid}-plate-clip)">
    <rect x="576" y="54" width="248" height="232" fill="{t["plate_bg"]}" />
    <rect x="576" y="54" width="248" height="232" fill="url(#{uid}-plate-dots)" />
  </g>
  <rect x="576" y="54" width="248" height="232" rx="10" fill="none" stroke="{t["plate_border"]}" stroke-width="1" stroke-dasharray="3.5 3" />

  <!-- Inner Plate Micro Header -->
  <text x="590" y="74" font-family="{font_mono}" font-size="9" fill="{t["ink_faint"]}">248 × 232</text>
  <text x="810" y="74" text-anchor="end" font-family="{font_mono}" font-size="9" font-weight="600" letter-spacing="0.6" fill="{t["accent"]}">CAD // EVAL</text>

  <!-- Statistical Confidence Envelope & Sequential Gate Schematic -->
  <g fill="none">
    <!-- Coordinate frame axes -->
    <line x1="594" y1="244" x2="808" y2="244" stroke="{t["plate_border"]}" stroke-width="1" />
    <line x1="594" y1="92" x2="594" y2="244" stroke="{t["plate_border"]}" stroke-width="1" />
    <!-- Subtle vertical crosshair gridlines -->
    <line x1="648" y1="96" x2="648" y2="244" stroke="{t["guide_line"]}" stroke-width="0.9" stroke-dasharray="2 3" />
    <line x1="702" y1="96" x2="702" y2="244" stroke="{t["guide_line"]}" stroke-width="0.9" stroke-dasharray="2 3" />
    <line x1="756" y1="96" x2="756" y2="244" stroke="{t["guide_line"]}" stroke-width="0.9" stroke-dasharray="2 3" />
{plate_ticks}

    <!-- Empirical-Bernstein narrowing confidence band -->
    <path d="M 596 226 C 632 168, 672 128, 718 118 C 752 111, 780 112, 806 111
             L 806 141 C 780 144, 752 150, 718 164 C 672 183, 632 214, 596 240 Z"
          fill="{t["envelope_fill"]}" opacity="{t["envelope_opacity"]}" />

    <!-- Upper & lower confidence boundary strokes -->
    <path d="M 596 226 C 632 168, 672 128, 718 118 C 752 111, 780 112, 806 111"
          stroke="{t["curve_secondary"]}" stroke-width="1" stroke-dasharray="2.5 2.5" opacity="0.8" />
    <path d="M 596 240 C 632 214, 672 183, 718 164 C 752 150, 780 144, 806 141"
          stroke="{t["curve_secondary"]}" stroke-width="1" stroke-dasharray="2.5 2.5" opacity="0.8" />

    <!-- Amber sequential decision threshold -->
    <line x1="594" y1="146" x2="808" y2="146" stroke="{t["accent"]}" stroke-width="1" stroke-dasharray="4 3" opacity="0.72" />

    <!-- Primary mean trajectory curve -->
    <path d="M 596 233 C 632 191, 672 155, 718 141 C 752 131, 780 128, 806 126"
          stroke="{t["ink_primary"]}" stroke-width="1.65" stroke-linecap="round" />

    <!-- Calibration Nodes (exact points on mean trajectory Bézier) -->
    <circle cx="648" cy="182" r="3" fill="{t["plate_bg"]}" stroke="{t["ink_primary"]}" stroke-width="1.4" />
    <circle cx="756" cy="133" r="3" fill="{t["plate_bg"]}" stroke="{t["ink_primary"]}" stroke-width="1.4" />

    <!-- Amber Target Reticle at Threshold Crossing (x=702, y=146) -->
    <circle cx="702" cy="146" r="10.5" stroke="{t["accent"]}" stroke-width="1" stroke-dasharray="2.5 2" opacity="0.85" />
    <line x1="702" y1="131" x2="702" y2="138" stroke="{t["accent"]}" stroke-width="1" />
    <line x1="702" y1="154" x2="702" y2="161" stroke="{t["accent"]}" stroke-width="1" />
    <line x1="687" y1="146" x2="694" y2="146" stroke="{t["accent"]}" stroke-width="1" />
    <line x1="710" y1="146" x2="717" y2="146" stroke="{t["accent"]}" stroke-width="1" />
    <circle cx="702" cy="146" r="3.4" fill="{t["accent_bright"]}" />

    <!-- Registration Sparkles -->
{sparkle_svg}
  </g>

  <!-- Micro Telemetry Labels inside CAD Plate -->
  <text x="806" y="160" text-anchor="end" font-family="{font_mono}" font-size="8" fill="{t["accent"]}" opacity="0.95">α = 0.05</text>
  <text x="602" y="106" font-family="{font_mono}" font-size="8" fill="{t["ink_faint"]}">CI // PPI++</text>
  <text x="590" y="272" font-family="{font_mono}" font-size="8.5" letter-spacing="0.7" fill="{t["ink_muted"]}">BUILD · EVALUATE · SHIP</text>
  <text x="810" y="272" text-anchor="end" font-family="{font_mono}" font-size="8.5" fill="{t["ink_faint"]}">PASS^K</text>

  <!-- =================================================================== -->
  <!-- HORIZONTAL SECTION DIVIDER                                          -->
  <!-- =================================================================== -->
  <line x1="58" y1="308" x2="824" y2="308" stroke="{t["divider"]}" stroke-width="1" />
  <rect x="56.5" y="306.5" width="3" height="3" fill="{t["ink_faint"]}" />
  <rect x="822.5" y="306.5" width="3" height="3" fill="{t["ink_faint"]}" />

  <!-- =================================================================== -->
  <!-- SECTION 02: LIVE 12-MONTH ACTIVITY CADENCE                          -->
  <!-- =================================================================== -->
  <text x="58" y="338" font-family="{font_mono}" font-size="10" letter-spacing="0.85"><tspan fill="{t["accent"]}" font-weight="600">02 //</tspan><tspan fill="{t["ink_secondary"]}" font-weight="500"> ACTIVITY CADENCE</tspan><tspan fill="{t["ink_faint"]}" font-size="9.5" letter-spacing="0.4"> · {escape(stats["date_range"])}</tspan></text>

  <!-- Right-Aligned Telemetry Summary -->
  <text x="824" y="338" text-anchor="end" font-family="{font_mono}" font-size="10.5">
    <tspan fill="{t["ink_primary"]}" font-weight="600">{escape(total_str)}</tspan>
    <tspan fill="{t["ink_muted"]}"> contributions</tspan>
    <tspan fill="{t["ink_faint"]}">  /  </tspan>
    <tspan fill="{t["ink_primary"]}" font-weight="600">{escape(active_str)}</tspan>
    <tspan fill="{t["ink_muted"]}"> active days</tspan>
    <tspan fill="{t["ink_faint"]}">  /  </tspan>
    <tspan fill="{t["accent"]}" font-weight="600">{escape(streak_str)}</tspan>
    <tspan fill="{t["ink_muted"]}"> best streak</tspan>
  </text>

  <!-- Subtle Horizontal Chart Reference Guides -->
  <line x1="60" y1="378" x2="820" y2="378" stroke="{t["guide_line"]}" stroke-width="1" stroke-dasharray="3 3" />
  <line x1="60" y1="422" x2="820" y2="422" stroke="{t["guide_line"]}" stroke-width="1" stroke-dasharray="3 3" />
  <line x1="60" y1="467" x2="820" y2="467" stroke="{t["baseline"]}" stroke-width="1" />

  <!-- 12-Month Segmented Architectural Bars -->
  <g>
{bars_block}
  </g>

  <!-- Outer Floating Bottom Micro-Footer -->
  <text x="32" y="534" font-family="{font_mono}" font-size="9.2" letter-spacing="0.3" fill="{t["outer_muted"]}">sajal-malhotra.github.io/sajalm</text>
  <text x="848" y="534" text-anchor="end" font-family="{font_mono}" font-size="9.2" letter-spacing="0.3" fill="{t["outer_muted"]}">LIVE TELEMETRY · SYNCED {escape(stats["synced_date"])} UTC</text>
</svg>
'''


def main() -> int:
    now_utc = dt.datetime.now(dt.timezone.utc)
    token = get_github_token()
    stats = fetch_contribution_stats(token, now_utc)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        svg_content = render_svg(theme, stats)
        out_path = ASSETS_DIR / f"dossier-{theme}.svg"
        out_path.write_text(svg_content, encoding="utf-8", newline="\n")
        print(f"Wrote {out_path} ({len(svg_content):,} bytes)")

    print(
        f"Stats ({stats['date_range']}): "
        f"{stats['total']} contributions, "
        f"{stats['active_days']} active days, "
        f"{stats['best_streak']}d best streak, "
        f"peak month {stats['peak_count']}"
    )
    for m in stats["months"]:
        print(f"  {m['ym']} ({m['label']}): {m['count']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
