"""Generate all animated SVG profile cards for the GitHub profile README.

Usage:
    python profile/render.py            # animated cards, live GitHub data if available
    STATIC=1 python profile/render.py   # final-frame static cards (no animations)
"""

from __future__ import annotations

import base64
import html as html_lib
import io
import json
import math
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Paths & Environment
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
CARDS_DIR = ROOT / "cards"
FONTS_DIR = ROOT / "fonts"
ICONS_PATH = ROOT / "icons.json"
CARDS_DIR.mkdir(parents=True, exist_ok=True)

STATIC = os.environ.get("STATIC", "0") == "1"

# ---------------------------------------------------------------------------
# User Configuration
# ---------------------------------------------------------------------------
USERNAME = "TapananshuTripathy"
PROFILE = {
    "name": "Tapananshu Tripathy",
    "username": USERNAME,
    "roles": [
        "AI/ML & Computer Vision Engineer",
        "Deep Learning & GNN Researcher",
        "IoT & Embedded Systems Builder",
        "Full-Stack Applied AI Developer",
    ],
    "location": "Bhubaneswar, Odisha, India",
    "college": "KIIT University · B.Tech CSE (Data Science), 2024–2028",
    "learning": "Deep Learning for Agriculture · Cyber Security · Applied ML · LoRa",
    "email": "tapananshutripathy13052006@outlook.com",
    "linkedin": "https://www.linkedin.com/in/tapananshutripathy/",
    "portfolio": "https://tapananshutripathyportfolio.vercel.app",
    "github": f"https://github.com/{USERNAME}",
    # Competitive programming slots: GitHub-only mode marks these clearly as sample previews
    # until exact platform handles/counts are configured.
    "coding_platforms": [
        {
            "slug": "leetcode",
            "name": "LeetCode",
            "metric_label": "GITHUB-ONLY MODE",
            "metric_value": "Connect Handle",
            "sub": "DSA · Algorithms · Contests",
            "progress": 0.72,
            "color": "#FF8A3D",
            "url": "https://leetcode.com/",
        },
        {
            "slug": "codechef",
            "name": "CodeChef",
            "metric_label": "GITHUB-ONLY MODE",
            "metric_value": "Connect Handle",
            "sub": "Rated Contests · Long & Starters",
            "progress": 0.64,
            "color": "#FF9EB1",
            "url": "https://www.codechef.com/",
        },
        {
            "slug": "geeksforgeeks",
            "name": "GeeksforGeeks",
            "metric_label": "GITHUB-ONLY MODE",
            "metric_value": "Connect Handle",
            "sub": "POTD · Core CS & Practice",
            "progress": 0.78,
            "color": "#8FD694",
            "url": "https://www.geeksforgeeks.org/",
        },
        {
            "slug": "hackerrank",
            "name": "HackerRank",
            "metric_label": "GITHUB-ONLY MODE",
            "metric_value": "Connect Handle",
            "sub": "Python · SQL · Problem Solving",
            "progress": 0.84,
            "color": "#FFD45C",
            "url": "https://www.hackerrank.com/",
        },
    ],
}

# Curated fallback / enrichment metadata for real repositories
CURATED_REPOS: dict[str, dict[str, Any]] = {
    "CompTreeGNN": {
        "description": "Computation tree generation and redundancy-aware message passing for scalable multi-layer Graph Neural Networks (L1–L3).",
        "language": "Python",
        "tech": ["python", "pytorch", "numpy", "jupyter"],
    },
    "SkillSpector": {
        "description": "Security scanner for AI agent skills detecting prompt injection, data exfiltration, and unsafe capability patterns.",
        "language": "Python",
        "tech": ["python", "fastapi", "docker", "githubactions"],
    },
    "Traffic-Accident-Severity-Prediction": {
        "description": "End-to-end ML pipeline predicting road accident severity using SMOTE and class weighting on imbalanced crash datasets.",
        "language": "Python",
        "tech": ["python", "scikitlearn", "pandas", "jupyter"],
    },
    "nitr-marks-management-system": {
        "description": "Role-based academic marks management portal built for NIT Rourkela student evaluation, subjects, and grade workflows.",
        "language": "Python",
        "tech": ["python", "flask", "sqlite", "bootstrap"],
    },
    "ShramiKare": {
        "description": "Smart India Hackathon 2025 platform connecting field workers with verified opportunities, civic services, and real-time tracking.",
        "language": "TypeScript",
        "tech": ["typescript", "react", "nodedotjs", "tailwindcss"],
    },
    "odia-panji-streamlit": {
        "description": "Interactive Streamlit web application converting dates between Gregorian and traditional Odia Panji calendars.",
        "language": "Python",
        "tech": ["python", "streamlit", "pandas", "git"],
    },
}

# 36 Tech Stack items on 3 orbital rings (12 per ring)
TECH_RINGS: list[dict[str, Any]] = [
    {
        "title": "AI · VISION · DATA",
        "color": "#FF8A3D",
        "dir": 1,
        "tilt": -13.0,
        "dur": 26.0,
        "items": [
            "python", "pytorch", "tensorflow", "opencv",
            "yolo", "mediapipe", "scikitlearn", "keras",
            "numpy", "pandas", "jupyter", "streamlit",
        ],
    },
    {
        "title": "WEB · APIS · FRAMEWORKS",
        "color": "#8FD694",
        "dir": -1,
        "tilt": 13.0,
        "dur": 28.0,
        "items": [
            "javascript", "typescript", "react", "nextdotjs",
            "flask", "fastapi", "django", "nodedotjs",
            "express", "tailwindcss", "bootstrap", "html5",
        ],
    },
    {
        "title": "IOT · CLOUD · INFRA",
        "color": "#FFD45C",
        "dir": 1,
        "tilt": -13.0,
        "dur": 30.0,
        "items": [
            "espressif", "arduino", "raspberrypi", "c",
            "cplusplus", "docker", "kubernetes", "terraform",
            "githubactions", "linux", "git", "postgresql",
        ],
    },
]

# ---------------------------------------------------------------------------
# Palette (Strictly Charcoal, Warm Cream, Tangerine, Butter, Sage, Blush)
# ---------------------------------------------------------------------------
BG = "#0F1012"
BORDER = "#26292E"
SURFACE = "#16181C"
SURFACE_ALT = "#1C1F24"
TEXT = "#F3EEE6"
MUTED = "#A29C94"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
SOLID_CARDS = [TANGERINE, BLUSH, SAGE, BUTTER]

# ---------------------------------------------------------------------------
# Helpers: XML Escaping, Color Adjustment, Formatting
# ---------------------------------------------------------------------------
def esc(value: Any) -> str:
    """Strictly escape &, <, >, quotes for XML/SVG safety."""
    return html_lib.escape(str(value), quote=True)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(round(c)))) for c in rgb))


def mix_hex(a: str, b: str, t: float) -> str:
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return rgb_to_hex((ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t))


def rel_luminance(h: str) -> float:
    r, g, b = (c / 255.0 for c in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def darken_for_cream(h: str) -> str:
    """Darken very light brand colors so icons stay crisp on glossy cream 3D balls."""
    lum = rel_luminance(h)
    if lum > 0.65:
        return mix_hex(h, "#221E18", 0.48)
    if lum > 0.52:
        return mix_hex(h, "#221E18", 0.28)
    return h


def lighten_for_dark(h: str) -> str:
    """Lift very dark brand colors so icons stay readable on charcoal cards."""
    if rel_luminance(h) < 0.16:
        return "#F3EEE6"
    return h


def fmt_num(n: int) -> str:
    if n >= 10000:
        return f"{n / 1000:.1f}k"
    return f"{n:,}"


def fmt_date_short(d_str: str) -> str:
    try:
        dt = datetime.strptime(d_str, "%Y-%m-%d")
        return dt.strftime("%b %d, %Y")
    except Exception:
        return d_str


def fmt_month_day(d_str: str) -> str:
    try:
        dt = datetime.strptime(d_str, "%Y-%m-%d")
        return dt.strftime("%b %d")
    except Exception:
        return d_str


# ---------------------------------------------------------------------------
# Font Management (hmtx Measurement + fontTools Subsetting to Base64 WOFF)
# ---------------------------------------------------------------------------
FONT_SPECS = {
    "b500": ("Bricolage Grotesque", 500, FONTS_DIR / "bricolage-500.woff"),
    "b700": ("Bricolage Grotesque", 700, FONTS_DIR / "bricolage-700.woff"),
    "b800": ("Bricolage Grotesque", 800, FONTS_DIR / "bricolage-800.woff"),
    "mono": ("Fragment Mono", 400, FONTS_DIR / "fragment-mono-400.woff"),
}


class FontManager:
    """Measure text widths from font hmtx and subset fonts per SVG card."""

    def __init__(self) -> None:
        self._metrics: dict[str, tuple[dict[int, str], Any, int]] = {}
        for key, (_, _, path) in FONT_SPECS.items():
            tt = TTFont(path)
            cmap = tt.getBestCmap()
            hmtx = tt["hmtx"]
            upm = tt["head"].unitsPerEm
            self._metrics[key] = (cmap, hmtx, upm)

    def measure(self, font_key: str, text: str, size: float, letter_spacing: float = 0.0) -> float:
        cmap, hmtx, upm = self._metrics[font_key]
        total = 0.0
        fallback_w = hmtx[cmap[ord(" ")]][0] if ord(" ") in cmap else upm * 0.5
        for ch in text:
            code = ord(ch)
            gname = cmap.get(code)
            adv = hmtx[gname][0] if gname and gname in hmtx.metrics else fallback_w
            total += (adv / upm) * size
        if len(text) > 1 and letter_spacing:
            total += (len(text) - 1) * letter_spacing
        return total

    def truncate(self, font_key: str, text: str, size: float, max_width: float) -> str:
        if self.measure(font_key, text, size) <= max_width:
            return text
        ellipsis = "..."
        cur = text
        while cur and self.measure(font_key, cur + ellipsis, size) > max_width:
            cur = cur[:-1]
        return (cur.rstrip() + ellipsis) if cur else ellipsis

    def wrap_lines(
        self,
        font_key: str,
        text: str,
        size: float,
        max_width: float,
        max_lines: int = 2,
    ) -> list[str]:
        words = text.split()
        lines: list[str] = []
        current = ""
        for idx, word in enumerate(words):
            trial = f"{current} {word}".strip()
            if self.measure(font_key, trial, size) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
                if len(lines) == max_lines - 1:
                    rest = " ".join([current] + words[idx + 1 :])
                    lines.append(self.truncate(font_key, rest, size, max_width))
                    return lines
        if current:
            lines.append(self.truncate(font_key, current, size, max_width))
        return lines[:max_lines]

    def build_font_face_css(self, used_chars: dict[str, set[str]]) -> str:
        rules: list[str] = []
        for key, chars in used_chars.items():
            if not chars:
                continue
            family, weight, path = FONT_SPECS[key]
            tt = TTFont(path)
            opts = Options(flavor="woff")
            subsetter = Subsetter(opts)
            subset_text = "".join(sorted(chars | {" "}))
            subsetter.populate(text=subset_text)
            subsetter.subset(tt)
            buf = io.BytesIO()
            tt.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            rules.append(
                f"@font-face {{ font-family: '{family}'; font-weight: {weight}; "
                f"font-style: normal; font-display: swap; "
                f"src: url(data:font/woff;base64,{b64}) format('woff'); }}"
            )
        return "\n".join(rules)


FONTS = FontManager()
ICONS: dict[str, dict[str, str]] = json.loads(ICONS_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# SVG Card Builder (Tracks exact used characters per font automatically)
# ---------------------------------------------------------------------------
class SvgCard:
    """Helper to compose a single SVG card with tracked subsetted fonts."""

    def __init__(self, width: int, height: int, *, radius: int = 18, bg: str = BG, border: str = BORDER) -> None:
        self.w = width
        self.h = height
        self.radius = radius
        self.bg = bg
        self.border = border
        self.used_chars: dict[str, set[str]] = {k: set() for k in FONT_SPECS}
        self.defs: list[str] = []
        self.styles: list[str] = []
        self.body: list[str] = []

    def track(self, font_key: str, s: str) -> None:
        self.used_chars[font_key].update(s)

    def text(
        self,
        x: float,
        y: float,
        content: str,
        *,
        font_key: str = "b500",
        size: float = 14,
        fill: str = TEXT,
        anchor: str = "start",
        cls: str = "",
        extra: str = "",
        letter_spacing: float = 0.0,
    ) -> str:
        self.track(font_key, content)
        family, weight, _ = FONT_SPECS[font_key]
        attrs = [
            f'x="{x:.2f}"',
            f'y="{y:.2f}"',
            f'fill="{fill}"',
            f'font-family="\'{family}\', sans-serif"' if font_key != "mono" else 'font-family="\'Fragment Mono\', monospace"',
            f'font-size="{size}"',
            f'font-weight="{weight}"',
        ]
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if letter_spacing:
            attrs.append(f'letter-spacing="{letter_spacing}"')
        if cls:
            attrs.append(f'class="{cls}"')
        if extra:
            attrs.append(extra)
        return f"<text {' '.join(attrs)}>{esc(content)}</text>"

    def badge_pill(
        self,
        x: float,
        y: float,
        label: str,
        *,
        font_key: str = "mono",
        size: float = 11,
        bg_fill: str = SURFACE,
        stroke: str = BORDER,
        text_fill: str = MUTED,
        pad_x: float = 10,
        height: float = 24,
        radius: float = 999,
        dot_color: str = "",
        cls: str = "",
    ) -> tuple[str, float]:
        tw = FONTS.measure(font_key, label, size)
        dot_w = 12 if dot_color else 0
        w = tw + pad_x * 2 + dot_w
        rx_val = min(radius, height / 2.0)
        parts = [
            f'<g class="{cls}">' if cls else "<g>",
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{height:.2f}" rx="{rx_val:.2f}" ry="{rx_val:.2f}" fill="{bg_fill}" stroke="{stroke}" stroke-width="1"/>',
        ]
        tx = x + pad_x
        if dot_color:
            parts.append(f'<circle cx="{x + pad_x + 3:.2f}" cy="{y + height / 2:.2f}" r="3.5" fill="{dot_color}"/>')
            tx += dot_w
        parts.append(
            self.text(
                tx,
                y + height / 2 + size * 0.35,
                label,
                font_key=font_key,
                size=size,
                fill=text_fill,
            )
        )
        parts.append("</g>")
        return "\n".join(parts), w

    def icon(
        self,
        slug: str,
        cx: float,
        cy: float,
        box_size: float,
        fill: str,
        *,
        opacity: float = 1.0,
    ) -> str:
        ic = ICONS[slug]
        scale = box_size / 24.0
        tx = cx - box_size / 2.0
        ty = cy - box_size / 2.0
        op_attr = f' opacity="{opacity:.2f}"' if opacity < 1.0 else ""
        return (
            f'<g transform="translate({tx:.2f},{ty:.2f}) scale({scale:.4f})"{op_attr}>'
            f'<path d="{ic["path"]}" fill="{fill}"/></g>'
        )

    def render(self, *, wrap_href: str = "") -> str:
        font_css = FONTS.build_font_face_css(self.used_chars)
        reduced_css = (
            "@media (prefers-reduced-motion: reduce) {\n"
            "  *, *::before, *::after { animation: none !important; transition: none !important; }\n"
            "  .rm-hide { opacity: 0 !important; display: none !important; }\n"
            "  .rm-show { opacity: 1 !important; transform: none !important; clip-path: none !important; }\n"
            "}"
        )
        all_styles = "\n".join([font_css] + self.styles + [reduced_css])
        defs_block = "<defs>\n" + "\n".join(self.defs) + "\n</defs>" if self.defs else ""
        frame_bg = (
            f'<rect x="0.75" y="0.75" width="{self.w - 1.5:.2f}" height="{self.h - 1.5:.2f}" '
            f'rx="{self.radius}" fill="{self.bg}" stroke="{self.border}" stroke-width="1.5"/>'
        )
        inner = "\n".join([frame_bg] + self.body)
        if wrap_href:
            inner = f'<a href="{esc(wrap_href)}" target="_blank">\n{inner}\n</a>'
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img">\n'
            f"<style>\n{all_styles}\n</style>\n"
            f"{defs_block}\n"
            f"{inner}\n"
            f"</svg>\n"
        )


# ---------------------------------------------------------------------------
# GitHub GraphQL + Achievements Scraper + Avatar Loader + Sample Fallback
# ---------------------------------------------------------------------------
GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    avatarUrl
    createdAt
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) {
      totalCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        url
        stargazerCount
        primaryLanguage { name color }
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
        repositoryTopics(first: 4) {
          nodes { topic { name } }
        }
      }
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          url
          stargazerCount
          primaryLanguage { name color }
          repositoryTopics(first: 4) {
            nodes { topic { name } }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""


def _http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "profile-card-generator/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _graphql_fetch(username: str, token: str) -> dict[str, Any]:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-card-generator/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        parsed = json.loads(resp.read().decode("utf-8"))
    if "errors" in parsed:
        raise RuntimeError(f"GraphQL errors: {parsed['errors']}")
    return parsed["data"]["user"]


def scrape_achievements(username: str) -> tuple[list[dict[str, str]], bool]:
    """Scrape unlocked achievements and x2/x3 tiers from github.com/USERNAME?tab=achievements."""
    url = f"https://github.com/{username}?tab=achievements"
    try:
        raw = _http_get(url, {"User-Agent": "Mozilla/5.0"}).decode("utf-8", "replace")
        seen: dict[str, dict[str, str]] = {}
        # Match sidebar or tab card blocks containing alt="Achievement: Name" and optional tier label
        pattern = re.compile(
            r'alt="Achievement:\s*([^"]+)"[^>]*>(?:\s*<span[^>]*achievement-tier-label(?:--([a-z]+))?[^>]*>\s*([^<\s]+)\s*</span>)?',
            re.S,
        )
        for m in pattern.finditer(raw):
            name = m.group(1).strip()
            tier_color = (m.group(2) or "default").strip()
            tier_label = (m.group(3) or "").strip()
            if name not in seen or (tier_label and not seen[name]["tier"]):
                seen[name] = {"name": name, "tier": tier_label, "metal": tier_color}
        if seen:
            return list(seen.values()), False
    except Exception:
        pass
    # Fallback matching real observed achievements on TapananshuTripathy's profile
    return [
        {"name": "Quickdraw", "tier": "", "metal": "default"},
        {"name": "Pair Extraordinaire", "tier": "", "metal": "default"},
        {"name": "Pull Shark", "tier": "x2", "metal": "bronze"},
        {"name": "YOLO", "tier": "", "metal": "default"},
    ], True


def fetch_avatar_image(username: str, avatar_url: str | None = None) -> tuple[Image.Image, str, bool]:
    """Fetch avatar from avatars.githubusercontent.com or generate fallback portrait."""
    candidates = [avatar_url] if avatar_url else []
    candidates.append(f"https://avatars.githubusercontent.com/{username}?s=240")
    for url in candidates:
        try:
            raw = _http_get(url, timeout=15)
            img = Image.open(io.BytesIO(raw)).convert("RGB").resize((220, 220), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=88)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return img, f"data:image/jpeg;base64,{b64}", False
        except Exception:
            continue

    # Crisp procedural fallback portrait in our warm charcoal/tangerine/butter/sage palette
    img = Image.new("RGB", (220, 220), (22, 24, 28))
    draw = ImageDraw.Draw(img)
    for y in range(220):
        for x in range(220):
            dx = (x - 110) / 110.0
            dy = (y - 110) / 110.0
            d = math.hypot(dx, dy)
            r = int(32 + 170 * max(0, 1 - d) * (0.6 + 0.4 * math.sin(x * 0.04)))
            g = int(28 + 110 * max(0, 1 - d) * (0.5 + 0.5 * math.cos(y * 0.04)))
            b = int(26 + 55 * max(0, 1 - d))
            img.putpixel((x, y), (min(255, r), min(255, g), min(255, b)))
    draw.ellipse((74, 48, 146, 120), fill=(255, 198, 152))
    draw.pieslice((44, 128, 176, 232), 180, 360, fill=(255, 138, 61))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return img, f"data:image/png;base64,{b64}", True


def build_sample_calendar(end_day: date) -> list[list[dict[str, Any]]]:
    """Generate deterministic 53-week sample calendar when GITHUB_TOKEN is unavailable."""
    start = end_day - timedelta(days=52 * 7 + end_day.weekday() + 1)
    # Align start to Sunday (GitHub weeks start Sunday)
    offset_to_sun = (start.weekday() + 1) % 7
    start = start - timedelta(days=offset_to_sun)
    weeks: list[list[dict[str, Any]]] = []
    cur = start
    idx = 0
    while len(weeks) < 53:
        days = []
        for wd in range(7):
            if cur > end_day:
                cnt = 0
            else:
                wave = math.sin(idx * 0.14) + math.cos(idx * 0.05) + math.sin(wd * 0.9)
                burst = 18 if (idx % 47 == 19) else (12 if idx % 29 == 7 else 0)
                cnt = max(0, int(round((wave + 1.4) * 3.1 + burst)))
                if idx > 300:
                    cnt = max(1, cnt + 3)
            days.append({"date": cur.isoformat(), "contributionCount": cnt, "weekday": wd})
            cur += timedelta(days=1)
            idx += 1
        weeks.append(days)
    return weeks


def compute_streaks(weeks: list[list[dict[str, Any]]]) -> dict[str, Any]:
    days = [d for w in weeks for d in w]
    if not days:
        return {
            "total": 0,
            "start_date": "",
            "end_date": "",
            "current": 0,
            "current_start": "",
            "current_end": "",
            "longest": 0,
            "longest_start": "",
            "longest_end": "",
            "peak_count": 0,
            "peak_date": "",
        }
    total = sum(d["contributionCount"] for d in days)
    peak_day = max(days, key=lambda d: d["contributionCount"])

    # Longest streak
    longest = 0
    l_start = l_end = days[0]["date"]
    run = 0
    r_start = days[0]["date"]
    for d in days:
        if d["contributionCount"] > 0:
            if run == 0:
                r_start = d["date"]
            run += 1
            if run >= longest:
                longest = run
                l_start = r_start
                l_end = d["date"]
        else:
            run = 0

    # Current streak (allowing today to still be 0 if day hasn't ended yet)
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    current = 0
    c_end = days[idx]["date"] if idx >= 0 else days[-1]["date"]
    c_start = c_end
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        c_start = days[idx]["date"]
        idx -= 1

    return {
        "total": total,
        "start_date": days[0]["date"],
        "end_date": days[-1]["date"],
        "current": current,
        "current_start": c_start,
        "current_end": c_end,
        "longest": longest,
        "longest_start": l_start,
        "longest_end": l_end,
        "peak_count": peak_day["contributionCount"],
        "peak_date": peak_day["date"],
    }


def load_data() -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    today = datetime.now(timezone.utc).date()
    is_sample = False
    user: dict[str, Any] | None = None

    if token:
        try:
            user = _graphql_fetch(USERNAME, token)
        except Exception as exc:
            print(f"[warn] GraphQL fetch failed ({exc}); falling back to sample data.")

    if user is None:
        is_sample = True
        weeks = build_sample_calendar(today)
        total_contribs = sum(d["contributionCount"] for w in weeks for d in w)
        commits = int(total_contribs * 0.84)
        prs = 42
        issues = 18
        stars = 40
        followers = 53
        repos_total = 79
        contrib_to = 14
        years = max(1, (today - date(2024, 4, 15)).days / 365.25)
        languages = [
            {"name": "Python", "bytes": 462000, "pct": 46.2},
            {"name": "TypeScript", "bytes": 218000, "pct": 21.8},
            {"name": "JavaScript", "bytes": 134000, "pct": 13.4},
            {"name": "C++", "bytes": 86000, "pct": 8.6},
            {"name": "HTML", "bytes": 58000, "pct": 5.8},
            {"name": "Jupyter", "bytes": 42000, "pct": 4.2},
        ]
        project_names = [
            "CompTreeGNN",
            "SkillSpector",
            "Traffic-Accident-Severity-Prediction",
            "nitr-marks-management-system",
        ]
        projects = []
        for pname in project_names:
            meta = CURATED_REPOS[pname]
            projects.append(
                {
                    "name": pname,
                    "description": meta["description"],
                    "url": f"https://github.com/{USERNAME}/{pname}",
                    "language": meta["language"],
                    "stars": 8 if pname == "CompTreeGNN" else 5,
                    "tech": meta["tech"],
                }
            )
        avatar_url = None
    else:
        cc = user["contributionsCollection"]
        weeks = cc["contributionCalendar"]["weeks"]
        total_contribs = cc["contributionCalendar"]["totalContributions"]
        commits = cc["totalCommitContributions"] + cc.get("restrictedContributionsCount", 0)
        prs = max(user["pullRequests"]["totalCount"], cc["totalPullRequestContributions"])
        issues = max(user["issues"]["totalCount"], cc["totalIssueContributions"])
        repo_nodes = user["repositories"]["nodes"]
        stars = sum(r["stargazerCount"] for r in repo_nodes)
        followers = user["followers"]["totalCount"]
        repos_total = user["repositories"]["totalCount"]
        contrib_to = user["repositoriesContributedTo"]["totalCount"]
        created_dt = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
        years = max(0.5, (datetime.now(timezone.utc) - created_dt).days / 365.25)
        avatar_url = user.get("avatarUrl")

        lang_totals: dict[str, int] = {}
        for r in repo_nodes:
            for edge in r.get("languages", {}).get("edges", []):
                lname = edge["node"]["name"]
                if lname == "Jupyter Notebook":
                    lname = "Jupyter"
                lang_totals[lname] = lang_totals.get(lname, 0) + edge["size"]
        total_bytes = sum(lang_totals.values()) or 1
        sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)
        top_langs = sorted_langs[:5]
        other_bytes = sum(v for _, v in sorted_langs[5:])
        languages = [
            {"name": k, "bytes": v, "pct": round(v / total_bytes * 100, 1)} for k, v in top_langs
        ]
        if other_bytes > 0:
            languages.append({"name": "Other", "bytes": other_bytes, "pct": round(other_bytes / total_bytes * 100, 1)})

        raw_pinned = [n for n in user.get("pinnedItems", {}).get("nodes", []) if n]
        candidates = raw_pinned + [r for r in repo_nodes if r["name"] != USERNAME]
        seen_names: set[str] = set()
        projects = []
        for r in candidates:
            rname = r["name"]
            if rname in seen_names or rname == USERNAME:
                continue
            seen_names.add(rname)
            cur = CURATED_REPOS.get(rname, {})
            desc = (r.get("description") or "").strip()
            if len(desc) < 20 and cur.get("description"):
                desc = cur["description"]
            if not desc:
                desc = f"Open-source project by {USERNAME} built with {(r.get('primaryLanguage') or {}).get('name', 'Python')}."
            lang = (r.get("primaryLanguage") or {}).get("name") or cur.get("language") or "Python"
            tech = cur.get("tech") or _infer_tech(lang, r.get("repositoryTopics", {}).get("nodes", []))
            projects.append(
                {
                    "name": rname,
                    "description": desc,
                    "url": r["url"],
                    "language": lang,
                    "stars": r.get("stargazerCount", 0),
                    "tech": tech,
                }
            )
            if len(projects) == 4:
                break
        # Pad with curated real repos if user has <4 pinned/owned
        for pname, meta in CURATED_REPOS.items():
            if len(projects) == 4:
                break
            if pname not in seen_names:
                projects.append(
                    {
                        "name": pname,
                        "description": meta["description"],
                        "url": f"https://github.com/{USERNAME}/{pname}",
                        "language": meta["language"],
                        "stars": 0,
                        "tech": meta["tech"],
                    }
                )

    achievements, ach_sample = scrape_achievements(USERNAME)
    avatar_img, avatar_data_uri, avatar_sample = fetch_avatar_image(USERNAME, avatar_url)
    streaks = compute_streaks(weeks)

    # Flatten last 60 days for Card 7 (Activity 3D ribbon)
    flat_days = [d for w in weeks for d in w]
    last_60 = flat_days[-60:] if len(flat_days) >= 60 else flat_days

    return {
        "is_sample": is_sample,
        "ach_sample": ach_sample,
        "avatar_sample": avatar_sample,
        "avatar_img": avatar_img,
        "avatar_uri": avatar_data_uri,
        "weeks": weeks,
        "last_60": last_60,
        "streaks": streaks,
        "stats": {
            "commits": commits,
            "stars": stars,
            "prs": prs,
            "issues": issues,
            "followers": followers,
            "repos": repos_total,
            "contributed_to": contrib_to,
            "yearly_contribs": total_contribs,
            "years": years,
        },
        "languages": languages,
        "achievements": achievements,
        "projects": projects,
    }


def _infer_tech(lang: str, topic_nodes: list[dict[str, Any]]) -> list[str]:
    lang_map = {
        "Python": "python",
        "TypeScript": "typescript",
        "JavaScript": "javascript",
        "Jupyter Notebook": "jupyter",
        "Jupyter": "jupyter",
        "C++": "cplusplus",
        "C": "c",
        "HTML": "html5",
    }
    tech = [lang_map.get(lang, "python")]
    for tn in topic_nodes:
        t = tn["topic"]["name"].lower().replace("-", "")
        if t in ICONS and t not in tech:
            tech.append(t)
    for fallback in ["docker", "git", "github", "fastapi"]:
        if len(tech) >= 4:
            break
        if fallback not in tech:
            tech.append(fallback)
    return tech[:4]


# ---------------------------------------------------------------------------
# Card 1: Header (1280 x 430)
# ---------------------------------------------------------------------------
def render_header(data: dict[str, Any]) -> str:
    card = SvgCard(1280, 430)
    cx, cy = 222.0, 196.0
    avatar_r = 84.0

    # Sample ~450 tiles inside circular avatar from PIL image
    img: Image.Image = data["avatar_img"]
    grid_n = 25  # ~445 tiles inside circle of radius 11.95
    tile_px = (avatar_r * 2.0) / grid_n
    sampled = img.resize((grid_n, grid_n), Image.Resampling.BILINEAR)

    tiles_svg: list[str] = []
    for row in range(grid_n):
        for col in range(grid_n):
            nx = (col + 0.5 - grid_n / 2.0) / (grid_n / 2.0)
            ny = (row + 0.5 - grid_n / 2.0) / (grid_n / 2.0)
            dist = math.hypot(nx, ny)
            if dist > 0.98:
                continue
            r, g, b = sampled.getpixel((col, row))
            tx = cx - avatar_r + col * tile_px
            ty = cy - avatar_r + row * tile_px
            ang = math.atan2(ny, nx) + ((row * 31 + col * 17) % 11 - 5) * 0.14
            spread = 95.0 + ((row * 19 + col * 23) % 70)
            dx = math.cos(ang) * spread
            dy = math.sin(ang) * spread
            rot = ((row * 29 + col * 43) % 240) - 120
            delay = ((row + col) % 14) * 0.035 + dist * 0.25
            tiles_svg.append(
                f'<rect class="av-tile" x="{tx:.2f}" y="{ty:.2f}" '
                f'width="{tile_px + 0.55:.2f}" height="{tile_px + 0.55:.2f}" rx="1.6" '
                f'fill="rgb({r},{g},{b})" '
                f'style="--dx:{dx:.1f}px;--dy:{dy:.1f}px;--r:{rot}deg;animation-delay:{delay:.2f}s"/>'
            )

    # 52 radial weekly contribution bars
    weeks = data["weeks"][-52:]
    week_totals = [sum(d["contributionCount"] for d in w) for w in weeks]
    max_wt = max(week_totals) if week_totals and max(week_totals) > 0 else 1
    bars_svg: list[str] = []
    for i, wt in enumerate(week_totals):
        a = -math.pi / 2 + (2 * math.pi * i) / max(1, len(week_totals))
        ratio = wt / max_wt
        r0 = 108.0
        r1 = r0 + 4.0 + 20.0 * math.sqrt(ratio)
        h_idx = 0 if wt == 0 else min(5, 1 + int(ratio * 4.99))
        x0, y0 = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
        x1, y1 = cx + r1 * math.cos(a), cy + r1 * math.sin(a)
        bars_svg.append(
            f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" '
            f'stroke="{HEAT[h_idx]}" stroke-width="4.2" stroke-linecap="round"/>'
        )

    # 8 orbiting tech logos on dashed circle
    orbit_r = 156.0
    orbit_slugs = ["python", "pytorch", "opencv", "react", "docker", "espressif", "fastapi", "git"]
    orbit_items: list[str] = []
    for idx, slug in enumerate(orbit_slugs):
        ang = (2 * math.pi * idx) / len(orbit_slugs)
        ox = orbit_r * math.cos(ang)
        oy = orbit_r * math.sin(ang)
        col = lighten_for_dark(ICONS[slug]["hex"])
        counter_rot = (
            ""
            if STATIC
            else '<animateTransform attributeName="transform" type="rotate" from="0 0 0" to="-360 0 0" dur="28s" repeatCount="indefinite"/>'
        )
        orbit_items.append(
            f'<g transform="translate({ox:.2f},{oy:.2f})"><g>'
            f"{counter_rot}"
            f'<circle cx="0" cy="0" r="16" fill="{SURFACE}" stroke="#2E323A" stroke-width="1.2"/>'
            f'{card.icon(slug, 0, 0, 17, col)}'
            f"</g></g>"
        )

    card.defs.extend(
        [
            f'<clipPath id="av-clip"><circle cx="{cx}" cy="{cy}" r="{avatar_r}"/></clipPath>',
            '<linearGradient id="spin-ring" x1="0%" y1="0%" x2="100%" y2="100%">'
            f'<stop offset="0%" stop-color="{TANGERINE}"/>'
            f'<stop offset="50%" stop-color="{BUTTER}"/>'
            f'<stop offset="100%" stop-color="{SAGE}"/>'
            "</linearGradient>",
            '<linearGradient id="scan-grad" x1="0%" y1="0%" x2="100%" y2="0%">'
            '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
            '<stop offset="45%" stop-color="#FFD45C" stop-opacity="0.45"/>'
            '<stop offset="55%" stop-color="#FFFFFF" stop-opacity="0.72"/>'
            '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
            "</linearGradient>",
        ]
    )

    if not STATIC:
        card.styles.append(
            """
            @keyframes tile-assemble {
              0%, 6%   { transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.22); opacity: 0; }
              18%, 68% { transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 1; }
              80%, 94% { transform: translate(calc(var(--dx) * -0.7), calc(var(--dy) * -0.7)) rotate(calc(var(--r) * -0.8)) scale(0.22); opacity: 0; }
              100%     { transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.22); opacity: 0; }
            }
            @keyframes photo-reveal {
              0%, 20%  { opacity: 0; }
              28%, 66% { opacity: 1; }
              74%, 100%{ opacity: 0; }
            }
            @keyframes scan-sweep {
              0%, 30%  { transform: translateX(-220px) rotate(18deg); opacity: 0; }
              36%      { opacity: 1; }
              48%      { transform: translateX(220px) rotate(18deg); opacity: 0; }
              100%     { transform: translateX(220px) rotate(18deg); opacity: 0; }
            }
            @keyframes ring-spin {
              from { transform: rotate(0deg); }
              to   { transform: rotate(360deg); }
            }
            @keyframes pulse-dot {
              0%, 100% { opacity: 1; transform: scale(1); }
              50%      { opacity: 0.45; transform: scale(1.25); }
            }
            .av-tile { transform-box: fill-box; transform-origin: center; animation: tile-assemble 14s cubic-bezier(.2,.8,.2,1) infinite; }
            .av-photo { animation: photo-reveal 14s ease-in-out infinite; }
            .av-scan { animation: scan-sweep 14s ease-in-out infinite; }
            .spin-ring { transform-origin: 222px 196px; animation: ring-spin 8s linear infinite; }
            .online-pulse { transform-box: fill-box; transform-origin: center; animation: pulse-dot 2s ease-in-out infinite; }
            """
        )

    # Role typewriter setup (4 roles over 16s loop)
    rx = 460.0
    ry = 180.0
    role_size = 18.0
    char_w = FONTS.measure("mono", "M", role_size)
    roles = PROFILE["roles"]

    role_clips: list[str] = []
    role_layers: list[str] = []
    if STATIC:
        w0 = FONTS.measure("mono", roles[0], role_size)
        role_layers.append(card.text(rx + 22, ry, roles[0], font_key="mono", size=role_size, fill=TANGERINE))
        role_layers.append(f'<rect x="{rx + 26 + w0:.2f}" y="{ry - 15:.2f}" width="10" height="19" rx="2" fill="{TANGERINE}"/>')
    else:
        for i, rtext in enumerate(roles):
            rw = FONTS.measure("mono", rtext, role_size)
            n_chars = len(rtext)
            role_clips.append(
                f'<clipPath id="role-clip-{i}"><rect class="rc-{i}" x="{rx + 22:.2f}" y="{ry - 20:.2f}" '
                f'width="0" height="28"/></clipPath>'
            )
            # Each role owns a 25% slice of 16s
            s0 = i * 25
            s_type = s0 + 7
            s_hold = s0 + 20
            s_erase = s0 + 24
            card.styles.append(
                f"@keyframes role-w-{i} {{\n"
                f"  0%, {s0}% {{ width: 0px; }}\n"
                f"  {s_type}%, {s_hold}% {{ width: {rw + 4:.2f}px; }}\n"
                f"  {s_erase}%, 100% {{ width: 0px; }}\n"
                f"}}\n"
                f"@keyframes cursor-x-{i} {{\n"
                f"  0%, {s0 - 0.1 if s0 > 0 else 0}% {{ opacity: {'0' if s0 > 0 else '1'}; transform: translateX(0px); }}\n"
                f"  {s0 + 0.2}% {{ opacity: 1; transform: translateX(0px); }}\n"
                f"  {s_type}%, {s_hold}% {{ opacity: 1; transform: translateX({rw + 3:.2f}px); }}\n"
                f"  {s_erase}% {{ opacity: 1; transform: translateX(0px); }}\n"
                f"  {s_erase + 0.5}%, 100% {{ opacity: 0; transform: translateX(0px); }}\n"
                f"}}\n"
                f".rc-{i} {{ animation: role-w-{i} 16s steps({n_chars}, end) infinite; }}\n"
                f".cur-{i} {{ animation: cursor-x-{i} 16s steps({n_chars}, end) infinite; }}\n"
            )
            role_layers.append(
                f'<g clip-path="url(#role-clip-{i})">'
                + card.text(rx + 22, ry, rtext, font_key="mono", size=role_size, fill=TANGERINE, cls="rm-show" if i == 0 else "rm-hide")
                + "</g>"
            )
            role_layers.append(
                f'<rect class="cur-{i} {"rm-show" if i == 0 else "rm-hide"}" x="{rx + 24:.2f}" y="{ry - 15:.2f}" '
                f'width="10" height="19" rx="2" fill="{TANGERINE}"/>'
            )
        card.defs.extend(role_clips)

    # Avatar layers
    photo_cls = "av-photo rm-show" if not STATIC else ""
    tile_group = "" if STATIC else f'<g clip-path="url(#av-clip)">{"".join(tiles_svg)}</g>'
    scan_group = (
        ""
        if STATIC
        else f'<g clip-path="url(#av-clip)"><rect class="av-scan rm-hide" x="{cx - 45:.2f}" y="{cy - 120:.2f}" width="64" height="240" fill="url(#scan-grad)"/></g>'
    )
    orbit_rot = (
        ""
        if STATIC
        else '<animateTransform attributeName="transform" type="rotate" from="0 0 0" to="360 0 0" dur="28s" repeatCount="indefinite"/>'
    )

    card.body.append(f'<circle cx="{cx}" cy="{cy}" r="{orbit_r}" fill="none" stroke="#2B2F37" stroke-width="1.2" stroke-dasharray="4 7"/>')
    card.body.extend(bars_svg)
    card.body.append(
        f'<circle class="spin-ring" cx="{cx}" cy="{cy}" r="96" fill="none" stroke="url(#spin-ring)" stroke-width="3.5" stroke-dasharray="150 26 78 26"/>'
    )
    card.body.append(f'<circle cx="{cx}" cy="{cy}" r="{avatar_r + 2}" fill="#14161A" stroke="{BORDER}" stroke-width="1.5"/>')
    card.body.append(tile_group)
    card.body.append(
        f'<image class="{photo_cls}" href="{data["avatar_uri"]}" x="{cx - avatar_r:.2f}" y="{cy - avatar_r:.2f}" '
        f'width="{avatar_r * 2:.2f}" height="{avatar_r * 2:.2f}" clip-path="url(#av-clip)" preserveAspectRatio="xMidYMid slice"/>'
    )
    card.body.append(scan_group)
    card.body.append(f'<g transform="translate({cx},{cy})">{orbit_rot}{"".join(orbit_items)}</g>')

    # Status bubble tucked cleanly below the orbit ring with full clearance
    status_label = "shipping AI + IoT"
    status_pill, sw = card.badge_pill(
        cx - (FONTS.measure("mono", status_label, 11) + 32) / 2.0,
        384,
        status_label,
        font_key="mono",
        size=11,
        bg_fill="#181B20",
        stroke="#2E323A",
        text_fill=TEXT,
        dot_color=SAGE,
        height=24,
    )
    card.body.append(status_pill)

    # Right column: terminal prompt, name, typewriter, info lines, stat pills
    card.body.append(card.text(rx, 60, "~/github", font_key="mono", size=14, fill=SAGE))
    w_gh = FONTS.measure("mono", "~/github", 14)
    card.body.append(card.text(rx + w_gh + 8, 60, "$", font_key="mono", size=14, fill=TANGERINE))
    card.body.append(card.text(rx + w_gh + 24, 60, "whoami", font_key="mono", size=14, fill=TEXT))

    if data["is_sample"]:
        sp, spw = card.badge_pill(1240 - 115, 40, "SAMPLE DATA", size=10.5, text_fill=BUTTER, stroke="#4A3D1D", bg_fill="#1C1912")
        card.body.append(sp)

    # Name in Bricolage 800 at 70px (checked via hmtx)
    name_size = 70.0
    while FONTS.measure("b800", PROFILE["name"], name_size) > 775 and name_size > 48:
        name_size -= 2.0
    card.body.append(card.text(rx - 2, 134, PROFILE["name"], font_key="b800", size=name_size, fill=TEXT, letter_spacing=-0.8))

    # Role typewriter line
    card.body.append(card.text(rx, ry, ">", font_key="mono", size=role_size, fill=SAGE))
    card.body.extend(role_layers)

    # Small drawn SVG icons + info lines
    info_rows = [
        (
            "pin",
            PROFILE["location"],
            TANGERINE,
            f'<path d="M8 1.5a4.5 4.5 0 0 0-4.5 4.5c0 3.4 4.5 8.5 4.5 8.5s4.5-5.1 4.5-8.5A4.5 4.5 0 0 0 8 1.5zm0 6.2a1.7 1.7 0 1 1 0-3.4 1.7 1.7 0 0 1 0 3.4z" fill="{TANGERINE}"/>',
        ),
        (
            "cap",
            PROFILE["college"],
            BUTTER,
            f'<path d="M8 2L1 5.5 8 9l5.5-2.75V11h1.5V5.5L8 2zm-4.5 5.4v3.3c0 1.4 2 2.6 4.5 2.6s4.5-1.2 4.5-2.6V7.4L8 9.65 3.5 7.4z" fill="{BUTTER}"/>',
        ),
        (
            "spark",
            f"Learning: {PROFILE['learning']}",
            SAGE,
            f'<path d="M8 1l1.8 4.4L14.5 7 9.8 8.6 8 13 6.2 8.6 1.5 7l4.7-1.6L8 1z" fill="{SAGE}"/>',
        ),
    ]
    for idx, (_, txt, _, icon_svg) in enumerate(info_rows):
        iy = 224 + idx * 30
        card.body.append(f'<g transform="translate({rx:.2f},{iy - 13:.2f})">{icon_svg}</g>')
        fitted = FONTS.truncate("b500", txt, 14.5, 750)
        card.body.append(card.text(rx + 25, iy, fitted, font_key="b500", size=14.5, fill=MUTED if idx == 2 else TEXT))

    # 4 metric pills at bottom right
    st = data["stats"]
    chips = [
        ("FOLLOWERS", fmt_num(st["followers"]), TANGERINE),
        ("STARS", fmt_num(st["stars"]), BUTTER),
        ("REPOSITORIES", fmt_num(st["repos"]), SAGE),
        ("YEARLY CONTRIBS", fmt_num(st["yearly_contribs"]), BLUSH),
    ]
    chip_w = 182.0
    chip_gap = 16.0
    for idx, (lbl, val, col) in enumerate(chips):
        cx0 = rx + idx * (chip_w + chip_gap)
        cy0 = 326.0
        card.body.append(
            f'<rect x="{cx0:.2f}" y="{cy0:.2f}" width="{chip_w:.2f}" height="68" rx="12" '
            f'fill="{SURFACE}" stroke="{BORDER}" stroke-width="1.2"/>'
        )
        card.body.append(f'<rect x="{cx0 + 14:.2f}" y="{cy0 + 14:.2f}" width="3.5" height="40" rx="2" fill="{col}"/>')
        card.body.append(card.text(cx0 + 28, cy0 + 30, lbl, font_key="mono", size=10.5, fill=MUTED))
        card.body.append(card.text(cx0 + 28, cy0 + 55, val, font_key="b800", size=22, fill=TEXT))

    return card.render()


# ---------------------------------------------------------------------------
# Card 2: About as a Chat App (1280 x 540)
# ---------------------------------------------------------------------------
def render_about(data: dict[str, Any]) -> str:
    card = SvgCard(1280, 540)
    # Header bar
    card.defs.append('<clipPath id="chat-av-clip"><circle cx="52" cy="36" r="18"/></clipPath>')
    card.body.append(f'<rect x="1.5" y="1.5" width="1277" height="68" rx="17" fill="{SURFACE}"/>')
    card.body.append(f'<rect x="1.5" y="52" width="1277" height="18" fill="{SURFACE}"/>')
    card.body.append(f'<line x1="1.5" y1="70" x2="1278.5" y2="70" stroke="{BORDER}" stroke-width="1.2"/>')
    card.body.append(
        f'<image href="{data["avatar_uri"]}" x="34" y="18" width="36" height="36" '
        f'clip-path="url(#chat-av-clip)" preserveAspectRatio="xMidYMid slice"/>'
    )
    card.body.append(f'<circle cx="65" cy="48" r="6" fill="{SURFACE}"/>')
    card.body.append(f'<circle class="online-dot" cx="65" cy="48" r="4.2" fill="{SAGE}"/>')
    card.body.append(card.text(84, 34, PROFILE["name"], font_key="b700", size=16, fill=TEXT))
    card.body.append(card.text(84, 53, "online · usually replies in a commit", font_key="mono", size=11.5, fill=SAGE))
    pill, pw = card.badge_pill(1280 - 190, 24, "#whoami · dev-chat", size=11, text_fill=MUTED)
    card.body.append(pill)

    messages = [
        ("left", "What are you building right now?"),
        ("right", "Real-time CV pipelines (CrimeNetra, wildlife alerts) & ESP32/LoRa IoT nodes."),
        ("left", "What is your core stack & domain?"),
        ("right", "Python, PyTorch, OpenCV, YOLOv8, FastAPI, React, Docker & embedded C."),
        ("left", "Where do you study & intern?"),
        ("right", "B.Tech CSE (Data Science) @ KIIT '28 · Interned @ NIT Rourkela, FlyRank AI & SAIL."),
        ("left", "What drives your engineering mindset?"),
        ("right", "Ship proof-of-value fast, harden edge cases, and build systems that scale."),
    ]

    if not STATIC:
        card.styles.append(
            """
            @keyframes chat-pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.45; } }
            @keyframes dot-bounce { 0%, 60%, 100% { transform: translateY(0px); opacity: 0.45; } 30% { transform: translateY(-4px); opacity: 1; } }
            .online-dot { animation: chat-pulse 2.2s ease-in-out infinite; }
            .tdot-1 { animation: dot-bounce 0.8s ease-in-out infinite; }
            .tdot-2 { animation: dot-bounce 0.8s ease-in-out 0.15s infinite; }
            .tdot-3 { animation: dot-bounce 0.8s ease-in-out 0.3s infinite; }
            """
        )

    y_cur = 90.0
    total_dur = 22.0
    for idx, (side, msg) in enumerate(messages):
        text_size = 14.0
        tw = FONTS.measure("b500", msg, text_size)
        bw = min(760.0, tw + 36.0)
        bh = 40.0
        bx = 38.0 if side == "left" else 1280.0 - 38.0 - bw
        bg_col = SURFACE_ALT if side == "left" else TANGERINE
        stroke_col = "#2B2F37" if side == "left" else "#FF9D5C"
        txt_col = TEXT if side == "left" else "#0F1012"
        font_k = "b500" if side == "left" else "b700"

        # 22s choreography: each message takes ~2.2s slot (typing 0.9s -> bubble pop -> holds until 94% -> resets)
        t_start = idx * 2.15 + 0.4
        t_pop = t_start + 0.95
        p_s = (t_start / total_dur) * 100
        p_p = (t_pop / total_dur) * 100
        p_e = ((t_pop + 0.35) / total_dur) * 100

        if not STATIC:
            card.styles.append(
                f"@keyframes typ-{idx} {{\n"
                f"  0%, {max(0.0, p_s - 0.5):.2f}% {{ opacity: 0; }}\n"
                f"  {p_s:.2f}%, {max(p_s + 0.5, p_p - 0.5):.2f}% {{ opacity: 1; }}\n"
                f"  {p_p:.2f}%, 100% {{ opacity: 0; }}\n"
                f"}}\n"
                f"@keyframes msg-{idx} {{\n"
                f"  0%, {p_p:.2f}% {{ opacity: 0; transform: translateY(8px); }}\n"
                f"  {p_e:.2f}%, 92% {{ opacity: 1; transform: translateY(0px); }}\n"
                f"  97%, 100% {{ opacity: 0; transform: translateY(-4px); }}\n"
                f"}}\n"
                f".typ-{idx} {{ animation: typ-{idx} {total_dur}s ease-in-out infinite; }}\n"
                f".msg-{idx} {{ animation: msg-{idx} {total_dur}s ease-out infinite; }}\n"
            )

            # Typing indicator pill
            tx_ind = 38.0 if side == "left" else 1280.0 - 38.0 - 58.0
            dot_col = MUTED if side == "left" else TANGERINE
            ind_bg = SURFACE_ALT if side == "left" else "#2A1B12"
            ind_stroke = "#2B2F37" if side == "left" else "#5A331C"
            card.body.append(
                f'<g class="typ-{idx} rm-hide">'
                f'<rect x="{tx_ind:.2f}" y="{y_cur + 4:.2f}" width="58" height="30" rx="15" fill="{ind_bg}" stroke="{ind_stroke}" stroke-width="1"/>'
                f'<circle class="tdot-1" cx="{tx_ind + 17:.2f}" cy="{y_cur + 19:.2f}" r="3.2" fill="{dot_col}"/>'
                f'<circle class="tdot-2" cx="{tx_ind + 29:.2f}" cy="{y_cur + 19:.2f}" r="3.2" fill="{dot_col}"/>'
                f'<circle class="tdot-3" cx="{tx_ind + 41:.2f}" cy="{y_cur + 19:.2f}" r="3.2" fill="{dot_col}"/>'
                f"</g>"
            )

        msg_cls = "" if STATIC else f"msg-{idx} rm-show"
        tail_x = bx + 12 if side == "left" else bx + bw - 22
        card.body.append(
            f'<g class="{msg_cls}">'
            f'<rect x="{bx:.2f}" y="{y_cur:.2f}" width="{bw:.2f}" height="{bh:.2f}" rx="14" fill="{bg_col}" stroke="{stroke_col}" stroke-width="1"/>'
            + card.text(bx + 18, y_cur + 25, msg, font_key=font_k, size=text_size, fill=txt_col)
            + "</g>"
        )
        y_cur += 54.0

    return card.render()


# ---------------------------------------------------------------------------
# Card 3: Tech Stack — 36 Tools on 3 Tilted 3D Orbital Rings (1280 x 450)
# ---------------------------------------------------------------------------
def render_tech_stack() -> str:
    card = SvgCard(1280, 450)
    card.body.append(card.text(36, 46, "TECH STACK", font_key="mono", size=12, fill=TANGERINE))
    card.body.append(card.text(130, 46, "· 36 tools on three 3D orbital rings", font_key="mono", size=12, fill=MUTED))

    # Shared glossy cream 3D ball radial gradient
    card.defs.append(
        '<radialGradient id="cream-ball" cx="35%" cy="30%" r="70%" fx="32%" fy="26%">'
        '<stop offset="0%" stop-color="#FFFFFF"/>'
        '<stop offset="52%" stop-color="#EFE8DC"/>'
        '<stop offset="86%" stop-color="#CBC1B1"/>'
        '<stop offset="100%" stop-color="#B7AD9E"/>'
        "</radialGradient>"
    )

    # Pre-define each unique tool ball once in <defs>
    all_slugs = sorted({s for ring in TECH_RINGS for s in ring["items"]})
    for slug in all_slugs:
        col = darken_for_cream(ICONS[slug]["hex"])
        card.defs.append(
            f'<g id="ball-{slug}">'
            f'<ellipse cx="0" cy="21" rx="14" ry="4.5" fill="#000000" opacity="0.38"/>'
            f'<circle cx="0" cy="0" r="21" fill="url(#cream-ball)" stroke="#9A9081" stroke-width="0.9"/>'
            f'<ellipse cx="-7" cy="-9" rx="7.5" ry="4" fill="#FFFFFF" opacity="0.65" transform="rotate(-24 -7 -9)"/>'
            + card.icon(slug, 0, 0, 22, col)
            + "</g>"
        )

    centers = [230.0, 640.0, 1050.0]
    cy_ring = 258.0
    rx, ry = 166.0, 62.0
    steps = 36

    for r_idx, ring in enumerate(TECH_RINGS):
        cx = centers[r_idx]
        tilt_rad = math.radians(ring["tilt"])
        cos_t, sin_t = math.cos(tilt_rad), math.sin(tilt_rad)

        # Ring title in small coloured mono text above each ring
        card.body.append(
            card.text(cx, 96, ring["title"], font_key="mono", size=12.5, fill=ring["color"], anchor="middle", letter_spacing=1.0)
        )

        # Orbit ellipse track (back half & front half separated by center hub)
        track_back = (
            f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="none" stroke="{ring["color"]}" '
            f'stroke-opacity="0.22" stroke-width="1.5" stroke-dasharray="4 5" transform="rotate({ring["tilt"]})"/>'
        )
        track_front = (
            f'<path d="M {-rx} 0 A {rx} {ry} 0 0 0 {rx} 0" fill="none" stroke="{ring["color"]}" '
            f'stroke-opacity="0.55" stroke-width="1.8" transform="rotate({ring["tilt"]})"/>'
        )
        hub = (
            f'<circle cx="0" cy="0" r="42" fill="{SURFACE}" stroke="{ring["color"]}" stroke-opacity="0.45" stroke-width="1.5"/>'
            f'<circle cx="0" cy="0" r="30" fill="#131519" stroke="{BORDER}" stroke-width="1"/>'
            + card.text(0, 5, f"0{r_idx + 1}", font_key="b800", size=20, fill=ring["color"], anchor="middle")
        )

        back_balls: list[str] = []
        front_balls: list[str] = []
        dur = ring["dur"]
        key_times = ";".join(f"{k / steps:.4f}" for k in range(steps + 1))

        for k, slug in enumerate(ring["items"]):
            theta0 = (2 * math.pi * k) / len(ring["items"])
            if STATIC:
                x = rx * math.cos(theta0) * cos_t - ry * math.sin(theta0) * sin_t
                y = rx * math.cos(theta0) * sin_t + ry * math.sin(theta0) * cos_t
                depth = math.sin(theta0)
                sc = 0.72 + 0.38 * ((depth + 1) / 2)
                op = 0.50 + 0.50 * ((depth + 1) / 2)
                el = f'<use href="#ball-{slug}" transform="translate({x:.2f},{y:.2f}) scale({sc:.3f})" opacity="{op:.2f}"/>'
                if depth < 0:
                    back_balls.append(el)
                else:
                    front_balls.append(el)
            else:
                trans_vals = []
                scale_vals = []
                op_back_vals = []
                op_front_vals = []
                for s in range(steps + 1):
                    th = theta0 + ring["dir"] * (2 * math.pi * s) / steps
                    x = rx * math.cos(th) * cos_t - ry * math.sin(th) * sin_t
                    y = rx * math.cos(th) * sin_t + ry * math.sin(th) * cos_t
                    depth = math.sin(th)
                    sc = 0.70 + 0.40 * ((depth + 1) / 2)
                    op = 0.44 + 0.56 * ((depth + 1) / 2)
                    trans_vals.append(f"{x:.1f} {y:.1f}")
                    scale_vals.append(f"{sc:.3f}")
                    op_back_vals.append(f"{op:.2f}" if depth < 0 else "0")
                    op_front_vals.append(f"{op:.2f}" if depth >= 0 else "0")

                anim_t = f'<animateTransform attributeName="transform" type="translate" values="{";".join(trans_vals)}" keyTimes="{key_times}" dur="{dur}s" repeatCount="indefinite"/>'
                anim_s = f'<animateTransform attributeName="transform" type="scale" additive="sum" values="{";".join(scale_vals)}" keyTimes="{key_times}" dur="{dur}s" repeatCount="indefinite"/>'
                anim_ob = f'<animate attributeName="opacity" values="{";".join(op_back_vals)}" keyTimes="{key_times}" calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'
                anim_of = f'<animate attributeName="opacity" values="{";".join(op_front_vals)}" keyTimes="{key_times}" calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'
                back_balls.append(f'<g><use href="#ball-{slug}"/>{anim_t}{anim_s}{anim_ob}</g>')
                front_balls.append(f'<g><use href="#ball-{slug}"/>{anim_t}{anim_s}{anim_of}</g>')

        # Legend pill under each ring listing key items cleanly
        card.body.append(f'<g transform="translate({cx},{cy_ring})">')
        card.body.append(track_back)
        card.body.extend(back_balls)
        card.body.append(hub)
        card.body.append(track_front)
        card.body.extend(front_balls)
        card.body.append("</g>")

        summary = " · ".join(ICONS[s]["title"] for s in ring["items"][:5]) + " + 7 more"
        card.body.append(card.text(cx, 408, summary, font_key="mono", size=10.5, fill=MUTED, anchor="middle"))

    return card.render()


# ---------------------------------------------------------------------------
# Card 4 (Left Half): GitHub Stats — Isometric 3D Bars + Gold Rank Coin (630 x 320)
# ---------------------------------------------------------------------------
def compute_rank(st: dict[str, Any]) -> str:
    score = (
        min(40, math.log10(st["commits"] + 1) * 11)
        + min(20, math.log10(st["prs"] + 1) * 11)
        + min(15, math.log10(st["stars"] + 1) * 7.5)
        + min(15, math.log10(st["followers"] + 1) * 7.5)
        + min(10, math.log10(st["repos"] + 1) * 5)
    )
    if score >= 85:
        return "S"
    if score >= 75:
        return "A+"
    if score >= 65:
        return "A"
    if score >= 55:
        return "A-"
    if score >= 45:
        return "B+"
    return "B"


def render_stats(data: dict[str, Any]) -> str:
    card = SvgCard(630, 320)
    st = data["stats"]
    card.body.append(card.text(28, 38, "GITHUB STATS", font_key="mono", size=12, fill=TANGERINE))
    card.body.append(card.text(28, 60, f"@{USERNAME} · isometric telemetry", font_key="b700", size=16, fill=TEXT))

    metrics = [
        ("Commits", st["commits"], TANGERINE),
        ("Stars", st["stars"], BUTTER),
        ("PRs", st["prs"], SAGE),
        ("Issues", st["issues"], BLUSH),
        ("Repos", st["repos"], "#E6B89C"),
        ("Contrib", st["contributed_to"], "#9BB89A"),
    ]
    max_log = max(math.log10(v + 1) for _, v, _ in metrics) or 1.0

    # Isometric floor grid
    floor_y = 258.0
    card.body.append(
        f'<polygon points="32,{floor_y} 404,{floor_y} 426,{floor_y - 16} 54,{floor_y - 16}" '
        f'fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>'
    )

    if not STATIC:
        card.styles.append(
            """
            @keyframes iso-rise {
              0%   { transform: scaleY(0.04); opacity: 0; }
              18%  { transform: scaleY(1); opacity: 1; }
              90%  { transform: scaleY(1); opacity: 1; }
              100% { transform: scaleY(0.04); opacity: 0; }
            }
            @keyframes val-pop {
              0%, 14%  { opacity: 0; transform: translateY(6px); }
              22%, 90% { opacity: 1; transform: translateY(0px); }
              100%     { opacity: 0; transform: translateY(6px); }
            }
            @keyframes coin-flip {
              0%, 72% { transform: scaleX(1); }
              84%     { transform: scaleX(0.06); }
              94%, 100% { transform: scaleX(1); }
            }
            .iso-bar { transform-box: fill-box; transform-origin: bottom center; animation: iso-rise 9s cubic-bezier(.2,.85,.3,1) infinite; }
            .val-pop { animation: val-pop 9s ease-out infinite; }
            .rank-coin { transform-box: fill-box; transform-origin: center; animation: coin-flip 6s ease-in-out infinite; }
            """
        )

    bar_w = 34.0
    dx_iso = 12.0
    dy_iso = -9.0
    max_h = 148.0

    for idx, (label, val, col) in enumerate(metrics):
        bx = 52.0 + idx * 58.0
        h = max(18.0, (math.log10(val + 1) / max_log) * max_h)
        y_top = floor_y - h
        top_col = mix_hex(col, "#FFFFFF", 0.25)
        right_col = mix_hex(col, "#000000", 0.32)
        delay = idx * 0.14
        bar_cls = "iso-bar rm-show" if not STATIC else ""
        pop_cls = "val-pop rm-show" if not STATIC else ""

        # Isometric 3D bar prism (front face, right face, top diamond)
        front = f'<rect x="{bx:.2f}" y="{y_top:.2f}" width="{bar_w:.2f}" height="{h:.2f}" fill="{col}"/>'
        side = (
            f'<polygon points="{bx + bar_w:.2f},{y_top:.2f} {bx + bar_w + dx_iso:.2f},{y_top + dy_iso:.2f} '
            f'{bx + bar_w + dx_iso:.2f},{floor_y + dy_iso:.2f} {bx + bar_w:.2f},{floor_y:.2f}" fill="{right_col}"/>'
        )
        roof = (
            f'<polygon points="{bx:.2f},{y_top:.2f} {bx + dx_iso:.2f},{y_top + dy_iso:.2f} '
            f'{bx + bar_w + dx_iso:.2f},{y_top + dy_iso:.2f} {bx + bar_w:.2f},{y_top:.2f}" fill="{top_col}"/>'
        )
        card.body.append(
            f'<g class="{bar_cls}" style="animation-delay:{delay:.2f}s">{front}{side}{roof}</g>'
        )
        card.body.append(
            f'<g class="{pop_cls}" style="animation-delay:{delay:.2f}s">'
            + card.text(bx + bar_w / 2 + 4, y_top - 15, fmt_num(val), font_key="mono", size=11, fill=TEXT, anchor="middle")
            + "</g>"
        )
        card.body.append(card.text(bx + bar_w / 2, floor_y + 24, label, font_key="mono", size=10.5, fill=MUTED, anchor="middle"))

    # Gold 3D Rank Coin on the right
    rank = compute_rank(st)
    card.defs.extend(
        [
            '<radialGradient id="gold-coin" cx="35%" cy="30%" r="72%">'
            '<stop offset="0%" stop-color="#FFF5C2"/>'
            f'<stop offset="48%" stop-color="{BUTTER}"/>'
            '<stop offset="86%" stop-color="#D49524"/>'
            '<stop offset="100%" stop-color="#9B6610"/>'
            "</radialGradient>",
            '<linearGradient id="gold-rim" x1="0%" y1="0%" x2="100%" y2="100%">'
            '<stop offset="0%" stop-color="#FFEBA0"/>'
            '<stop offset="100%" stop-color="#8A5708"/>'
            "</linearGradient>",
        ]
    )
    ccx, ccy = 524.0, 166.0
    coin_cls = "rank-coin rm-show" if not STATIC else ""
    card.body.append(f'<ellipse cx="{ccx}" cy="{ccy + 72}" rx="48" ry="9" fill="#000000" opacity="0.45"/>')
    card.body.append(
        f'<g class="{coin_cls}">'
        f'<circle cx="{ccx}" cy="{ccy}" r="60" fill="url(#gold-rim)"/>'
        f'<circle cx="{ccx}" cy="{ccy}" r="53" fill="url(#gold-coin)" stroke="#FFF2B2" stroke-opacity="0.55" stroke-width="1.2"/>'
        f'<circle cx="{ccx}" cy="{ccy}" r="45" fill="none" stroke="#855609" stroke-opacity="0.45" stroke-width="1.2" stroke-dasharray="3 3"/>'
        + card.text(ccx, ccy - 18, "RANK", font_key="mono", size=10.5, fill="#5C3A04", anchor="middle", letter_spacing=1.5)
        + card.text(ccx, ccy + 22, rank, font_key="b800", size=42, fill="#2A1A02", anchor="middle")
        + "</g>"
    )
    card.body.append(card.text(ccx, 266, "OVERALL GRADE", font_key="mono", size=10, fill=MUTED, anchor="middle"))

    return card.render()


# ---------------------------------------------------------------------------
# Card 5 (Right Half): Most Used Languages — Tilted 3D Donut (630 x 320)
# ---------------------------------------------------------------------------
def _arc_pt(cx: float, cy: float, rx: float, ry: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    return cx + rx * math.cos(rad), cy + ry * math.sin(rad)


def _donut_top_path(cx: float, cy: float, rx_o: float, ry_o: float, rx_i: float, ry_i: float, a0: float, a1: float) -> str:
    x0o, y0o = _arc_pt(cx, cy, rx_o, ry_o, a0)
    x1o, y1o = _arc_pt(cx, cy, rx_o, ry_o, a1)
    x1i, y1i = _arc_pt(cx, cy, rx_i, ry_i, a1)
    x0i, y0i = _arc_pt(cx, cy, rx_i, ry_i, a0)
    large = 1 if (a1 - a0) > 180 else 0
    return (
        f"M {x0o:.2f} {y0o:.2f} "
        f"A {rx_o} {ry_o} 0 {large} 1 {x1o:.2f} {y1o:.2f} "
        f"L {x1i:.2f} {y1i:.2f} "
        f"A {rx_i} {ry_i} 0 {large} 0 {x0i:.2f} {y0i:.2f} Z"
    )


def _wall_path(cx: float, cy: float, rx: float, ry: float, a0: float, a1: float, depth: float) -> str:
    x0, y0 = _arc_pt(cx, cy, rx, ry, a0)
    x1, y1 = _arc_pt(cx, cy, rx, ry, a1)
    large = 1 if (a1 - a0) > 180 else 0
    return (
        f"M {x0:.2f} {y0:.2f} "
        f"A {rx} {ry} 0 {large} 1 {x1:.2f} {y1:.2f} "
        f"L {x1:.2f} {y1 + depth:.2f} "
        f"A {rx} {ry} 0 {large} 0 {x0:.2f} {y0 + depth:.2f} Z"
    )


def render_languages(data: dict[str, Any]) -> str:
    card = SvgCard(630, 320)
    langs = data["languages"][:6]
    card.body.append(card.text(28, 38, "MOST USED LANGUAGES", font_key="mono", size=12, fill=SAGE))
    card.body.append(card.text(28, 60, "Code distribution by bytes", font_key="b700", size=16, fill=TEXT))

    slice_palette = [TANGERINE, BUTTER, SAGE, BLUSH, "#E2B593", "#8E939C"]
    cx, cy = 192.0, 174.0
    rx_o, ry_o = 128.0, 74.0
    rx_i, ry_i = 58.0, 34.0
    depth = 24.0

    if not STATIC:
        card.styles.append(
            """
            @keyframes slice-drop {
              0%   { opacity: 0; transform: translateY(-28px); }
              16%, 90% { opacity: 1; transform: translateY(0px); }
              100% { opacity: 0; transform: translateY(-28px); }
            }
            @keyframes top-lift {
              0%, 24% { opacity: 1; transform: translateY(0px); }
              42%, 68%{ opacity: 1; transform: translateY(-13px); }
              84%, 100%{ opacity: 1; transform: translateY(0px); }
            }
            .slice-anim { animation: slice-drop 10s cubic-bezier(.2,.85,.3,1) infinite; }
            .slice-top  { animation: top-lift 10s ease-in-out infinite; }
            """
        )

    card.body.append(f'<ellipse cx="{cx}" cy="{cy + depth + 10}" rx="{rx_o}" ry="{ry_o * 0.9}" fill="#000000" opacity="0.4"/>')

    # Compute slice spans starting at -90 deg
    total_pct = sum(l["pct"] for l in langs) or 100.0
    cur_ang = -90.0
    slices_meta = []
    for idx, lang in enumerate(langs):
        span = (lang["pct"] / total_pct) * 360.0
        slices_meta.append((idx, lang, slice_palette[idx % len(slice_palette)], cur_ang, cur_ang + span))
        cur_ang += span

    # Draw back-to-front by slice midpoint sin(mid) so 3D walls never z-fight
    ordered = sorted(slices_meta, key=lambda item: math.sin(math.radians((item[3] + item[4]) / 2.0)))

    for idx, lang, col, a0, a1 in ordered:
        wall_col = mix_hex(col, "#000000", 0.42)
        inner_wall_col = mix_hex(col, "#000000", 0.56)
        delay = idx * 0.12
        cls = ("slice-top rm-show" if idx == 0 else "slice-anim rm-show") if not STATIC else ""
        parts = [f'<g class="{cls}" style="animation-delay:{delay:.2f}s">']

        # Outer extruded front wall (angles intersecting 0..180 or 360..540)
        for base in (0.0, 360.0):
            s0 = max(a0, base)
            s1 = min(a1, base + 180.0)
            if s1 > s0 + 0.5:
                parts.append(f'<path d="{_wall_path(cx, cy, rx_o, ry_o, s0, s1, depth)}" fill="{wall_col}"/>')

        # Inner hole back wall visible on upper interior (angles intersecting -180..0 or 180..360)
        for base in (-180.0, 180.0):
            s0 = max(a0, base)
            s1 = min(a1, base + 180.0)
            if s1 > s0 + 0.5:
                parts.append(f'<path d="{_wall_path(cx, cy, rx_i, ry_i, s0, s1, depth)}" fill="{inner_wall_col}"/>')

        parts.append(f'<path d="{_donut_top_path(cx, cy, rx_o, ry_o, rx_i, ry_i, a0, a1)}" fill="{col}" stroke="{BG}" stroke-width="1"/>')
        parts.append("</g>")
        card.body.append("\n".join(parts))

    # Percentage legend on the right
    lx = 360.0
    ly = 98.0
    for idx, lang in enumerate(langs):
        col = slice_palette[idx % len(slice_palette)]
        y0 = ly + idx * 34.0
        pct_str = f"{lang['pct']:.1f}%"
        card.body.append(f'<rect x="{lx}" y="{y0 - 9}" width="10" height="10" rx="3" fill="{col}"/>')
        card.body.append(card.text(lx + 18, y0, FONTS.truncate("b500", lang["name"], 13, 130), font_key="b500", size=13, fill=TEXT))
        card.body.append(card.text(598, y0, pct_str, font_key="mono", size=12, fill=MUTED, anchor="end"))
        bar_w = 238.0
        fill_w = max(4.0, (lang["pct"] / max(1.0, langs[0]["pct"])) * bar_w)
        card.body.append(f'<rect x="{lx}" y="{y0 + 7}" width="{bar_w}" height="4" rx="2" fill="{SURFACE_ALT}"/>')
        card.body.append(f'<rect x="{lx}" y="{y0 + 7}" width="{fill_w:.2f}" height="4" rx="2" fill="{col}"/>')

    return card.render()


# ---------------------------------------------------------------------------
# Card 6: Streak Card (1280 x 230)
# ---------------------------------------------------------------------------
def render_streak(data: dict[str, Any]) -> str:
    card = SvgCard(1280, 230)
    sk = data["streaks"]

    card.defs.append(
        '<linearGradient id="streak-ring-grad" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{TANGERINE}"/>'
        f'<stop offset="100%" stop-color="{BUTTER}"/>'
        "</linearGradient>"
    )

    if not STATIC:
        card.styles.append(
            """
            @keyframes flame-flicker {
              0%, 100% { transform: scale(1) rotate(-2deg); }
              50%      { transform: scale(1.08, 1.14) rotate(2deg); }
            }
            @keyframes ring-draw {
              0%   { stroke-dashoffset: 377; }
              30%, 92% { stroke-dashoffset: var(--dash); }
              100% { stroke-dashoffset: 377; }
            }
            .flame { transform-box: fill-box; transform-origin: center bottom; animation: flame-flicker 1.4s ease-in-out infinite; }
            .streak-ring { animation: ring-draw 8s ease-out infinite; }
            """
        )

    # Dividers
    card.body.append(f'<line x1="426" y1="32" x2="426" y2="198" stroke="{BORDER}" stroke-width="1.2"/>')
    card.body.append(f'<line x1="854" y1="32" x2="854" y2="198" stroke="{BORDER}" stroke-width="1.2"/>')

    # Left: Total Contributions
    card.body.append(card.text(213, 56, "TOTAL CONTRIBUTIONS", font_key="mono", size=12, fill=MUTED, anchor="middle"))
    card.body.append(card.text(213, 126, fmt_num(sk["total"]), font_key="b800", size=54, fill=TEXT, anchor="middle"))
    dr_total = f"{fmt_date_short(sk['start_date'])} – {fmt_date_short(sk['end_date'])}"
    card.body.append(card.text(213, 168, dr_total, font_key="mono", size=12, fill=BUTTER, anchor="middle"))

    # Center: Current Streak with animated flame & progress ring
    rcx, rcy, rr = 640.0, 108.0, 60.0
    circ = 2 * math.pi * rr
    ratio = min(1.0, max(0.08, sk["current"] / max(30, sk["longest"] or 30)))
    dash_target = circ * (1.0 - ratio)
    card.body.append(f'<circle cx="{rcx}" cy="{rcy}" r="{rr}" fill="none" stroke="{SURFACE_ALT}" stroke-width="8"/>')
    ring_cls = "streak-ring rm-show" if not STATIC else ""
    card.body.append(
        f'<circle class="{ring_cls}" cx="{rcx}" cy="{rcy}" r="{rr}" fill="none" stroke="url(#streak-ring-grad)" '
        f'stroke-width="8" stroke-linecap="round" stroke-dasharray="{circ:.2f}" '
        f'stroke-dashoffset="{dash_target:.2f}" style="--dash:{dash_target:.2f}" transform="rotate(-90 {rcx} {rcy})"/>'
    )
    # Flame badge at top of ring
    flame_cls = "flame" if not STATIC else ""
    card.body.append(
        f'<g transform="translate({rcx},{rcy - rr})">'
        f'<circle cx="0" cy="0" r="15" fill="{BG}"/>'
        f'<g transform="translate(-10,-14) scale(0.85)"><g class="{flame_cls}">'
        f'<path d="M12 2c1.5 4.2 5 6.3 5 11a5 5 0 0 1-10 0c0-2.6 1.2-4.8 2.6-6.5.2 1.8 1.2 2.9 2.4 3.5C11.3 7.2 11.4 4.5 12 2z" fill="{TANGERINE}"/>'
        f'<path d="M12 9.5c1 2 2.4 3.1 2.4 5a2.4 2.4 0 0 1-4.8 0c0-1.4.8-2.6 2.4-5z" fill="{BUTTER}"/>'
        f"</g></g></g>"
    )
    card.body.append(card.text(rcx, rcy + 15, str(sk["current"]), font_key="b800", size=40, fill=TANGERINE, anchor="middle"))
    card.body.append(card.text(rcx, 192, "CURRENT STREAK", font_key="mono", size=12, fill=TEXT, anchor="middle"))
    dr_cur = f"{fmt_month_day(sk['current_start'])} – {fmt_month_day(sk['current_end'])}"
    card.body.append(card.text(rcx, 212, dr_cur, font_key="mono", size=11, fill=MUTED, anchor="middle"))

    # Right: Longest Streak
    card.body.append(card.text(1067, 56, "LONGEST STREAK", font_key="mono", size=12, fill=MUTED, anchor="middle"))
    card.body.append(card.text(1067, 126, f"{sk['longest']}d", font_key="b800", size=54, fill=SAGE, anchor="middle"))
    dr_long = f"{fmt_date_short(sk['longest_start'])} – {fmt_date_short(sk['longest_end'])}"
    card.body.append(card.text(1067, 168, dr_long, font_key="mono", size=12, fill=MUTED, anchor="middle"))
    card.body.append(
        card.text(1067, 194, f"Peak day: {sk['peak_count']} on {fmt_month_day(sk['peak_date'])}", font_key="mono", size=11, fill=TANGERINE, anchor="middle")
    )

    return card.render()


# ---------------------------------------------------------------------------
# Card 7: Contribution Tetris (1280 x 380)
# ---------------------------------------------------------------------------
def render_tetris(data: dict[str, Any]) -> str:
    card = SvgCard(1280, 380)
    weeks = data["weeks"][-53:]
    n_cols = len(weeks)
    cell = 16.0
    gap = 4.0
    step = cell + gap
    gx0 = 148.0
    gy0 = 152.0
    rail_y = 74.0
    total_dur = 16.0

    card.body.append(card.text(36, 40, "CONTRIBUTION TETRIS", font_key="mono", size=12, fill=TANGERINE))
    card.body.append(card.text(218, 40, f"· {n_cols} weeks × 7 days", font_key="mono", size=12, fill=MUTED))

    # Legend (Less -> More)
    lx = 1044.0
    card.body.append(card.text(lx - 10, 41, "Less", font_key="mono", size=10.5, fill=MUTED, anchor="end"))
    for i, col in enumerate(HEAT):
        card.body.append(f'<rect x="{lx + i * 19:.1f}" y="29" width="14" height="14" rx="3" fill="{col}" stroke="#2A2D33" stroke-width="0.6"/>')
    card.body.append(card.text(lx + len(HEAT) * 19 + 6, 41, "More", font_key="mono", size=10.5, fill=MUTED))

    # Weekday labels
    for wd_idx, wd_lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        card.body.append(card.text(gx0 - 16, gy0 + wd_idx * step + 12, wd_lbl, font_key="mono", size=10.5, fill=MUTED, anchor="end"))

    # Month labels (skip if too close to previous)
    last_mx = -100.0
    last_month = ""
    for c_idx, week in enumerate(weeks):
        if not week:
            continue
        m_lbl = datetime.strptime(week[0]["date"], "%Y-%m-%d").strftime("%b")
        mx = gx0 + c_idx * step
        if m_lbl != last_month and mx - last_mx > 46:
            card.body.append(card.text(mx, gy0 - 14, m_lbl, font_key="mono", size=10.5, fill=MUTED))
            last_mx = mx
            last_month = m_lbl

    # Gantry rail
    rail_x0 = gx0 - 10
    rail_x1 = gx0 + n_cols * step + 6
    card.body.append(f'<line x1="{rail_x0}" y1="{rail_y}" x2="{rail_x1}" y2="{rail_y}" stroke="#343842" stroke-width="5" stroke-linecap="round"/>')
    card.body.append(f'<line x1="{rail_x0}" y1="{rail_y}" x2="{rail_x1}" y2="{rail_y}" stroke="#575D6B" stroke-width="1.5" stroke-dasharray="10 10"/>')

    # Find max count, busiest cell, and today's cell
    all_counts = [d["contributionCount"] for w in weeks for d in w]
    max_c = max(all_counts) if all_counts and max(all_counts) > 0 else 1
    busiest = (0, 0, -1, "")
    last_cell = (0, 0)

    cells_svg: list[str] = []
    mask_rects: list[str] = []

    if not STATIC:
        # Column-by-column drop choreography across 16s loop
        for c_idx in range(n_cols):
            t_start = 0.25 + (c_idx / max(1, n_cols - 1)) * 9.8
            p0 = (t_start / total_dur) * 100
            p1 = ((t_start + 0.38) / total_dur) * 100
            p2 = ((t_start + 0.52) / total_dur) * 100
            card.styles.append(
                f"@keyframes tcol-{c_idx} {{\n"
                f"  0%, {p0:.2f}% {{ opacity: 0; transform: translateY(-48px) scale(0.85); }}\n"
                f"  {p1:.2f}% {{ opacity: 1; transform: translateY(4px) scale(1); }}\n"
                f"  {p2:.2f}%, 85% {{ opacity: 1; transform: translateY(0px) scale(1); }}\n"
                f"  92% {{ opacity: 0.9; transform: scale(1.22); }}\n"
                f"  96%, 100% {{ opacity: 0; transform: scale(0.2); }}\n"
                f"}}\n"
                f".tc-{c_idx} {{ transform-box: fill-box; transform-origin: center; animation: tcol-{c_idx} {total_dur}s ease-out infinite; }}\n"
            )

        card.styles.append(
            f"""
            @keyframes crane-move {{
              0%   {{ transform: translateX({gx0:.1f}px); }}
              63%  {{ transform: translateX({gx0 + (n_cols - 1) * step:.1f}px); }}
              85%  {{ transform: translateX({gx0 + (n_cols - 1) * step:.1f}px); }}
              97%, 100% {{ transform: translateX({gx0:.1f}px); }}
            }}
            @keyframes cable-dip {{
              0%, 50%, 100% {{ transform: scaleY(1); }}
              25% {{ transform: scaleY(1.45); }}
            }}
            @keyframes mask-sweep {{
              0%, 66%  {{ transform: translateX(-280px); opacity: 0; }}
              70%      {{ opacity: 0.85; }}
              83%      {{ transform: translateX(1320px); opacity: 0.85; }}
              86%, 100%{{ transform: translateX(1320px); opacity: 0; }}
            }}
            @keyframes today-pulse {{
              0%, 100% {{ transform: scale(1); opacity: 0.95; }}
              50%      {{ transform: scale(1.38); opacity: 0.25; }}
            }}
            .crane-trolley {{ animation: crane-move 16s linear infinite; }}
            .crane-cable   {{ transform-origin: 8px 18px; animation: cable-dip 0.25s ease-in-out infinite; }}
            .grid-sweep    {{ animation: mask-sweep 16s ease-in-out infinite; }}
            .today-ring    {{ transform-box: fill-box; transform-origin: center; animation: today-pulse 1.8s ease-in-out infinite; }}
            """
        )

    for c_idx, week in enumerate(weeks):
        col_cls = f"tc-{c_idx} rm-show" if not STATIC else ""
        col_rects: list[str] = []
        for r_idx, day in enumerate(week):
            cnt = day["contributionCount"]
            x = gx0 + c_idx * step
            y = gy0 + r_idx * step
            lvl = 0 if cnt == 0 else min(5, 1 + int((cnt / max_c) * 4.99))
            col_rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3.2" fill="{HEAT[lvl]}" '
                f'stroke="#23262C" stroke-width="0.6"/>'
            )
            if cnt > 0:
                mask_rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3.2" fill="#FFFFFF"/>')
            if cnt > busiest[2]:
                busiest = (c_idx, r_idx, cnt, day["date"])
            last_cell = (c_idx, r_idx)
        cells_svg.append(f'<g class="{col_cls}">{"".join(col_rects)}</g>')

    card.body.extend(cells_svg)

    # Light sweep masked strictly to active contribution squares
    if not STATIC:
        card.defs.append(f'<mask id="tetris-mask">{"".join(mask_rects)}</mask>')
        card.defs.append(
            '<linearGradient id="tetris-sweep-grad" x1="0%" y1="0%" x2="100%" y2="0%">'
            '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
            '<stop offset="50%" stop-color="#FFF2C6" stop-opacity="0.72"/>'
            '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
            "</linearGradient>"
        )
        card.body.append(
            f'<g mask="url(#tetris-mask)"><rect class="grid-sweep rm-hide" x="0" y="{gy0 - 10}" width="180" height="165" fill="url(#tetris-sweep-grad)"/></g>'
        )

    # Gantry crane (yellow trolley + cable + claw holding a block)
    crane_x_static = gx0 + (n_cols - 1) * step
    crane_cls = "crane-trolley rm-hide" if not STATIC else ""
    crane_tf = f' transform="translate({crane_x_static:.1f},0)"' if STATIC else ""
    card.body.append(
        f'<g class="{crane_cls}"{crane_tf}>'
        f'<rect x="-6" y="{rail_y - 12}" width="28" height="14" rx="4" fill="{BUTTER}" stroke="#0F1012" stroke-width="1.2"/>'
        f'<circle cx="1" cy="{rail_y - 2}" r="3" fill="#26292E"/>'
        f'<circle cx="15" cy="{rail_y - 2}" r="3" fill="#26292E"/>'
        f'<g class="crane-cable">'
        f'<line x1="8" y1="{rail_y + 2}" x2="8" y2="{rail_y + 22}" stroke="{MUTED}" stroke-width="2"/>'
        f'<path d="M 1 {rail_y + 26} L 8 {rail_y + 20} L 15 {rail_y + 26}" fill="none" stroke="{BUTTER}" stroke-width="2" stroke-linecap="round"/>'
        f'<rect x="3" y="{rail_y + 26}" width="10" height="10" rx="2" fill="{TANGERINE}"/>'
        f"</g></g>"
    )

    # Today pulse ring & Busiest day tooltip (sync visibility to column drops in animated mode)
    tc, tr = last_cell
    tx = gx0 + tc * step
    ty = gy0 + tr * step
    bc, br, bcnt, bdate = busiest
    bx_pt = gx0 + bc * step + cell / 2
    by_pt = gy0 + br * step
    tip_text = f"Peak: {bcnt} on {fmt_month_day(bdate)}"
    tip_w = FONTS.measure("mono", tip_text, 11) + 22
    tip_x = max(32.0, min(1248.0 - tip_w, bx_pt - tip_w / 2))
    tip_y = 318.0

    if not STATIC:
        p_peak = ((0.25 + (bc / max(1, n_cols - 1)) * 9.8 + 0.52) / total_dur) * 100
        p_today = ((0.25 + (tc / max(1, n_cols - 1)) * 9.8 + 0.52) / total_dur) * 100
        card.styles.append(
            f"@keyframes peak-vis {{ 0%, {max(0.0, p_peak - 1):.2f}% {{ opacity: 0; }} {p_peak:.2f}%, 85% {{ opacity: 1; }} 92%, 100% {{ opacity: 0; }} }}\n"
            f"@keyframes today-vis {{ 0%, {max(0.0, p_today - 1):.2f}% {{ opacity: 0; }} {p_today:.2f}%, 85% {{ opacity: 1; }} 92%, 100% {{ opacity: 0; }} }}\n"
            ".peak-wrap { animation: peak-vis 16s ease-out infinite; }\n"
            ".today-wrap { animation: today-vis 16s ease-out infinite; }\n"
        )

    today_wrap_cls = "today-wrap rm-show" if not STATIC else ""
    card.body.append(
        f'<g class="{today_wrap_cls}">'
        f'<rect class="{"today-ring" if not STATIC else ""}" x="{tx - 2:.1f}" y="{ty - 2:.1f}" '
        f'width="{cell + 4}" height="{cell + 4}" rx="4.5" fill="none" stroke="{TANGERINE}" stroke-width="1.8"/>'
        f"</g>"
    )

    peak_wrap_cls = "peak-wrap rm-show" if not STATIC else ""
    card.body.append(
        f'<g class="{peak_wrap_cls}">'
        f'<line x1="{bx_pt:.1f}" y1="{gy0 + 7 * step - 2:.1f}" x2="{bx_pt:.1f}" y2="{tip_y:.1f}" stroke="{TANGERINE}" stroke-width="1" stroke-dasharray="3 3"/>'
        f'<circle cx="{bx_pt:.1f}" cy="{by_pt + cell / 2:.1f}" r="4.5" fill="none" stroke="{BUTTER}" stroke-width="2"/>'
        f'<rect x="{tip_x:.1f}" y="{tip_y:.1f}" width="{tip_w:.1f}" height="28" rx="8" fill="{SURFACE}" stroke="{TANGERINE}" stroke-width="1.2"/>'
        + card.text(tip_x + tip_w / 2, tip_y + 18, tip_text, font_key="mono", size=11, fill=TEXT, anchor="middle")
        + "</g>"
    )

    return card.render()


# ---------------------------------------------------------------------------
# Card 8: Contribution Activity — 60-Day 3D Extruded Ribbon (1280 x 340)
# ---------------------------------------------------------------------------
def render_activity(data: dict[str, Any]) -> str:
    card = SvgCard(1280, 340)
    days = data["last_60"]
    n = len(days)
    card.body.append(card.text(36, 40, "CONTRIBUTION ACTIVITY", font_key="mono", size=12, fill=TANGERINE))
    card.body.append(card.text(226, 40, f"· Last {n} days · 3D extruded ribbon", font_key="mono", size=12, fill=MUTED))

    total_60 = sum(d["contributionCount"] for d in days)
    peak_i = max(range(n), key=lambda i: days[i]["contributionCount"]) if n else 0
    peak_d = days[peak_i] if days else {"contributionCount": 0, "date": ""}
    pill, _ = card.badge_pill(1040, 22, f"{total_60} commits & events (60d)", size=11, text_fill=SAGE)
    card.body.append(pill)

    # Isometric / oblique projection coordinates
    x_left, x_right = 88.0, 1140.0
    base_y = 282.0
    dx_depth = 52.0
    dy_depth = -36.0
    max_c = max((d["contributionCount"] for d in days), default=1) or 1
    max_h = 148.0

    # Isometric floor grid
    for g_row in range(5):
        t = g_row / 4.0
        gx0 = x_left + t * dx_depth
        gx1 = x_right + t * dx_depth
        gy = base_y + t * dy_depth
        card.body.append(f'<line x1="{gx0:.1f}" y1="{gy:.1f}" x2="{gx1:.1f}" y2="{gy:.1f}" stroke="#1E2127" stroke-width="1"/>')
    for g_col in range(13):
        t = g_col / 12.0
        gx = x_left + t * (x_right - x_left)
        card.body.append(f'<line x1="{gx:.1f}" y1="{base_y:.1f}" x2="{gx + dx_depth:.1f}" y2="{base_y + dy_depth:.1f}" stroke="#1E2127" stroke-width="1"/>')

    front_pts: list[tuple[float, float]] = []
    back_pts: list[tuple[float, float]] = []
    heights: list[float] = []
    for i, d in enumerate(days):
        t = i / max(1, n - 1)
        x = x_left + t * (x_right - x_left)
        h = 6.0 + (d["contributionCount"] / max_c) * max_h
        heights.append(h)
        front_pts.append((x, base_y - h))
        back_pts.append((x + dx_depth, base_y + dy_depth - h))

    card.defs.append(
        '<linearGradient id="ribbon-front" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.88"/>'
        '<stop offset="55%" stop-color="#8A3E1B" stop-opacity="0.52"/>'
        f'<stop offset="100%" stop-color="{BG}" stop-opacity="0.22"/>'
        "</linearGradient>"
    )

    if not STATIC:
        card.styles.append(
            """
            @keyframes ribbon-rise {
              0%   { transform: scaleY(0.05); opacity: 0; }
              15%, 92% { transform: scaleY(1); opacity: 1; }
              100% { transform: scaleY(0.05); opacity: 0; }
            }
            .ribbon-3d { transform-origin: 640px 282px; animation: ribbon-rise 12s cubic-bezier(.2,.85,.3,1) infinite; }
            """
        )

    ribbon_parts: list[str] = []
    # Back-to-front: roof quads shaded Butter -> Tangerine by height
    for i in range(n - 1):
        h_avg = (heights[i] + heights[i + 1]) / (2.0 * max_h)
        roof_col = mix_hex(BUTTER, TANGERINE, min(1.0, max(0.0, h_avg)))
        p1 = front_pts[i]
        p2 = front_pts[i + 1]
        p3 = back_pts[i + 1]
        p4 = back_pts[i]
        ribbon_parts.append(
            f'<polygon points="{p1[0]:.2f},{p1[1]:.2f} {p2[0]:.2f},{p2[1]:.2f} '
            f'{p3[0]:.2f},{p3[1]:.2f} {p4[0]:.2f},{p4[1]:.2f}" '
            f'fill="{roof_col}" stroke="{roof_col}" stroke-width="0.6"/>'
        )

    # Front extruded wall face
    ridge_d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in front_pts)
    front_wall_d = ridge_d + f" L {x_right:.2f} {base_y:.2f} L {x_left:.2f} {base_y:.2f} Z"
    ribbon_parts.append(f'<path d="{front_wall_d}" fill="url(#ribbon-front)"/>')
    ribbon_parts.append(f'<path d="{ridge_d}" fill="none" stroke="#FFF2CE" stroke-width="2" stroke-linecap="round"/>')

    # Animated glowing dot riding the ridge via animateMotion
    if not STATIC:
        ribbon_parts.append(
            f'<circle r="6" fill="{BUTTER}" stroke="#FFFFFF" stroke-width="2">'
            f'<animateMotion path="{ridge_d}" dur="7s" repeatCount="indefinite"/>'
            f"</circle>"
        )

    # Peak tag (elevated cleanly above both front and back 3D ribbon ridges)
    px, py = front_pts[peak_i]
    local_min_y = min(
        min(front_pts[j][1], back_pts[j][1])
        for j in range(max(0, peak_i - 4), min(n, peak_i + 5))
    )
    peak_lbl = f"Peak: {peak_d['contributionCount']} · {fmt_month_day(peak_d['date'])}"
    pw = FONTS.measure("mono", peak_lbl, 11) + 20
    ptx = max(36.0, min(1240.0 - pw, px - pw / 2))
    pty = max(56.0, min(py - 46, local_min_y - 32))
    ribbon_parts.append(
        f'<circle cx="{px:.2f}" cy="{py:.2f}" r="4.5" fill="{TANGERINE}" stroke="#FFFFFF" stroke-width="1.5"/>'
        f'<line x1="{px:.2f}" y1="{py - 4:.2f}" x2="{px:.2f}" y2="{pty + 24:.2f}" stroke="{BUTTER}" stroke-width="1"/>'
        f'<rect x="{ptx:.2f}" y="{pty:.2f}" width="{pw:.2f}" height="24" rx="7" fill="{SURFACE}" stroke="{BUTTER}" stroke-width="1.1"/>'
        + card.text(ptx + pw / 2, pty + 16, peak_lbl, font_key="mono", size=11, fill=BUTTER, anchor="middle")
    )

    ribbon_cls = "ribbon-3d rm-show" if not STATIC else ""
    card.body.append(f'<g class="{ribbon_cls}">{"".join(ribbon_parts)}</g>')

    # X-axis date ticks
    for t_idx in [0, 15, 30, 45, n - 1]:
        if 0 <= t_idx < n:
            tx = front_pts[t_idx][0]
            card.body.append(card.text(tx, 312, fmt_month_day(days[t_idx]["date"]), font_key="mono", size=10.5, fill=MUTED, anchor="middle"))

    return card.render()


# ---------------------------------------------------------------------------
# Card 9: Trophy Cabinet — 7 Auto-Ranked 3D Metal Trophies (1280 x 320)
# ---------------------------------------------------------------------------
def render_trophies(data: dict[str, Any]) -> str:
    card = SvgCard(1280, 320)
    st = data["stats"]
    card.body.append(card.text(36, 40, "TROPHY CABINET", font_key="mono", size=12, fill=BUTTER))
    card.body.append(card.text(165, 40, "· Auto-ranked 3D milestones", font_key="mono", size=12, fill=MUTED))

    specs = [
        ("Commits", st["commits"], [100, 500, 1500], fmt_num(st["commits"])),
        ("Stars", st["stars"], [5, 25, 75], fmt_num(st["stars"])),
        ("Pull Requests", st["prs"], [5, 20, 60], fmt_num(st["prs"])),
        ("Repositories", st["repos"], [10, 30, 60], fmt_num(st["repos"])),
        ("Followers", st["followers"], [10, 35, 100], fmt_num(st["followers"])),
        ("Issues", st["issues"], [5, 20, 50], fmt_num(st["issues"])),
        ("Tenure", st["years"], [1.0, 2.0, 4.0], f"{st['years']:.1f}y"),
    ]

    # Cylindrical metal gradients with SMIL turntable shimmer
    metal_defs = {
        "gold": ("#B57913", "#FFEBA0", "#FFF9DC", "#D49524", "#8A5608", "S", BUTTER),
        "silver": ("#6D7480", "#E2E6EE", "#FFFFFF", "#B2B9C5", "#545B66", "A", "#D8DCE3"),
        "bronze": ("#7A3C18", "#E6965E", "#FFD6B8", "#C8733D", "#5E2A0E", "B", "#E6965E"),
    }
    for m_key, (c0, c1, c2, c3, c4, _, _) in metal_defs.items():
        anim_x = (
            ""
            if STATIC
            else '<animate attributeName="x1" values="-60%;40%;-60%" dur="5s" repeatCount="indefinite"/>'
            '<animate attributeName="x2" values="40%;140%;40%" dur="5s" repeatCount="indefinite"/>'
        )
        card.defs.append(
            f'<linearGradient id="metal-{m_key}" x1="0%" y1="0%" x2="100%" y2="0%">'
            f'<stop offset="0%" stop-color="{c0}"/>'
            f'<stop offset="28%" stop-color="{c1}"/>'
            f'<stop offset="48%" stop-color="{c2}"/>'
            f'<stop offset="72%" stop-color="{c3}"/>'
            f'<stop offset="100%" stop-color="{c4}"/>'
            f"{anim_x}</linearGradient>"
        )

    card.defs.append(
        '<linearGradient id="spotlight" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#FFEBA0" stop-opacity="0.16"/>'
        '<stop offset="100%" stop-color="#FFEBA0" stop-opacity="0"/>'
        "</linearGradient>"
    )

    if not STATIC:
        card.styles.append(
            """
            @keyframes trophy-float {
              0%, 100% { transform: translateY(0px); }
              50%      { transform: translateY(-6px); }
            }
            .tr-float { animation: trophy-float 3.6s ease-in-out infinite; }
            """
        )

    for idx, (label, raw_val, thresh, val_str) in enumerate(specs):
        cx = 115.0 + idx * 175.0
        b_th, s_th, g_th = thresh
        if raw_val >= g_th:
            tier, next_th = "gold", g_th
        elif raw_val >= s_th:
            tier, next_th = "silver", g_th
        else:
            tier, next_th = "bronze", s_th if raw_val >= b_th else b_th

        progress = min(1.0, raw_val / max(1e-6, next_th))
        _, _, _, _, _, rank_ltr, accent = metal_defs[tier]
        delay = idx * 0.25
        float_cls = "tr-float" if not STATIC else ""

        # Spotlight cone
        card.body.append(f'<polygon points="{cx - 18},58 {cx + 18},58 {cx + 68},225 {cx - 68},225" fill="url(#spotlight)"/>')

        # 3D Trophy Cup (outer group holds static translate, inner group holds CSS float animation)
        cup = (
            f'<g transform="translate({cx},132)"><g class="{float_cls}" style="animation-delay:{delay:.2f}s">'
            # Handles
            f'<path d="M -24 -28 C -42 -28 -42 -4 -22 2" fill="none" stroke="url(#metal-{tier})" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M 24 -28 C 42 -28 42 -4 22 2" fill="none" stroke="url(#metal-{tier})" stroke-width="5" stroke-linecap="round"/>'
            # Cup body
            f'<path d="M -26 -36 L 26 -36 L 20 2 C 18 18 -18 18 -20 2 Z" fill="url(#metal-{tier})"/>'
            f'<ellipse cx="0" cy="-36" rx="26" ry="5" fill="{accent}" opacity="0.7"/>'
            # Stem & base
            f'<rect x="-6" y="12" width="12" height="18" fill="url(#metal-{tier})"/>'
            f'<path d="M -22 30 L 22 30 L 26 42 L -26 42 Z" fill="url(#metal-{tier})"/>'
            + card.text(0, -8, rank_ltr, font_key="b800", size=22, fill="#1E1508", anchor="middle")
            + "</g></g>"
        )
        card.body.append(cup)

        # 3D Pedestal
        pw = 136.0
        px = cx - pw / 2
        card.body.append(
            f'<polygon points="{px + 10},198 {px + pw - 10},198 {px + pw},212 {px},212" fill="#23262D" stroke="{BORDER}" stroke-width="1"/>'
            f'<rect x="{px}" y="212" width="{pw}" height="74" rx="6" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1.2"/>'
        )
        card.body.append(card.text(cx, 232, label.upper(), font_key="mono", size=10.5, fill=MUTED, anchor="middle"))
        card.body.append(card.text(cx, 256, val_str, font_key="b800", size=18, fill=TEXT, anchor="middle"))
        # Progress bar
        bar_w = 104.0
        card.body.append(f'<rect x="{cx - bar_w / 2:.1f}" y="268" width="{bar_w}" height="5" rx="2.5" fill="{SURFACE_ALT}"/>')
        card.body.append(f'<rect x="{cx - bar_w / 2:.1f}" y="268" width="{max(6.0, bar_w * progress):.1f}" height="5" rx="2.5" fill="{accent}"/>')

    return card.render()


# ---------------------------------------------------------------------------
# Card 10: GitHub Achievements — Hexagon Badges & Drawn Glyphs (1280 x 275)
# ---------------------------------------------------------------------------
def _achievement_glyph(name: str, accent: str) -> str:
    low = name.lower()
    if "quickdraw" in low:
        return (
            f'<circle cx="0" cy="-2" r="18" fill="none" stroke="{accent}" stroke-width="2" stroke-dasharray="4 3"/>'
            f'<path d="M 3 -20 L -9 0 H 0 L -4 18 L 11 -4 H 1 Z" fill="{BUTTER}"/>'
        )
    if "pair" in low:
        return (
            f'<circle cx="-11" cy="-8" r="7" fill="{SAGE}"/>'
            f'<circle cx="11" cy="-8" r="7" fill="{TANGERINE}"/>'
            f'<path d="M -22 14 C -22 3 -2 3 -2 14 Z" fill="{SAGE}" opacity="0.9"/>'
            f'<path d="M 2 14 C 2 3 22 3 22 14 Z" fill="{TANGERINE}" opacity="0.9"/>'
            f'<path d="M -4 -1 L 0 4 L 4 -1" fill="none" stroke="{BUTTER}" stroke-width="2.2" stroke-linecap="round"/>'
        )
    if "shark" in low:
        return (
            f'<path d="M -18 10 C -6 8 -2 -16 6 -20 C 4 -6 8 4 18 10 Z" fill="{accent}"/>'
            f'<path d="M -22 14 Q -8 8 0 14 T 22 14" fill="none" stroke="{BUTTER}" stroke-width="2.5" stroke-linecap="round"/>'
        )
    if "yolo" in low:
        return (
            f'<path d="M 0 -22 C 10 -12 10 4 5 12 H -5 C -10 4 -10 -12 0 -22 Z" fill="{TANGERINE}"/>'
            f'<circle cx="0" cy="-6" r="4" fill="#0F1012"/>'
            f'<path d="M -5 12 L -11 19 L -3 15 M 5 12 L 11 19 L 3 15" fill="{BUTTER}"/>'
            f'<path d="M -3 12 L 0 22 L 3 12 Z" fill="{BUTTER}"/>'
        )
    if "star" in low:
        return f'<path d="M 0 -20 L 5.5 -6.5 L 20 -5.5 L 8.8 4 L 12.2 18 L 0 10.5 L -12.2 18 L -8.8 4 L -20 -5.5 L -5.5 -6.5 Z" fill="{BUTTER}"/>'
    return f'<polygon points="0,-18 16,-9 16,9 0,18 -16,9 -16,-9" fill="none" stroke="{accent}" stroke-width="2.5"/><circle cx="0" cy="0" r="6" fill="{accent}"/>'


def render_achievements(data: dict[str, Any]) -> str:
    card = SvgCard(1280, 275)
    achs = data["achievements"][:6]
    card.body.append(card.text(36, 40, "GITHUB ACHIEVEMENTS", font_key="mono", size=12, fill=BLUSH))
    src_note = "Sample fallback" if data["ach_sample"] else f"github.com/{USERNAME}?tab=achievements"
    card.body.append(card.text(222, 40, f"· {src_note}", font_key="mono", size=12, fill=MUTED))

    if not STATIC:
        card.styles.append(
            """
            @keyframes hex-spin {
              0%, 5%   { opacity: 1; transform: scaleX(0.2) rotate(-14deg); }
              14%, 56% { opacity: 1; transform: scaleX(1) rotate(0deg); }
              64%      { opacity: 1; transform: scaleX(0.08); }
              72%, 100%{ opacity: 1; transform: scaleX(1); }
            }
            .hex-badge { transform-box: fill-box; transform-origin: center; animation: hex-spin 11s ease-in-out both infinite; }
            """
        )

    metal_stroke = {
        "gold": BUTTER,
        "silver": "#D8DCE3",
        "bronze": "#E08A52",
        "default": TANGERINE,
    }
    n = len(achs)
    slot_w = min(240.0, 1140.0 / max(1, n))
    start_x = (1280.0 - slot_w * n) / 2.0 + slot_w / 2.0

    for idx, ach in enumerate(achs):
        cx = start_x + idx * slot_w
        cy = 144.0
        accent = metal_stroke.get(ach["metal"], TANGERINE)
        r = 56.0
        pts_outer = " ".join(f"{cx + r * math.cos(math.radians(60 * k - 90)):.2f},{cy + r * math.sin(math.radians(60 * k - 90)):.2f}" for k in range(6))
        r_in = 48.0
        pts_inner = " ".join(f"{cx + r_in * math.cos(math.radians(60 * k - 90)):.2f},{cy + r_in * math.sin(math.radians(60 * k - 90)):.2f}" for k in range(6))
        delay = idx * 0.35
        cls = "hex-badge rm-show" if not STATIC else ""

        tier_chip = ""
        if ach["tier"]:
            tier_chip = (
                f'<rect x="{cx + 22:.1f}" y="{cy + 28:.1f}" width="32" height="22" rx="11" fill="{accent}" stroke="{BG}" stroke-width="2"/>'
                + card.text(cx + 38, cy + 43, ach["tier"], font_key="mono", size=11, fill="#0F1012", anchor="middle")
            )

        card.body.append(
            f'<g class="{cls}" style="animation-delay:{delay:.2f}s">'
            f'<polygon points="{pts_outer}" fill="{SURFACE}" stroke="{accent}" stroke-width="2.4"/>'
            f'<polygon points="{pts_inner}" fill="#14161A" stroke="{BORDER}" stroke-width="1"/>'
            f'<g transform="translate({cx},{cy})">{_achievement_glyph(ach["name"], accent)}</g>'
            f"{tier_chip}"
            f"</g>"
        )
        card.body.append(card.text(cx, 232, ach["name"], font_key="b700", size=14.5, fill=TEXT, anchor="middle"))
        tier_sub = f"{ach['metal'].upper()} TIER" if ach["metal"] != "default" else "UNLOCKED"
        card.body.append(card.text(cx, 250, tier_sub, font_key="mono", size=10.5, fill=accent, anchor="middle"))

    return card.render()


# ---------------------------------------------------------------------------
# Card 11: Competitive Programming — 4 Solid-Colour Cards (1280 x 265)
# ---------------------------------------------------------------------------
def render_coding_platforms() -> str:
    card = SvgCard(1280, 265)
    card.body.append(card.text(36, 40, "COMPETITIVE PROGRAMMING", font_key="mono", size=12, fill=TANGERINE))
    card.body.append(card.text(236, 40, "· GitHub-only mode (ready for LeetCode, CodeChef, GFG & HackerRank handles)", font_key="mono", size=11.5, fill=MUTED))

    card.defs.append(
        '<linearGradient id="cp-shine" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '<stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.34"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        "</linearGradient>"
    )

    if not STATIC:
        card.styles.append(
            """
            @keyframes cp-float {
              0%, 100% { transform: translateY(0px); }
              50%      { transform: translateY(-5px); }
            }
            @keyframes cp-sweep {
              0%, 60%  { transform: translateX(-160px) rotate(18deg); opacity: 0; }
              72%      { opacity: 1; }
              90%, 100%{ transform: translateX(360px) rotate(18deg); opacity: 0; }
            }
            .cp-card { animation: cp-float 4.2s ease-in-out infinite; }
            .cp-shine { animation: cp-sweep 7s ease-in-out infinite; }
            """
        )

    platforms = PROFILE["coding_platforms"]
    cw = 288.0
    ch = 178.0
    gap = 18.0
    x0 = 36.0
    y0 = 60.0

    for idx, plat in enumerate(platforms):
        px = x0 + idx * (cw + gap)
        col = plat["color"]
        clip_id = f"cp-clip-{idx}"
        card.defs.append(f'<clipPath id="{clip_id}"><rect x="{px:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="16"/></clipPath>')

        float_cls = "cp-card" if not STATIC else ""
        shine_el = (
            ""
            if STATIC
            else f'<g clip-path="url(#{clip_id})"><rect class="cp-shine rm-hide" x="{px:.1f}" y="{y0 - 40:.1f}" width="72" height="260" fill="url(#cp-shine)" style="animation-delay:{idx * 0.8:.1f}s"/></g>'
        )

        card.body.append(f'<g class="{float_cls}" style="animation-delay:{idx * 0.35:.2f}s">')
        card.body.append(f'<rect x="{px:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="16" fill="{col}"/>')
        # Faded watermark logo inside clipped region
        card.body.append(f'<g clip-path="url(#{clip_id})">' + card.icon(plat["slug"], px + cw - 34, y0 + ch - 30, 118, "#0F1012", opacity=0.14) + "</g>")
        card.body.append(shine_el)

        # Header icon + Platform name + mode chip
        card.body.append(card.icon(plat["slug"], px + 28, y0 + 30, 22, "#0F1012"))
        card.body.append(card.text(px + 48, y0 + 36, plat["name"], font_key="b800", size=18, fill="#0F1012"))
        card.body.append(card.text(px + 20, y0 + 70, plat["metric_label"], font_key="mono", size=10, fill="#2A231B"))
        card.body.append(card.text(px + 20, y0 + 98, plat["metric_value"], font_key="b800", size=22, fill="#0F1012"))
        card.body.append(card.text(px + 20, y0 + 124, plat["sub"], font_key="b500", size=12, fill="#1E1A15"))

        # Progress bar
        bar_w = cw - 40
        card.body.append(f'<rect x="{px + 20:.1f}" y="{y0 + 146:.1f}" width="{bar_w:.1f}" height="7" rx="3.5" fill="#0F1012" fill-opacity="0.18"/>')
        card.body.append(f'<rect x="{px + 20:.1f}" y="{y0 + 146:.1f}" width="{bar_w * plat["progress"]:.1f}" height="7" rx="3.5" fill="#0F1012"/>')
        card.body.append("</g>")

    return card.render()


# ---------------------------------------------------------------------------
# Cards 12–15: 4 Pinned-Repo Style Project Cards (630 x 225 each)
# ---------------------------------------------------------------------------
def render_project_card(proj: dict[str, Any], bg_col: str) -> str:
    card = SvgCard(630, 225, bg=bg_col, border=mix_hex(bg_col, "#000000", 0.14))
    dark = "#0F1012"
    sub_dark = "#27211B"

    # Subtle faded repo icon watermark
    card.defs.append('<clipPath id="proj-clip"><rect x="1" y="1" width="628" height="223" rx="17"/></clipPath>')
    card.body.append(
        '<g clip-path="url(#proj-clip)" opacity="0.09" transform="translate(495,105) scale(6.5)">'
        '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8Z" fill="#0F1012"/>'
        "</g>"
    )

    # Repo icon + name + Public chip
    card.body.append(
        '<g transform="translate(26,26) scale(1.25)">'
        '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8Z" fill="#0F1012"/>'
        "</g>"
    )
    name_txt = FONTS.truncate("b800", proj["name"], 21, 430)
    card.body.append(card.text(54, 42, name_txt, font_key="b800", size=21, fill=dark))

    pub_pill, _ = card.badge_pill(
        536,
        22,
        "Public",
        font_key="mono",
        size=11,
        bg_fill="#0F1012",
        stroke="#0F1012",
        text_fill=bg_col,
        height=24,
    )
    card.body.append(pub_pill)

    # Two-line description wrapped safely using hmtx
    lines = FONTS.wrap_lines("b500", proj["description"], 14.5, 560, max_lines=2)
    for idx, line in enumerate(lines):
        card.body.append(card.text(28, 86 + idx * 24, line, font_key="b500", size=14.5, fill=sub_dark))

    # Language pill + tech-logo chips at bottom
    lang_pill, lpw = card.badge_pill(
        28,
        166,
        proj["language"],
        font_key="mono",
        size=11.5,
        bg_fill="#0F1012",
        stroke="#0F1012",
        text_fill=TEXT,
        dot_color=bg_col,
        height=30,
    )
    card.body.append(lang_pill)

    cx_chip = 28 + lpw + 12
    for slug in proj["tech"][:4]:
        if slug not in ICONS:
            continue
        title = ICONS[slug]["title"]
        chip_w = 34 + FONTS.measure("mono", title, 11)
        if cx_chip + chip_w > 604:
            break
        card.body.append(f'<rect x="{cx_chip:.1f}" y="166" width="{chip_w:.1f}" height="30" rx="15" ry="15" fill="#0F1012" fill-opacity="0.12" stroke="#0F1012" stroke-opacity="0.24" stroke-width="1"/>')
        card.body.append(card.icon(slug, cx_chip + 15, 181, 14, dark))
        card.body.append(card.text(cx_chip + 26, 185, title, font_key="mono", size=11, fill=dark))
        cx_chip += chip_w + 8

    return card.render(wrap_href=proj["url"])


# ---------------------------------------------------------------------------
# Cards 16–22: 7 Link Buttons (170 x 76 each) + Card 23: Footer (1280 x 96)
# ---------------------------------------------------------------------------
LINK_BUTTONS = [
    ("email", "email", "Email", TANGERINE, f"mailto:{PROFILE['email']}"),
    ("linkedin", "linkedin", "LinkedIn", BUTTER, PROFILE["linkedin"]),
    ("portfolio", "vercel", "Portfolio", SAGE, PROFILE["portfolio"]),
    ("leetcode", "leetcode", "LeetCode", TANGERINE, "https://leetcode.com/"),
    ("codechef", "codechef", "CodeChef", BLUSH, "https://www.codechef.com/"),
    ("geeksforgeeks", "geeksforgeeks", "GFG", SAGE, "https://www.geeksforgeeks.org/"),
    ("hackerrank", "hackerrank", "HackerRank", BUTTER, "https://www.hackerrank.com/"),
]


def render_link_button(slug: str, label: str, accent: str, url: str) -> str:
    card = SvgCard(170, 76, radius=14)
    card.defs.append(
        '<filter id="btn-glow" x="-30%" y="-150%" width="160%" height="400%">'
        '<feGaussianBlur stdDeviation="3.5" result="blur"/>'
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        "</filter>"
    )
    if not STATIC:
        card.styles.append(
            """
            @keyframes glow-line {
              0%, 100% { opacity: 0.45; transform: scaleX(0.62); }
              50%      { opacity: 1; transform: scaleX(1); }
            }
            .glow-bar { transform-box: fill-box; transform-origin: center; animation: glow-line 2.8s ease-in-out infinite; }
            """
        )
    ic_col = lighten_for_dark(ICONS[slug]["hex"])
    if slug == "vercel":
        ic_col = TEXT
    card.body.append(card.icon(slug, 85, 27, 22, ic_col))
    card.body.append(card.text(85, 55, label, font_key="mono", size=12, fill=TEXT, anchor="middle"))
    bar_cls = "glow-bar" if not STATIC else ""
    card.body.append(f'<rect class="{bar_cls}" x="32" y="66" width="106" height="3" rx="1.5" fill="{accent}" filter="url(#btn-glow)"/>')
    return card.render(wrap_href=url)


def render_footer() -> str:
    card = SvgCard(1280, 96)
    msg = "Thanks for stopping by — let's build something that scales."
    fsize = 17.0
    tw = FONTS.measure("mono", msg, fsize)
    tx = (1280.0 - tw - 16.0) / 2.0
    ty = 54.0

    if STATIC:
        card.body.append(card.text(tx, ty, msg, font_key="mono", size=fsize, fill=TEXT))
        card.body.append(f'<rect x="{tx + tw + 6:.2f}" y="{ty - 14:.2f}" width="10" height="18" rx="2" fill="{TANGERINE}"/>')
    else:
        n_chars = len(msg)
        card.defs.append(f'<clipPath id="footer-clip"><rect class="ft-clip" x="{tx:.2f}" y="28" width="0" height="38"/></clipPath>')
        card.styles.append(
            f"""
            @keyframes ft-type {{
              0%, 5%   {{ width: 0px; }}
              45%, 82% {{ width: {tw + 4:.2f}px; }}
              94%, 100%{{ width: 0px; }}
            }}
            @keyframes ft-cur {{
              0%, 5%   {{ transform: translateX(0px); }}
              45%, 82% {{ transform: translateX({tw + 6:.2f}px); }}
              94%, 100%{{ transform: translateX(0px); }}
            }}
            @keyframes ft-blink {{
              0%, 49% {{ opacity: 1; }}
              50%, 100% {{ opacity: 0; }}
            }}
            .ft-clip {{ animation: ft-type 10s steps({n_chars}, end) infinite; }}
            .ft-cur-wrap {{ animation: ft-cur 10s steps({n_chars}, end) infinite; }}
            .ft-cur-blink {{ animation: ft-blink 0.9s step-end infinite; }}
            """
        )
        card.body.append(f'<g clip-path="url(#footer-clip)">' + card.text(tx, ty, msg, font_key="mono", size=fsize, fill=TEXT, cls="rm-show") + "</g>")
        card.body.append(
            f'<g class="ft-cur-wrap rm-show"><rect class="ft-cur-blink" x="{tx:.2f}" y="{ty - 14:.2f}" width="10" height="18" rx="2" fill="{TANGERINE}"/></g>'
        )

    return card.render()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    data = load_data()
    outputs: dict[str, str] = {
        "01-header.svg": render_header(data),
        "02-about.svg": render_about(data),
        "03-tech-stack.svg": render_tech_stack(),
        "04-stats.svg": render_stats(data),
        "05-languages.svg": render_languages(data),
        "06-streak.svg": render_streak(data),
        "07-tetris.svg": render_tetris(data),
        "08-activity.svg": render_activity(data),
        "09-trophies.svg": render_trophies(data),
        "10-achievements.svg": render_achievements(data),
        "11-coding.svg": render_coding_platforms(),
        "23-footer.svg": render_footer(),
    }
    for idx, proj in enumerate(data["projects"][:4]):
        outputs[f"{12 + idx}-project-{idx + 1}.svg"] = render_project_card(proj, SOLID_CARDS[idx % len(SOLID_CARDS)])

    for key, slug, label, accent, url in LINK_BUTTONS:
        idx = [b[0] for b in LINK_BUTTONS].index(key) + 16
        outputs[f"{idx}-link-{key}.svg"] = render_link_button(slug, label, accent, url)

    for fname, content in outputs.items():
        # Guard: verify every '&' is escaped as an entity
        bad_amps = re.findall(r"&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[0-9a-fA-F]+;)", content)
        if bad_amps:
            raise ValueError(f"Unescaped & found in {fname}: {bad_amps}")
        (CARDS_DIR / fname).write_text(content, encoding="utf-8")

    mode = "STATIC=1" if STATIC else "animated"
    src = "sample" if data["is_sample"] else "GraphQL live"
    print(f"Rendered {len(outputs)} SVG cards to {CARDS_DIR} ({mode}, data={src})")


if __name__ == "__main__":
    main()
