"""Markdown & JSON parser + automatic multi-page density balancer for X Memo Cards."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HIGHLIGHT_PALETTES: dict[str, tuple[str, str]] = {
    # name -> (background_hex, text_hex)
    "yellow": ("#FEF08A", "#111827"),
    "lavender": ("#E9D5FF", "#1E1B4B"),
    "mint": ("#D1FAE5", "#064E3B"),
    "sky": ("#DBEAFE", "#1E3A8A"),
    "coral": ("#FFE4E6", "#881337"),
    "amber": ("#FDE68A", "#451A03"),
}

PAPER_THEMES: dict[str, dict[str, str]] = {
    "white": {
        "bg": "#FFFFFF",
        "ink": "#141416",
        "muted": "#3F3F46",
        "subtle": "#9CA3AF",
        "border": "#E5E7EB",
        "bullet": "#18181B",
    },
    "ivory": {
        "bg": "#FAF8F4",
        "ink": "#1C1917",
        "muted": "#44403C",
        "subtle": "#A8A29E",
        "border": "#E7E5E4",
        "bullet": "#292524",
    },
    "dark": {
        "bg": "#0F1115",
        "ink": "#F4F4F5",
        "muted": "#D4D4D8",
        "subtle": "#71717A",
        "border": "#27272A",
        "bullet": "#E4E4E7",
    },
}


@dataclass
class MemoSection:
    heading: str
    bullets: list[str] = field(default_factory=list)

    def estimated_weight(self) -> float:
        """Estimate vertical visual weight (in approximate line units) for balanced pagination."""
        weight = 2.1  # heading + top margin
        for b in self.bullets:
            clean = re.sub(r"(==|\*\*)", "", b)
            # CJK characters are roughly 1.55x wider than Latin chars
            effective_len = sum(1.55 if ord(ch) > 127 else 1.0 for ch in clean)
            lines = max(1.0, effective_len / 60.0)
            weight += lines + 0.35
        return weight


@dataclass
class MemoDoc:
    title: str
    sections: list[MemoSection]
    highlight: str = "yellow"
    paper: str = "white"
    pages: int = 2
    aspect: str = "4:5"  # "4:5" (1200x1500) | "3:4" (1200x1600)
    footer: str = ""
    badge: str = ""
    scale: int = 2


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, flags=re.DOTALL)
    if not m:
        return {}, text
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta, m.group(2)


def parse_markdown(path: Path) -> MemoDoc:
    """Parse a clean Markdown memo file into a MemoDoc."""
    raw = path.read_text(encoding="utf-8")
    meta, body = _parse_frontmatter(raw)

    title = ""
    sections: list[MemoSection] = []
    current: MemoSection | None = None

    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.startswith("## "):
            current = MemoSection(heading=line[3:].strip())
            sections.append(current)
        elif re.match(r"^[-*•]\s+", line):
            bullet = re.sub(r"^[-*•]\s+", "", line).strip()
            if current is None:
                current = MemoSection(heading="")
                sections.append(current)
            current.bullets.append(bullet)
        elif current is not None and current.bullets:
            # Continuation of previous bullet
            current.bullets[-1] += " " + line

    if not sections:
        raise ValueError(f"No '##' sections or bullet points found in {path}")
    if not title:
        title = path.stem.replace("-", " ").title()

    highlight = meta.get("highlight", "yellow").lower()
    if highlight not in HIGHLIGHT_PALETTES:
        highlight = "yellow"

    paper = meta.get("paper", "white").lower()
    if paper not in PAPER_THEMES:
        paper = "white"

    return MemoDoc(
        title=title,
        sections=sections,
        highlight=highlight,
        paper=paper,
        pages=max(1, min(4, int(meta.get("pages", "2")))),
        aspect=meta.get("aspect", "4:5"),
        footer=meta.get("footer", ""),
        badge=meta.get("badge", ""),
        scale=int(meta.get("scale", "2")),
    )


def parse_json(path: Path) -> MemoDoc:
    """Parse a JSON memo specification into a MemoDoc."""
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    sections = [
        MemoSection(heading=str(s.get("heading", "")), bullets=[str(b) for b in s.get("bullets", [])])
        for s in data.get("sections", [])
    ]
    if not sections:
        raise ValueError(f"No sections found in {path}")

    highlight = str(data.get("highlight", "yellow")).lower()
    if highlight not in HIGHLIGHT_PALETTES:
        highlight = "yellow"
    paper = str(data.get("paper", "white")).lower()
    if paper not in PAPER_THEMES:
        paper = "white"

    return MemoDoc(
        title=str(data.get("title", path.stem)),
        sections=sections,
        highlight=highlight,
        paper=paper,
        pages=max(1, min(4, int(data.get("pages", 2)))),
        aspect=str(data.get("aspect", "4:5")),
        footer=str(data.get("footer", "")),
        badge=str(data.get("badge", "")),
        scale=int(data.get("scale", 2)),
    )


def load_memo(path: Path) -> MemoDoc:
    if path.suffix.lower() == ".json":
        return parse_json(path)
    return parse_markdown(path)


def balance_sections_across_pages(
    sections: list[MemoSection],
    num_pages: int = 2,
    title_weight: float = 4.4,
) -> list[list[MemoSection]]:
    """Partition ordered sections into `num_pages` contiguous buckets minimizing max page height.

    Page 1 carries the main title header (`title_weight`), so Page 1 naturally gets slightly
    fewer body lines than Page 2 for perfect visual symmetry side-by-side on X.
    """
    n = len(sections)
    k = max(1, min(num_pages, n))
    if k == 1:
        return [sections]

    weights = [s.estimated_weight() for s in sections]

    # Exact DP for contiguous partitioning (minimizes max page weight)
    prefix = [0.0]
    for w in weights:
        prefix.append(prefix[-1] + w)

    def seg_weight(page_idx: int, i: int, j: int) -> float:
        base = title_weight if page_idx == 0 else 0.0
        return base + (prefix[j] - prefix[i])

    # dp[p][j] = (min_max_weight, split_index) for first j sections across p pages
    INF = 1e9
    dp: list[list[tuple[float, int]]] = [[(INF, 0)] * (n + 1) for _ in range(k + 1)]
    for j in range(1, n + 1):
        dp[1][j] = (seg_weight(0, 0, j), 0)

    for p in range(2, k + 1):
        for j in range(p, n + 1):
            best = (INF, p - 1)
            for i in range(p - 1, j):
                cand = max(dp[p - 1][i][0], seg_weight(p - 1, i, j))
                if cand < best[0]:
                    best = (cand, i)
            dp[p][j] = best

    # Backtrack splits
    splits: list[int] = []
    cur = n
    for p in range(k, 1, -1):
        prev = dp[p][cur][1]
        splits.append(prev)
        cur = prev
    splits.reverse()

    pages: list[list[MemoSection]] = []
    start = 0
    for sp in splits:
        pages.append(sections[start:sp])
        start = sp
    pages.append(sections[start:])
    return pages
