#!/usr/bin/env python3
"""
Generate adaptive Light & Dark editorial GitHub profile SVGs for @SAJAL-MALHOTRA.

Zero external dependencies (Python 3 stdlib only).
Uses GITHUB_TOKEN env var in GitHub Actions, or falls back to `gh auth token` locally.
Embeds the pre-graded portrait (`assets/portrait-graded.jpg`) as a self-contained data URI
so GitHub's camo image proxy renders it cleanly everywhere.
"""

from __future__ import annotations

import base64
import calendar
import datetime as dt
import json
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
PORTRAIT_PATH = ASSETS_DIR / "portrait-graded.jpg"

# Exclude pure note/poster repos when computing code language breakdown
EXCLUDED_LANG_REPOS = {
    "nitj-sem3-master-kit",
    "codehunt-poster",
    "resume",
    "researchflow",
    "SAJAL-MALHOTRA",
}

GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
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
    repositories(first: 50, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes {
        name
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "light": {
        "card_bg": "#FAFAFA",
        "card_border": "#E4E4E7",
        "grid_dot": "#D4D4D8",
        "grid_opacity": "0.5",
        "divider": "#E4E4E7",
        "guide_line": "#EBEBEF",
        "baseline": "#D4D4D8",
        "ink_primary": "#09090B",
        "ink_secondary": "#3F3F46",
        "ink_muted": "#71717A",
        "ink_faint": "#A1A1AA",
        "accent": "#D97706",
        "accent_dot": "#F59E0B",
        "bar_fill": "#27272A",
        "bar_zero": "#E4E4E7",
        "lang_primary": "#18181B",
        "lang_secondary": "#D97706",
        "lang_other": "#D4D4D8",
    },
    "dark": {
        "card_bg": "#0B0B0E",
        "card_border": "#27272A",
        "grid_dot": "#27272A",
        "grid_opacity": "0.55",
        "divider": "#1F1F26",
        "guide_line": "#18181F",
        "baseline": "#27272A",
        "ink_primary": "#FAFAFA",
        "ink_secondary": "#D4D4D8",
        "ink_muted": "#A1A1AA",
        "ink_faint": "#71717A",
        "accent": "#F59E0B",
        "accent_dot": "#F59E0B",
        "bar_fill": "#D4D4D8",
        "bar_zero": "#23232A",
        "lang_primary": "#FAFAFA",
        "lang_secondary": "#F59E0B",
        "lang_other": "#3F3F46",
    },
}

SHIPPING_ITEMS = [
    ("touchstone-eval", "Statistical CI gating & PPI++ judge eval for AI agents"),
    ("pairfect.site", "E2EE realtime couples platform · Supabase RLS & Groq"),
    ("jobpilot · unopened", "Zero-upload browser ATS matcher · Three.js WebGL2"),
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


def rolling_12_month_window(
    now_utc: dt.datetime,
) -> tuple[dt.datetime, dt.datetime, list[tuple[int, int]]]:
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
    return start_dt, now_utc, months


def fetch_github_stats(token: str, now_utc: dt.datetime) -> dict:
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
            "User-Agent": "sajal-profile-generator",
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

    user = body["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]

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

    # Language breakdown across real public code repos
    lang_bytes: dict[str, int] = {}
    for repo in user["repositories"]["nodes"]:
        if repo["name"] in EXCLUDED_LANG_REPOS:
            continue
        for edge in repo["languages"]["edges"]:
            lang = edge["node"]["name"]
            lang_bytes[lang] = lang_bytes.get(lang, 0) + int(edge["size"])

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
    top1_name, top1_val = sorted_langs[0] if len(sorted_langs) >= 1 else ("TypeScript", 1)
    top2_name, top2_val = sorted_langs[1] if len(sorted_langs) >= 2 else ("Python", 0)
    top1_pct = round(top1_val * 100 / total_bytes)
    top2_pct = round(top2_val * 100 / total_bytes)
    other_pct = max(0, 100 - top1_pct - top2_pct)

    peak_item = max(monthly_series, key=lambda x: x["count"], default={"label": "", "count": 0})
    first_y, first_m = months[0]
    last_y, last_m = months[-1]
    if first_y == last_y:
        range_label = f"{calendar.month_abbr[first_m].upper()} – {calendar.month_abbr[last_m].upper()} {last_y}"
    else:
        range_label = f"{calendar.month_abbr[first_m].upper()} {first_y} – {calendar.month_abbr[last_m].upper()} {last_y}"

    return {
        "total": int(cal["totalContributions"]),
        "active_days": active_days,
        "best_streak": best_streak,
        "peak_count": peak_item["count"],
        "peak_label": peak_item["label"],
        "date_range": range_label,
        "months": monthly_series,
        "lang_top1": (top1_name, top1_pct),
        "lang_top2": (top2_name, top2_pct),
        "lang_other_pct": other_pct,
    }


def load_portrait_data_uri() -> str:
    if not PORTRAIT_PATH.exists():
        raise FileNotFoundError(f"Missing graded portrait at {PORTRAIT_PATH}")
    b64 = base64.b64encode(PORTRAIT_PATH.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def render_svg(theme_name: str, stats: dict, portrait_uri: str) -> str:
    t = THEMES[theme_name]
    uid = f"sm-{theme_name}"

    font_sans = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    font_mono = "'JetBrains Mono', 'SFMono-Regular', 'Cascadia Code', Consolas, 'Liberation Mono', Menlo, monospace"

    # Left column: shipping list
    shipping_parts: list[str] = []
    for idx, (title, desc) in enumerate(SHIPPING_ITEMS):
        y_title = 192 + idx * 35
        y_desc = y_title + 14.5
        shipping_parts.append(
            f'  <text x="350" y="{y_title}" font-family="{font_mono}" font-size="11.2" font-weight="600" '
            f'fill="{t["ink_primary"]}">{escape(title)}</text>'
        )
        shipping_parts.append(
            f'  <text x="350" y="{y_desc}" font-family="{font_sans}" font-size="11.3" font-weight="400" '
            f'fill="{t["ink_muted"]}">{escape(desc)}</text>'
        )
    shipping_block = "\n".join(shipping_parts)

    # Language bar math (width = 180px at x=664, y=181)
    l1_name, l1_pct = stats["lang_top1"]
    l2_name, l2_pct = stats["lang_top2"]
    l3_pct = stats["lang_other_pct"]
    bar_total_w = 180.0
    gap = 2.0
    w1 = max(4.0, (bar_total_w - 2 * gap) * (l1_pct / 100.0))
    w2 = max(4.0, (bar_total_w - 2 * gap) * (l2_pct / 100.0))
    w3 = max(0.0, bar_total_w - w1 - w2 - 2 * gap)
    x1 = 664.0
    x2 = x1 + w1 + gap
    x3 = x2 + w2 + gap

    # 12-month segmented architectural bars (x=350..844, baseline y=414)
    months = stats["months"]
    max_count = max((m["count"] for m in months), default=1) or 1
    peak_count = stats["peak_count"]

    chart_left = 350.0
    chart_right = 844.0
    col_step = (chart_right - chart_left) / 12.0
    bar_w = 24.0
    baseline_y = 414.0
    max_segments = 13
    seg_h = 3.4
    seg_gap = 1.8
    seg_pitch = seg_h + seg_gap  # 5.2px -> 13 * 5.2 = 67.6px max height

    bars_parts: list[str] = []
    for idx, item in enumerate(months):
        cx = chart_left + col_step * (idx + 0.5)
        bx = cx - bar_w / 2.0
        count = item["count"]
        label = item["label"]
        is_peak = count > 0 and count == peak_count

        if count == 0:
            bars_parts.append(
                f'    <rect x="{bx:.1f}" y="{baseline_y - 2:.1f}" width="{bar_w:.1f}" height="2" '
                f'rx="1" fill="{t["bar_zero"]}" />'
            )
        else:
            n_segs = max(1, min(max_segments, round((count / max_count) * max_segments)))
            base_fill = t["accent"] if is_peak else t["bar_fill"]
            for s in range(n_segs):
                sy = baseline_y - seg_h - s * seg_pitch
                frac = (s + 1) / n_segs
                op = (0.58 + 0.42 * frac) if is_peak else (0.45 + 0.47 * frac)
                bars_parts.append(
                    f'    <rect x="{bx:.1f}" y="{sy:.1f}" width="{bar_w:.1f}" height="{seg_h:.1f}" '
                    f'rx="0.9" fill="{base_fill}" opacity="{op:.2f}" />'
                )
            top_y = baseline_y - n_segs * seg_pitch
            count_fill = t["accent"] if is_peak else t["ink_secondary"]
            count_weight = "700" if is_peak else "500"
            bars_parts.append(
                f'    <text x="{cx:.1f}" y="{top_y - 5.5:.1f}" text-anchor="middle" '
                f'font-family="{font_mono}" font-size="9.2" font-weight="{count_weight}" '
                f'fill="{count_fill}">{count}</text>'
            )

        label_fill = t["accent"] if is_peak else t["ink_muted"]
        label_weight = "600" if is_peak else "400"
        bars_parts.append(
            f'    <text x="{cx:.1f}" y="432" text-anchor="middle" '
            f'font-family="{font_mono}" font-size="9.2" font-weight="{label_weight}" '
            f'fill="{label_fill}">{escape(label)}</text>'
        )

    bars_block = "\n".join(bars_parts)
    total_str = f"{stats['total']:,}"
    active_str = str(stats["active_days"])
    streak_str = f"{stats['best_streak']} days"
    peak_caption = f"Peak {stats['peak_count']} in {stats['peak_label']}" if stats["peak_count"] > 0 else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 456" width="880" height="456" role="img" aria-label="Sajal Malhotra — Software Engineer and Applied ML Builder">
  <defs>
    <clipPath id="{uid}-frame">
      <rect x="0.5" y="0.5" width="879" height="455" rx="16" />
    </clipPath>
    <clipPath id="{uid}-photo">
      <rect x="0.5" y="0.5" width="313.5" height="455" />
    </clipPath>
    <pattern id="{uid}-dots" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="10" cy="10" r="0.75" fill="{t["grid_dot"]}" opacity="{t["grid_opacity"]}" />
    </pattern>
    <linearGradient id="{uid}-photo-scrim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#09090B" stop-opacity="0" />
      <stop offset="68%" stop-color="#09090B" stop-opacity="0" />
      <stop offset="100%" stop-color="#09090B" stop-opacity="0.82" />
    </linearGradient>
    <linearGradient id="{uid}-photo-edge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#09090B" stop-opacity="0" />
      <stop offset="88%" stop-color="#09090B" stop-opacity="0" />
      <stop offset="100%" stop-color="#09090B" stop-opacity="0.28" />
    </linearGradient>
  </defs>

  <g clip-path="url(#{uid}-frame)">
    <!-- Right Editorial Canvas -->
    <rect x="314" y="0" width="566" height="456" fill="{t["card_bg"]}" />
    <rect x="314" y="0" width="566" height="456" fill="url(#{uid}-dots)" />

    <!-- Left Full-Bleed Leica Monochrome + Selective Amber Portrait -->
    <g clip-path="url(#{uid}-photo)">
      <rect x="0" y="0" width="314" height="456" fill="#09090B" />
      <image href="{portrait_uri}" x="0" y="0" width="314" height="456" preserveAspectRatio="xMidYMid slice" />
      <rect x="0" y="0" width="314" height="456" fill="url(#{uid}-photo-scrim)" />
      <rect x="0" y="0" width="314" height="456" fill="url(#{uid}-photo-edge)" />
      <!-- Minimal Photo Footer Caption -->
      <circle cx="23" cy="428.5" r="2.8" fill="#F59E0B" />
      <text x="33" y="432" font-family="{font_mono}" font-size="10" fill="#EDEDED" opacity="0.92">Jalandhar, IN</text>
      <text x="294" y="432" text-anchor="end" font-family="{font_mono}" font-size="9.5" fill="#A1A1AA" opacity="0.9">NITJ &apos;29</text>
    </g>

    <!-- Crisp Vertical Spine Divider -->
    <line x1="314" y1="0" x2="314" y2="456" stroke="{t["card_border"]}" stroke-width="1" />

    <!-- =============================================================== -->
    <!-- TOP ZONE: IDENTITY                                              -->
    <!-- =============================================================== -->
    <circle cx="353.5" cy="43.5" r="5.5" fill="{t["accent_dot"]}" opacity="0.18" />
    <circle cx="353.5" cy="43.5" r="2.7" fill="{t["accent_dot"]}" />
    <text x="365" y="47" font-family="{font_sans}" font-size="11.2" font-weight="500" fill="{t["ink_muted"]}">Open to Winter &apos;26 &amp; Summer &apos;27 SWE / ML internships</text>
    <text x="844" y="47" text-anchor="end" font-family="{font_mono}" font-size="9.5" fill="{t["ink_faint"]}">@SAJAL-MALHOTRA</text>

    <text x="350" y="96" font-family="{font_sans}" font-size="36" font-weight="700" letter-spacing="-1.1" fill="{t["ink_primary"]}">Sajal Malhotra</text>
    <text x="350" y="123" font-family="{font_sans}" font-size="13.8" font-weight="400" fill="{t["ink_muted"]}">Real-time consumer web apps &amp; statistically evaluated AI tools.</text>

    <line x1="350" y1="146" x2="844" y2="146" stroke="{t["divider"]}" stroke-width="1" />

    <!-- =============================================================== -->
    <!-- MIDDLE ZONE: SHIPPING + LIVE CODEBASE FOOTPRINT                 -->
    <!-- =============================================================== -->
    <text x="350" y="168" font-family="{font_mono}" font-size="9.2" font-weight="600" letter-spacing="1.0" fill="{t["ink_faint"]}">SHIPPING</text>
{shipping_block}

    <!-- Subtle Vertical Split -->
    <line x1="644" y1="162" x2="644" y2="281" stroke="{t["divider"]}" stroke-width="1" />

    <!-- Right Sub-column: Live Codebase & Activity Numbers -->
    <text x="664" y="168" font-family="{font_mono}" font-size="9.2" font-weight="600" letter-spacing="1.0" fill="{t["ink_faint"]}">CODEBASE</text>

    <!-- Live Proportional Language Bar -->
    <rect x="{x1:.1f}" y="180" width="{w1:.1f}" height="5.5" rx="2.2" fill="{t["lang_primary"]}" />
    <rect x="{x2:.1f}" y="180" width="{w2:.1f}" height="5.5" rx="2.2" fill="{t["lang_secondary"]}" />
    <rect x="{x3:.1f}" y="180" width="{w3:.1f}" height="5.5" rx="2.2" fill="{t["lang_other"]}" />

    <!-- Language Legend -->
    <rect x="664" y="196.5" width="5.5" height="5.5" rx="1.2" fill="{t["lang_primary"]}" />
    <text x="674" y="202" font-family="{font_mono}" font-size="9.5" fill="{t["ink_secondary"]}">{escape(l1_name)} {l1_pct}%</text>
    <rect x="664" y="211.5" width="5.5" height="5.5" rx="1.2" fill="{t["lang_secondary"]}" />
    <text x="674" y="217" font-family="{font_mono}" font-size="9.5" fill="{t["ink_secondary"]}">{escape(l2_name)} {l2_pct}%</text>
    <text x="844" y="217" text-anchor="end" font-family="{font_mono}" font-size="9.2" fill="{t["ink_faint"]}">+{l3_pct}% other</text>

    <line x1="664" y1="229" x2="844" y2="229" stroke="{t["divider"]}" stroke-width="1" />

    <!-- Live Telemetry Rows -->
    <text x="664" y="247" font-family="{font_mono}" font-size="9.8" fill="{t["ink_muted"]}">Contributions</text>
    <text x="844" y="247" text-anchor="end" font-family="{font_mono}" font-size="10.2" font-weight="600" fill="{t["ink_primary"]}">{escape(total_str)}</text>

    <text x="664" y="264" font-family="{font_mono}" font-size="9.8" fill="{t["ink_muted"]}">Active days</text>
    <text x="844" y="264" text-anchor="end" font-family="{font_mono}" font-size="10.2" font-weight="600" fill="{t["ink_primary"]}">{escape(active_str)}</text>

    <text x="664" y="281" font-family="{font_mono}" font-size="9.8" fill="{t["ink_muted"]}">Best streak</text>
    <text x="844" y="281" text-anchor="end" font-family="{font_mono}" font-size="10.2" font-weight="600" fill="{t["accent"]}">{escape(streak_str)}</text>

    <!-- =============================================================== -->
    <!-- BOTTOM ZONE: LIVE 12-MONTH CADENCE                              -->
    <!-- =============================================================== -->
    <line x1="350" y1="298" x2="844" y2="298" stroke="{t["divider"]}" stroke-width="1" />

    <text x="350" y="319" font-family="{font_mono}" font-size="9.2" font-weight="600" letter-spacing="0.9" fill="{t["ink_faint"]}">ACTIVITY · {escape(stats["date_range"])}</text>
    <text x="844" y="319" text-anchor="end" font-family="{font_mono}" font-size="9.5" font-weight="600" fill="{t["accent"]}">{escape(peak_caption)}</text>

    <!-- Quiet Baseline & Mid Guide -->
    <line x1="350" y1="380" x2="844" y2="380" stroke="{t["guide_line"]}" stroke-width="1" stroke-dasharray="3 3" />
    <line x1="350" y1="415" x2="844" y2="415" stroke="{t["baseline"]}" stroke-width="1" />

    <!-- 12-Month Segmented Bars -->
    <g>
{bars_block}
    </g>
  </g>

  <!-- Crisp Outer Hairline Frame -->
  <rect x="0.5" y="0.5" width="879" height="455" rx="16" fill="none" stroke="{t["card_border"]}" stroke-width="1" />
</svg>
'''


def main() -> int:
    now_utc = dt.datetime.now(dt.timezone.utc)
    token = get_github_token()
    stats = fetch_github_stats(token, now_utc)
    portrait_uri = load_portrait_data_uri()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        svg_content = render_svg(theme, stats, portrait_uri)
        out_path = ASSETS_DIR / f"dossier-{theme}.svg"
        out_path.write_text(svg_content, encoding="utf-8", newline="\n")
        print(f"Wrote {out_path} ({len(svg_content):,} bytes)")

    print(
        f"Stats ({stats['date_range']}): "
        f"{stats['total']} contributions, "
        f"{stats['active_days']} active days, "
        f"{stats['best_streak']}d best streak, "
        f"peak {stats['peak_count']} in {stats['peak_label']}, "
        f"langs: {stats['lang_top1']} / {stats['lang_top2']} / other {stats['lang_other_pct']}%"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
