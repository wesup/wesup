#!/usr/bin/env python3
"""Generate the UNIT // WESUP-01 Teenage Engineering GitHub profile instrument.

Pure Python 3 stdlib:
- Builds animated light & dark main instrument SVGs (with real Unbounded vector paths)
- Supports 3 live animated OLED modes: sine | pulse | radar
- Builds tactile control-deck button SVGs (interactive via GitHub Issues + Actions)
- Auto-fetches public GitHub repos & PRs and renders matching hardware cartridge SVGs
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
STATE_PATH = ROOT / "unit" / "state.json"
GLYPHS_PATH = ROOT / "scripts" / "glyphs.json"
README_PATH = ROOT / "README.md"

USERNAME = os.environ.get("GITHUB_ACTOR_OVERRIDE", "wesup")
REPO = os.environ.get("GITHUB_REPOSITORY", "wesup/wesup")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

VALID_MODES = ("sine", "pulse", "radar")
ISSUE_RE = re.compile(r"^unit\|(?:mode\|(sine|pulse|radar)|ping)$")
SAFE_USER_RE = re.compile(r"^[A-Za-z0-9-]{1,39}$")


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def gh_get(url: str) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-unit-sync",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = Request(url, headers=headers)
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_public_data(user: str) -> tuple[list[dict], list[dict], int]:
    repos_raw = gh_get(f"https://api.github.com/users/{user}/repos?type=owner&sort=updated&per_page=30")
    total_public = sum(1 for r in repos_raw if not r.get("private"))
    own_repos = []
    for r in repos_raw:
        if r.get("private") or r.get("archived") or r.get("fork"):
            continue
        if r["name"].lower() == user.lower():
            continue
        own_repos.append({
            "name": r["name"],
            "url": r["html_url"],
            "description": (r.get("description") or "Public repository").strip(),
            "language": r.get("language") or "CODE",
            "stars": int(r.get("stargazers_count") or 0),
            "updated": (r.get("pushed_at") or r.get("updated_at") or "")[:10],
        })
    own_repos.sort(key=lambda r: (-r["stars"], r["updated"]), reverse=False)
    own_repos.sort(key=lambda r: (r["stars"], r["updated"]), reverse=True)

    prs_raw = gh_get(
        f"https://api.github.com/search/issues?q=author:{user}+type:pr+is:public&sort=updated&order=desc&per_page=10"
    )
    prs = []
    for it in prs_raw.get("items", []):
        repo_url = it.get("repository_url", "")
        repo_name = "/".join(repo_url.rstrip("/").split("/")[-2:])
        if repo_name.lower().startswith(f"{user.lower()}/"):
            continue
        prs.append({
            "repo": repo_name,
            "title": it["title"].strip(),
            "url": it["html_url"],
            "state": "merged" if it.get("pull_request", {}).get("merged_at") else it["state"],
            "date": (it.get("closed_at") or it.get("updated_at") or "")[:10],
        })
    return own_repos[:6], prs[:6], total_public


def render_word_paths(word_data: dict, x: float, y: float, fill: str) -> str:
    sc = word_data["scale"]
    parts = []
    for gx, d in word_data["glyphs"]:
        tx = x + gx
        parts.append(
            f'<path d="{d}" transform="translate({tx:.2f},{y:.2f}) scale({sc:.6f},{-sc:.6f})" fill="{fill}"/>'
        )
    return "\n    ".join(parts)


def render_oled_visual(mode: str) -> str:
    # OLED active canvas: x=568..928 (w=360), y=94..186 (h=92), center=(748, 140)
    grid = (
        '<g stroke="#1a232e" stroke-width="0.8">'
        '<line x1="568" y1="117" x2="928" y2="117"/>'
        '<line x1="568" y1="140" x2="928" y2="140" stroke="#253242" stroke-dasharray="3 4"/>'
        '<line x1="568" y1="163" x2="928" y2="163"/>'
        '<line x1="628" y1="94" x2="628" y2="186"/>'
        '<line x1="688" y1="94" x2="688" y2="186"/>'
        '<line x1="748" y1="94" x2="748" y2="186"/>'
        '<line x1="808" y1="94" x2="808" y2="186"/>'
        '<line x1="868" y1="94" x2="868" y2="186"/>'
        "</g>"
    )

    if mode == "pulse":
        heights = [30, 56, 44, 72, 62, 34, 78, 52, 66, 38, 70, 48, 60, 28, 54, 40]
        bars = []
        for i, h in enumerate(heights):
            bx = 576 + i * 22
            cls = f"bar{(i % 5) + 1}"
            color = "#ff5500" if i % 4 == 0 else "#2dd4bf"
            bars.append(
                f'<rect x="{bx}" y="{182 - h}" width="13" height="{h}" rx="2" fill="{color}" '
                f'class="{cls}" style="transform-box:fill-box;transform-origin:bottom center;"/>'
            )
        return grid + "\n      " + "\n      ".join(bars)

    if mode == "radar":
        cx, cy = 748, 140
        return f"""
      <g fill="none" stroke="#1e2d3b" stroke-width="1">
        <circle cx="{cx}" cy="{cy}" r="16"/>
        <circle cx="{cx}" cy="{cy}" r="31"/>
        <circle cx="{cx}" cy="{cy}" r="45"/>
        <line x1="{cx - 52}" y1="{cy}" x2="{cx + 52}" y2="{cy}"/>
        <line x1="{cx}" y1="{cy - 48}" x2="{cx}" y2="{cy + 48}"/>
      </g>
      <g class="radar-sweep" style="transform-origin:{cx}px {cy}px;">
        <path d="M {cx} {cy} L {cx} {cy - 45} A 45 45 0 0 1 {cx + 32} {cy - 32} Z" fill="#2dd4bf" fill-opacity="0.22"/>
        <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - 45}" stroke="#2dd4bf" stroke-width="1.8"/>
      </g>
      <circle cx="{cx + 22}" cy="{cy - 16}" r="3" fill="#ff5500" class="blip1"/>
      <circle cx="{cx - 26}" cy="{cy + 14}" r="2.6" fill="#2dd4bf" class="blip2"/>
      <circle cx="{cx + 12}" cy="{cy + 27}" r="2.4" fill="#fbbf24" class="blip1"/>
      <circle cx="{cx}" cy="{cy}" r="2.5" fill="#f8fafc"/>
      <text x="576" y="114" fill="#2dd4bf" class="mono" font-size="9.5">SCAN: 360°</text>
      <text x="576" y="130" fill="#64748b" class="mono" font-size="9">LOCK: ACTIVE</text>
      <text x="576" y="174" fill="#ff5500" class="mono" font-size="9">TGT: 03</text>
      <text x="842" y="114" fill="#64748b" class="mono" font-size="9">AZM 042</text>
      <text x="842" y="174" fill="#2dd4bf" class="mono" font-size="9">SIG OK</text>
"""

    # Default: sine oscilloscope (2-period seamless tile shifted left)
    # Period = 180px; draw 4 periods = 720px clipped inside 568..928
    sine1 = (
        "M 568 140 "
        "C 598 102, 628 102, 658 140 C 688 178, 718 178, 748 140 "
        "C 778 102, 808 102, 838 140 C 868 178, 898 178, 928 140 "
        "C 958 102, 988 102, 1018 140 C 1048 178, 1078 178, 1108 140"
    )
    sine2 = (
        "M 568 140 "
        "C 598 164, 628 164, 658 140 C 688 116, 718 116, 748 140 "
        "C 778 164, 808 164, 838 140 C 868 116, 898 116, 928 140 "
        "C 958 164, 988 164, 1018 140 C 1048 116, 1078 116, 1108 140"
    )
    return f"""
      {grid}
      <g clip-path="url(#oledClip)">
        <path d="{sine2}" fill="none" stroke="#2dd4bf" stroke-opacity="0.55" stroke-width="1.6" class="wave-slow"/>
        <path d="{sine1}" fill="none" stroke="#ff5500" stroke-width="2.4" stroke-linecap="round" class="wave-fast"/>
      </g>
      <circle cx="924" cy="140" r="3" fill="#ff5500" class="dot-live"/>
"""


def render_speaker_dots(x0: int, y0: int, fill: str) -> str:
    dots = []
    for row in range(5):
        for col in range(10):
            cx = x0 + col * 10
            cy = y0 + row * 9
            dots.append(f'<circle cx="{cx}" cy="{cy}" r="2.1" fill="{fill}"/>')
    return "".join(dots)


def render_barcode(x0: int, y0: int, fill: str) -> str:
    widths = [3, 1.5, 4, 2, 1.5, 5, 2, 3, 1.5, 4, 2, 1.5, 3, 2, 4, 1.5, 2, 5, 2, 3, 1.5, 3, 2, 4]
    bars = []
    x = float(x0)
    for w in widths:
        bars.append(f'<rect x="{x:.1f}" y="{y0}" width="{w}" height="18" fill="{fill}"/>')
        x += w + 2.4
    return "".join(bars)


def render_screw(cx: int, cy: int, stroke: str, fill: str) -> str:
    return (
        f'<g><circle cx="{cx}" cy="{cy}" r="4.5" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        f'<line x1="{cx - 2.6}" y1="{cy - 1.5}" x2="{cx + 2.6}" y2="{cy + 1.5}" stroke="{stroke}" stroke-width="1"/></g>'
    )


def build_unit_svg(theme: str, state: dict, stats: dict, glyphs: dict) -> str:
    dark = theme == "dark"
    if dark:
        chassis = "#15171c"
        topbar_bg = "#1c1f26"
        border = "#30363d"
        dot_pat = "rgba(244,241,234,0.08)"
        text_main = "#f4f1ea"
        text_sub = "#b4bcc8"
        text_muted = "#8b949e"
        accent = "#ff5500"
        accent_soft = "#ff6b2b"
        key_bg = "#20242c"
        key_border = "#353c48"
        key_shadow = "#090a0d"
        key_text = "#e2e8f0"
        right_bg = "#0c0e12"
        knob_bg = "#161920"
        knob_ring = "#3d4654"
        screw_fill = "#1f242d"
        screw_stroke = "#485262"
        speaker_fill = "#2a313d"
        barcode_fill = "#d0d7de"
    else:
        chassis = "#f4f0e8"
        topbar_bg = "#eae4d7"
        border = "#181818"
        dot_pat = "rgba(18,18,18,0.09)"
        text_main = "#111111"
        text_sub = "#2f2f2f"
        text_muted = "#57534e"
        accent = "#ff4d00"
        accent_soft = "#ff4d00"
        key_bg = "#fbf9f4"
        key_border = "#181818"
        key_shadow = "#cfc8b8"
        key_text = "#161616"
        right_bg = "#111215"
        knob_bg = "#1b1d22"
        knob_ring = "#525866"
        screw_fill = "#ded8c8"
        screw_stroke = "#6b665c"
        speaker_fill = "#2d323c"
        barcode_fill = "#f4f0e8"

    mode = state.get("mode", "sine")
    pings = int(state.get("pings", 1))
    last_op = esc(state.get("last_operator", USERNAME))
    sync_date = stats["date"]
    repo_cnt = stats["repos"]
    pr_cnt = stats["prs"]

    gleb_paths = render_word_paths(glyphs["GLEB"], 30, 128, text_main)
    volo_paths = render_word_paths(glyphs["VOLOBUEV"], 30, 178, text_main)
    oled_visual = render_oled_visual(mode)

    keys = [
        ("01", "PYTHON", "#ff4d00"),
        ("02", "LOCAL AI", "#2dd4bf"),
        ("03", "CLI TOOLS", "#f59e0b"),
        ("04", "SIDE LAB", "#34d399"),
    ]
    keys_svg = []
    for i, (num, label, led) in enumerate(keys):
        kx = 30 + i * 121
        keys_svg.append(f"""
      <g transform="translate({kx}, 274)">
        <rect x="0" y="3" width="112" height="48" rx="7" fill="{key_shadow}"/>
        <rect x="0" y="0" width="112" height="48" rx="7" fill="{key_bg}" stroke="{key_border}" stroke-width="1.3"/>
        <circle cx="98" cy="12" r="3.2" fill="{led}"/>
        <text x="10" y="16" fill="{text_muted}" class="mono" font-size="9" font-weight="600">{num}</text>
        <text x="10" y="37" fill="{key_text}" class="mono" font-size="11.5" font-weight="700">{label}</text>
      </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="452" viewBox="0 0 960 452" role="img" aria-label="UNIT WESUP-01 — Gleb Volobuev">
  <defs>
    <pattern id="dotGrid" width="16" height="16" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="{dot_pat}"/>
    </pattern>
    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="4" y2="0" stroke="#ffffff" stroke-opacity="0.035" stroke-width="1"/>
    </pattern>
    <clipPath id="chassisClip">
      <rect x="1" y="1" width="958" height="450" rx="14"/>
    </clipPath>
    <clipPath id="oledClip">
      <rect x="568" y="94" width="360" height="92"/>
    </clipPath>
    <style>
      .mono {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Monaco, Consolas, monospace; }}
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
      .dot-live {{ animation: pulse 1.8s ease-in-out infinite; }}
      .wave-fast {{ animation: waveMove 2.8s linear infinite; }}
      .wave-slow {{ animation: waveMove 4.6s linear infinite; }}
      .knob-a {{ transform-origin: 602px 286px; animation: turnA 7s ease-in-out infinite; }}
      .knob-b {{ transform-origin: 694px 286px; animation: turnB 9s ease-in-out infinite; }}
      .radar-sweep {{ animation: spin 3.8s linear infinite; }}
      .blip1 {{ animation: pulse 1.9s ease-in-out infinite; }}
      .blip2 {{ animation: pulse 2.7s ease-in-out infinite; }}
      .bar1 {{ animation: eq1 1.1s ease-in-out infinite; }}
      .bar2 {{ animation: eq2 1.4s ease-in-out infinite; }}
      .bar3 {{ animation: eq3 0.95s ease-in-out infinite; }}
      .bar4 {{ animation: eq4 1.6s ease-in-out infinite; }}
      .bar5 {{ animation: eq5 1.25s ease-in-out infinite; }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.28; }} }}
      @keyframes waveMove {{ from {{ transform: translateX(0px); }} to {{ transform: translateX(-180px); }} }}
      @keyframes turnA {{ 0%, 100% {{ transform: rotate(-28deg); }} 50% {{ transform: rotate(36deg); }} }}
      @keyframes turnB {{ 0%, 100% {{ transform: rotate(42deg); }} 50% {{ transform: rotate(-34deg); }} }}
      @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes eq1 {{ 0%, 100% {{ transform: scaleY(0.45); }} 50% {{ transform: scaleY(1); }} }}
      @keyframes eq2 {{ 0%, 100% {{ transform: scaleY(0.95); }} 50% {{ transform: scaleY(0.35); }} }}
      @keyframes eq3 {{ 0%, 100% {{ transform: scaleY(0.55); }} 45% {{ transform: scaleY(1); }} }}
      @keyframes eq4 {{ 0%, 100% {{ transform: scaleY(0.85); }} 55% {{ transform: scaleY(0.3); }} }}
      @keyframes eq5 {{ 0%, 100% {{ transform: scaleY(0.4); }} 50% {{ transform: scaleY(0.92); }} }}
    </style>
  </defs>

  <g clip-path="url(#chassisClip)">
    <!-- Base chassis -->
    <rect width="960" height="452" fill="{chassis}"/>
    <rect width="960" height="452" fill="url(#dotGrid)"/>

    <!-- Top status bar -->
    <rect x="0" y="0" width="960" height="44" fill="{topbar_bg}"/>
    <line x1="0" y1="44" x2="960" y2="44" stroke="{border}" stroke-width="1.5"/>

    {render_screw(16, 22, screw_stroke, screw_fill)}
    <text x="34" y="26" fill="{text_main}" class="mono" font-size="11.5" font-weight="700" letter-spacing="1">UNIT // WESUP-01</text>
    <text x="355" y="26" fill="{text_muted}" class="mono" font-size="11" font-weight="600" letter-spacing="1.2">SOFTWARE · AI · DEV TOOLS</text>

    <circle cx="816" cy="22" r="4" fill="{accent}" class="dot-live"/>
    <text x="826" y="26" fill="{text_muted}" class="mono" font-size="10.5" font-weight="600" letter-spacing="0.8">LIVE</text>
    <rect x="866" y="11" width="66" height="22" rx="3.5" fill="{accent}"/>
    <text x="899" y="25.5" text-anchor="middle" fill="#ffffff" class="mono" font-size="10.5" font-weight="700" letter-spacing="1">ACTIVE</text>
    {render_screw(944, 22, screw_stroke, screw_fill)}

    <!-- Left typography & OP-1 keys -->
    <text x="30" y="76" fill="{accent_soft}" class="mono" font-size="11" font-weight="700" letter-spacing="1.2">FIELD INSTRUMENT // GITHUB.COM/WESUP</text>

    <!-- Exact Unbounded 800 display headline paths -->
    {gleb_paths}
    {volo_paths}

    <text x="30" y="216" fill="{text_sub}" class="sans" font-size="15.5" font-weight="500">Python &amp; AI engineer making sharp local-first tools,</text>
    <text x="30" y="238" fill="{text_sub}" class="sans" font-size="15.5" font-weight="500">agent workflows, and weekend software experiments.</text>

    {"".join(keys_svg)}

    <!-- Right hardware OLED + Encoders module -->
    <rect x="536" y="44" width="424" height="304" fill="{right_bg}"/>
    <line x1="536" y1="44" x2="536" y2="348" stroke="{border}" stroke-width="1.5"/>

    <!-- OLED bezel & display -->
    <rect x="558" y="60" width="380" height="162" rx="10" fill="#06080b" stroke="#2a313d" stroke-width="1.5"/>
    <rect x="559" y="61" width="378" height="160" rx="9" fill="url(#scanlines)"/>

    <text x="572" y="80" fill="#ff5500" class="mono" font-size="10" font-weight="700" letter-spacing="0.8">CH-01 · OLED: {mode.upper()}</text>
    <text x="924" y="80" text-anchor="end" fill="#64748b" class="mono" font-size="9.5">SYNC {sync_date}</text>
    <line x1="568" y1="88" x2="928" y2="88" stroke="#18202c" stroke-width="1"/>

    <!-- Live animated OLED screen -->
    {oled_visual}

    <line x1="568" y1="191" x2="928" y2="191" stroke="#18202c" stroke-width="1"/>
    <text x="572" y="210" fill="#94a3b8" class="mono" font-size="10">REPOS <tspan fill="#f8fafc" font-weight="700">{repo_cnt:02d}</tspan> · PR <tspan fill="#f8fafc" font-weight="700">{pr_cnt:02d}</tspan> · PINGS <tspan fill="#ff5500" font-weight="700">{pings:02d}</tspan></text>
    <text x="924" y="210" text-anchor="end" fill="#2dd4bf" class="mono" font-size="10" font-weight="600">OP: @{last_op}</text>

    <!-- Encoder Knob 1 (@wesup) -->
    <g>
      <circle cx="602" cy="286" r="35" fill="#08090c" stroke="#262c36" stroke-width="1.5"/>
      <g class="knob-a">
        <circle cx="602" cy="286" r="28" fill="{knob_bg}" stroke="{knob_ring}" stroke-width="1.5"/>
        <circle cx="602" cy="266" r="4.2" fill="#ff5500"/>
      </g>
      <text x="602" y="335" text-anchor="middle" fill="#8b949e" class="mono" font-size="9.5" letter-spacing="0.8">@WESUP</text>
    </g>

    <!-- Encoder Knob 2 (MODE) -->
    <g>
      <circle cx="694" cy="286" r="35" fill="#08090c" stroke="#262c36" stroke-width="1.5"/>
      <g class="knob-b">
        <circle cx="694" cy="286" r="28" fill="{knob_bg}" stroke="{knob_ring}" stroke-width="1.5"/>
        <circle cx="694" cy="266" r="4.2" fill="#2dd4bf"/>
      </g>
      <text x="694" y="335" text-anchor="middle" fill="#8b949e" class="mono" font-size="9.5" letter-spacing="0.8">{mode.upper()}</text>
    </g>

    <!-- Iconic OP-1 speaker grille + barcode -->
    <g>
      {render_speaker_dots(764, 248, speaker_fill)}
      {render_barcode(762, 304, barcode_fill)}
      <text x="762" y="335" fill="#64748b" class="mono" font-size="8.5" letter-spacing="1.4">SN // WESUP-2026-AI</text>
    </g>

    <!-- Bottom 3-column hardware spec plate -->
    <line x1="0" y1="348" x2="960" y2="348" stroke="{border}" stroke-width="1.5"/>
    <line x1="320" y1="348" x2="320" y2="452" stroke="{border}" stroke-width="1.5"/>
    <line x1="640" y1="348" x2="640" y2="452" stroke="{border}" stroke-width="1.5"/>

    <g transform="translate(26, 376)">
      <text x="0" y="0" fill="{accent_soft}" class="mono" font-size="11" font-weight="700" letter-spacing="1">01 // CRAFT</text>
      <text x="0" y="24" fill="{text_sub}" class="sans" font-size="13.5" font-weight="500">Python, AI agents, local models,</text>
      <text x="0" y="44" fill="{text_sub}" class="sans" font-size="13.5" font-weight="500">CLI utilities &amp; clean automation.</text>
    </g>

    <g transform="translate(346, 376)">
      <text x="0" y="0" fill="{accent_soft}" class="mono" font-size="11" font-weight="700" letter-spacing="1">02 // LAB</text>
      <text x="0" y="24" fill="{text_sub}" class="sans" font-size="13.5" font-weight="500">Agent harnesses, quant backtesters,</text>
      <text x="0" y="44" fill="{text_sub}" class="sans" font-size="13.5" font-weight="500">offline audio/CV &amp; indie prototypes.</text>
    </g>

    <g transform="translate(666, 376)">
      <text x="0" y="0" fill="{accent_soft}" class="mono" font-size="11" font-weight="700" letter-spacing="1">03 // BIAS</text>
      <text x="0" y="24" fill="{text_sub}" class="sans" font-size="13.5" font-weight="500">Small sharp tools over bloated</text>
      <text x="0" y="44" fill="{text_sub}" class="sans" font-size="13.5" font-weight="500">frameworks. Real tests over vibes.</text>
    </g>
  </g>

  <rect x="1" y="1" width="958" height="450" rx="14" fill="none" stroke="{border}" stroke-width="1.5"/>
</svg>
"""


def build_button_svg(label: str, sub: str, active: bool, accent: str = "#ff4d00") -> str:
    bg = "#15171c"
    border = accent if active else "#30363d"
    dot = accent if active else "#475569"
    fg = "#ffffff" if active else "#cbd5e1"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="176" height="38" viewBox="0 0 176 38" role="img" aria-label="{esc(label)}">
  <rect x="1" y="1" width="174" height="36" rx="8" fill="{bg}" stroke="{border}" stroke-width="1.4"/>
  <circle cx="16" cy="19" r="3.6" fill="{dot}"/>
  <text x="29" y="22.5" fill="{fg}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="0.8">{esc(label)}</text>
  <text x="163" y="22" text-anchor="end" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5">{esc(sub)}</text>
</svg>
"""


def build_cartridge_svg(theme: str, slot: str, tag: str, title: str, lines: list[str], meta: str) -> str:
    dark = theme == "dark"
    bg = "#15171c" if dark else "#f4f0e8"
    top = "#1c1f26" if dark else "#eae4d7"
    border = "#30363d" if dark else "#181818"
    fg = "#f4f1ea" if dark else "#111111"
    sub = "#b4bcc8" if dark else "#333333"
    muted = "#8b949e" if dark else "#57534e"
    accent = "#ff5500" if dark else "#ff4d00"

    l1 = esc(lines[0]) if len(lines) > 0 else ""
    l2 = esc(lines[1]) if len(lines) > 1 else ""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="468" height="142" viewBox="0 0 468 142" role="img" aria-label="{esc(title)}">
  <defs>
    <clipPath id="cClip"><rect x="1" y="1" width="466" height="140" rx="11"/></clipPath>
  </defs>
  <g clip-path="url(#cClip)">
    <rect width="468" height="142" fill="{bg}"/>
    <rect width="468" height="32" fill="{top}"/>
    <line x1="0" y1="32" x2="468" y2="32" stroke="{border}" stroke-width="1.3"/>
    <text x="16" y="20" fill="{accent}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="0.8">{esc(slot)}</text>
    <text x="452" y="20" text-anchor="end" fill="{muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" font-weight="600">{esc(tag)}</text>

    <text x="16" y="61" fill="{fg}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="19" font-weight="700" letter-spacing="-0.3">{esc(title)}</text>
    <text x="16" y="84" fill="{sub}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12.8">{l1}</text>
    <text x="16" y="102" fill="{sub}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12.8">{l2}</text>

    <line x1="16" y1="114" x2="452" y2="114" stroke="{border}" stroke-opacity="0.3" stroke-width="1"/>
    <text x="16" y="131" fill="{muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10">{esc(meta)}</text>
    <text x="452" y="131" text-anchor="end" fill="{accent}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" font-weight="700">OPEN ↗</text>
  </g>
  <rect x="1" y="1" width="466" height="140" rx="11" fill="none" stroke="{border}" stroke-width="1.3"/>
</svg>
"""


def issue_url(title: str, body: str) -> str:
    return (
        f"https://github.com/{REPO}/issues/new"
        f"?title={quote(title, safe='')}&body={quote(body, safe='')}"
    )


def wrap_two_lines(text: str, width: int = 62) -> list[str]:
    wrapped = textwrap.wrap(" ".join(text.split()), width=width)
    if not wrapped:
        return ["", ""]
    if len(wrapped) == 1:
        return [wrapped[0], ""]
    second = wrapped[1]
    if len(wrapped) > 2:
        second = second[: max(0, width - 1)].rstrip(" ,.") + "…"
    return [wrapped[0], second]


def generate_all(state: dict, own_repos: list[dict], prs: list[dict], total_public: int) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    glyphs = json.loads(GLYPHS_PATH.read_text(encoding="utf-8"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    stats = {
        "date": today,
        "repos": total_public,
        "prs": len(prs),
    }

    # 1. Main animated instrument SVGs (light & dark)
    (ASSETS / "unit-light.svg").write_text(build_unit_svg("light", state, stats, glyphs), encoding="utf-8")
    (ASSETS / "unit-dark.svg").write_text(build_unit_svg("dark", state, stats, glyphs), encoding="utf-8")

    # 2. Control deck buttons
    mode = state.get("mode", "sine")
    buttons = [
        ("sine", "OLED: SINE", "01", mode == "sine", "#ff5500"),
        ("pulse", "OLED: PULSE", "02", mode == "pulse", "#ff5500"),
        ("radar", "OLED: RADAR", "03", mode == "radar", "#ff5500"),
        ("ping", "PING UNIT", f"#{state.get('pings', 1):02d}", False, "#2dd4bf"),
    ]
    for slug, label, sub, active, color in buttons:
        (ASSETS / f"btn-{slug}.svg").write_text(build_button_svg(label, sub, active, color), encoding="utf-8")

    # 3. Hardware cartridges for public repos & recent OSS PRs
    # Remove stale cartridge files first
    for old in ASSETS.glob("slot-*.svg"):
        old.unlink()

    cartridge_links: list[tuple[str, str, str]] = []  # (slug, url, alt)
    slot_num = 1
    for r in own_repos[:4]:
        slug = f"slot-{slot_num:02d}"
        lines = wrap_two_lines(r["description"], 58)
        star_txt = f"★ {r['stars']} · " if r["stars"] else ""
        meta = f"{star_txt}UPDATED {r['updated']}"
        for theme in ("light", "dark"):
            (ASSETS / f"{slug}-{theme}.svg").write_text(
                build_cartridge_svg(theme, f"SLOT {slot_num:02d} // REPO", r["language"].upper(), r["name"], lines, meta),
                encoding="utf-8",
            )
        cartridge_links.append((slug, r["url"], r["name"]))
        slot_num += 1

    if prs:
        slug = f"slot-{slot_num:02d}"
        top_repo = prs[0]["repo"]
        merged_cnt = sum(1 for p in prs if p["state"] == "merged")
        summary = f"{merged_cnt} merged pull requests — latest: {prs[0]['title']}"
        lines = wrap_two_lines(summary, 58)
        meta = f"{len(prs)} PUBLIC PRs · LATEST {prs[0]['date']}"
        for theme in ("light", "dark"):
            (ASSETS / f"{slug}-{theme}.svg").write_text(
                build_cartridge_svg(theme, f"SLOT {slot_num:02d} // OSS PRs", "CONTRIB", top_repo, lines, meta),
                encoding="utf-8",
            )
        cartridge_links.append((slug, f"https://github.com/pulls?q=is%3Apr+author%3A{USERNAME}+is%3Apublic", top_repo))

    # 4. Build clean README.md
    btn_html = " ".join([
        f'<a href="{issue_url("unit|mode|sine", "Click Create to switch the WESUP-01 OLED display to SINE oscilloscope mode (~10s).")}"><img src="./assets/btn-sine.svg" width="174" alt="OLED SINE"></a>',
        f'<a href="{issue_url("unit|mode|pulse", "Click Create to switch the WESUP-01 OLED display to PULSE spectrum mode (~10s).")}"><img src="./assets/btn-pulse.svg" width="174" alt="OLED PULSE"></a>',
        f'<a href="{issue_url("unit|mode|radar", "Click Create to switch the WESUP-01 OLED display to RADAR sonar mode (~10s).")}"><img src="./assets/btn-radar.svg" width="174" alt="OLED RADAR"></a>',
        f'<a href="{issue_url("unit|ping", "Click Create to ping WESUP-01 and stamp your GitHub handle onto the live OLED screen (~10s).")}"><img src="./assets/btn-ping.svg" width="174" alt="PING UNIT"></a>',
    ])

    cart_blocks = []
    for slug, url, alt in cartridge_links:
        cart_blocks.append(
            f'<a href="{url}">'
            f'<picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="./assets/{slug}-dark.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset="./assets/{slug}-light.svg">'
            f'<img src="./assets/{slug}-light.svg" width="49%" alt="{esc(alt)}">'
            f"</picture>"
            f"</a>"
        )

    cartridges_section = "\n".join(cart_blocks) if cart_blocks else "_No public cartridges mounted yet._"

    readme = f"""<!--
  ┌────────────────────────────────────────────────────────────┐
  │  PCB REV 1.0 // UNIT WESUP-01                              │
  │  You opened the raw README. Respect.                       │
  │                                                            │
  │  [OLED: {mode.upper():<5}]──[ENC-A: @wesup]──[ENC-B: {mode.upper():<5}]         │
  │       │                                                    │
  │  [GITHUB ACTIONS]──[PYTHON STDLIB]──[ZERO EXTERNAL APIs]   │
  └────────────────────────────────────────────────────────────┘
-->

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/unit-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/unit-light.svg">
  <img alt="UNIT // WESUP-01 — Gleb Volobuev" src="./assets/unit-light.svg" width="100%">
</picture>

<p align="center">
  {btn_html}
</p>

<p align="center">
  <sub><samp>click any control above to switch the live OLED waveform or stamp your @handle on the screen via GitHub Actions</samp></sub>
</p>

<br/>

<samp><b>// LOADED CARTRIDGES</b></samp>

<p>
{cartridges_section}
</p>
"""
    README_PATH.write_text(readme, encoding="utf-8")


def sanitize_author(raw: str) -> str:
    raw = raw.strip().lstrip("@")
    return raw if SAFE_USER_RE.match(raw) else "visitor"


def handle_issue(title: str, author: str) -> tuple[bool, str, dict]:
    m = ISSUE_RE.match(title.strip())
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if not m:
        return False, "IGNORED", state

    who = sanitize_author(author)
    state["last_operator"] = who
    state["pings"] = int(state.get("pings", 0)) + 1

    new_mode = m.group(1)
    if new_mode:
        state["mode"] = new_mode
        reply = f"UNIT // WESUP-01 switched to **OLED: {new_mode.upper()}** by @{who} (ping #{state['pings']}). Refresh the profile!"
    else:
        reply = f"Ping #{state['pings']} received — **OP: @{who}** is now live on the WESUP-01 OLED screen!"

    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return True, reply, state


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--handle-issue", action="store_true")
    parser.add_argument("--mode", choices=VALID_MODES, default="")
    parser.add_argument("--reply-file", type=str, default="")
    args = parser.parse_args()

    if args.handle_issue:
        title = os.environ.get("ISSUE_TITLE", "")
        author = os.environ.get("ISSUE_AUTHOR", "visitor")
        handled, reply, state = handle_issue(title, author)
        if args.reply_file:
            Path(args.reply_file).write_text(reply, encoding="utf-8")
        print(reply)
        if not handled:
            return 2
    else:
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if args.mode:
            state["mode"] = args.mode
            STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    own_repos, prs, total_public = fetch_public_data(USERNAME)
    generate_all(state, own_repos, prs, total_public)
    print(f"built unit mode={state['mode']} repos={len(own_repos)} prs={len(prs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
