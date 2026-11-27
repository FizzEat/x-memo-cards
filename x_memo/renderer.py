"""HTML/CSS + Headless Chrome 2x Retina renderer for high-density X Memo Cards."""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from .parser import (
    HIGHLIGHT_PALETTES,
    PAPER_THEMES,
    MemoDoc,
    MemoSection,
    balance_sections_across_pages,
)

CHROME_CANDIDATES = [
    os.environ.get("CHROME_BIN", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),
    "3:4": (1080, 1440),
}


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if candidate and Path(candidate).exists():
            return candidate
    raise RuntimeError("No Chrome/Chromium found. Install Google Chrome or set CHROME_BIN.")


def format_inline_markup(text: str) -> str:
    """Render `==highlight==` and `**bold**` safely into HTML."""
    # Tokenize ==...== first
    parts = re.split(r"(==.+?==)", text)
    out: list[str] = []
    for part in parts:
        if part.startswith("==") and part.endswith("==") and len(part) > 4:
            inner = html.escape(part[2:-2])
            out.append(f'<mark class="hl">{inner}</mark>')
        else:
            # Handle **bold** inside non-highlighted text
            subparts = re.split(r"(\*\*.+?\*\*)", part)
            for sp in subparts:
                if sp.startswith("**") and sp.endswith("**") and len(sp) > 4:
                    out.append(f"<strong>{html.escape(sp[2:-2])}</strong>")
                else:
                    out.append(html.escape(sp))
    return "".join(out)


def _compute_typography_scale(pages: list[list[MemoSection]], height: int) -> dict[str, float]:
    """Compute a unified typographic scale across all pages so Page 1 & Page 2 feel identical."""
    max_weight = 0.0
    for idx, secs in enumerate(pages):
        w = (4.2 if idx == 0 else 0.0) + sum(s.estimated_weight() for s in secs)
        max_weight = max(max_weight, w)

    # Target usable height ~ (height - 170px padding/footer)
    # Tune font size cleanly across density levels (high density = crisp 20-23px; lighter = 24-27px)
    if max_weight >= 34:
        body_px = 20.5
        heading_px = 22.5
        title_px = 35.0
        section_gap = 24.0
        bullet_gap = 8.0
        line_height = 1.46
    elif max_weight >= 27:
        body_px = 22.5
        heading_px = 24.5
        title_px = 37.5
        section_gap = 28.0
        bullet_gap = 9.5
        line_height = 1.50
    elif max_weight >= 21:
        body_px = 24.5
        heading_px = 27.0
        title_px = 40.0
        section_gap = 32.0
        bullet_gap = 11.0
        line_height = 1.54
    else:
        body_px = 26.5
        heading_px = 29.0
        title_px = 43.0
        section_gap = 36.0
        bullet_gap = 12.5
        line_height = 1.58

    if height >= 1440:
        body_px += 1.0
        heading_px += 1.0
        section_gap += 3.0

    return {
        "body_px": body_px,
        "heading_px": heading_px,
        "title_px": title_px,
        "section_gap": section_gap,
        "bullet_gap": bullet_gap,
        "line_height": line_height,
    }


def build_page_html(
    doc: MemoDoc,
    sections: list[MemoSection],
    page_index: int,
    total_pages: int,
    typo: dict[str, float],
) -> str:
    width, height = ASPECT_DIMENSIONS.get(doc.aspect, ASPECT_DIMENSIONS["4:5"])
    paper = PAPER_THEMES[doc.paper]
    hl_bg, hl_fg = HIGHLIGHT_PALETTES[doc.highlight]

    title_block = ""
    if page_index == 0:
        badge_html = f'<div class="badge">{html.escape(doc.badge)}</div>' if doc.badge else ""
        title_block = f"""
        <header class="title-wrap">
          {badge_html}
          <h1 class="doc-title">{format_inline_markup(doc.title)}</h1>
        </header>
        """

    sections_html: list[str] = []
    for sec in sections:
        heading_html = (
            f'<h2 class="sec-heading">{format_inline_markup(sec.heading)}</h2>'
            if sec.heading
            else ""
        )
        bullets_html = "".join(
            f'<li class="bullet-item"><span class="dot">•</span><span class="b-text">{format_inline_markup(b)}</span></li>'
            for b in sec.bullets
        )
        sections_html.append(
            f"""
            <section class="memo-section">
              {heading_html}
              <ul class="bullet-list">{bullets_html}</ul>
            </section>
            """
        )

    footer_left = html.escape(doc.footer) if doc.footer else ""
    page_indicator = f"{page_index + 1} / {total_pages}" if total_pages > 1 else ""
    footer_html = ""
    if footer_left or page_indicator:
        footer_html = f"""
        <footer class="memo-footer">
          <span>{footer_left}</span>
          <span>{page_indicator}</span>
        </footer>
        """

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background: {paper["bg"]};
    color: {paper["ink"]};
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", "PingFang SC", "Hiragino Sans GB", "Source Han Sans SC", sans-serif;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }}
  .page {{
    width: {width}px;
    height: {height}px;
    padding: 78px 82px 58px 82px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .content {{
    display: flex;
    flex-direction: column;
  }}
  .title-wrap {{
    margin-bottom: {typo["section_gap"] + 12:.1f}px;
  }}
  .badge {{
    display: inline-block;
    margin-bottom: 14px;
    font-family: "Menlo", monospace;
    font-size: 13px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: {paper["subtle"]};
  }}
  .doc-title {{
    font-size: {typo["title_px"]:.1f}px;
    line-height: 1.28;
    font-weight: 600;
    letter-spacing: -0.02em;
    color: {paper["ink"]};
  }}
  mark.hl {{
    background: {hl_bg};
    color: {hl_fg};
    padding: 2px 10px 4px 10px;
    border-radius: 5px;
    box-decoration-break: clone;
    -webkit-box-decoration-break: clone;
    font-weight: 600;
  }}
  .memo-section {{
    margin-bottom: {typo["section_gap"]:.1f}px;
  }}
  .memo-section:last-child {{
    margin-bottom: 0;
  }}
  .sec-heading {{
    font-size: {typo["heading_px"]:.1f}px;
    line-height: 1.32;
    font-weight: 700;
    letter-spacing: -0.015em;
    color: {paper["ink"]};
    margin-bottom: {typo["bullet_gap"] + 3:.1f}px;
  }}
  .bullet-list {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: {typo["bullet_gap"]:.1f}px;
  }}
  .bullet-item {{
    display: flex;
    align-items: flex-start;
    gap: 12px;
    font-size: {typo["body_px"]:.1f}px;
    line-height: {typo["line_height"]:.2f};
    color: {paper["muted"]};
    letter-spacing: -0.005em;
  }}
  .bullet-item .dot {{
    flex-shrink: 0;
    color: {paper["bullet"]};
    font-weight: 700;
    line-height: {typo["line_height"]:.2f};
    padding-left: 6px;
  }}
  .bullet-item strong {{
    color: {paper["ink"]};
    font-weight: 650;
  }}
  .memo-footer {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 18px;
    border-top: 1px solid {paper["border"]};
    font-family: "Menlo", "PingFang SC", monospace;
    font-size: 14px;
    letter-spacing: 0.04em;
    color: {paper["subtle"]};
  }}
</style>
</head>
<body>
  <div class="page">
    <div class="content">
      {title_block}
      {"".join(sections_html)}
    </div>
    {footer_html}
  </div>
</body>
</html>
"""


def build_x_side_by_side_preview(page_paths: list[Path], output_path: Path) -> Path:
    """Compose a realistic X (Twitter) 2-image side-by-side timeline preview."""
    if not page_paths:
        raise ValueError("No page images to preview.")

    imgs = [Image.open(p).convert("RGB") for p in page_paths[:2]]
    target_w = 720
    resized: list[Image.Image] = []
    for im in imgs:
        ratio = target_w / im.width
        resized.append(im.resize((target_w, int(im.height * ratio)), Image.Resampling.LANCZOS))
        im.close()

    gap = 12
    pad = 36
    card_h = max(r.height for r in resized)
    total_w = pad * 2 + sum(r.width for r in resized) + gap * (len(resized) - 1)
    total_h = pad * 2 + card_h

    canvas = Image.new("RGB", (total_w, total_h), (244, 246, 248))
    draw = ImageDraw.Draw(canvas)

    x = pad
    for im in resized:
        # Subtle 1px X-style card border
        draw.rectangle([x - 1, pad - 1, x + im.width, pad + im.height], outline=(218, 224, 230), width=1)
        canvas.paste(im, (x, pad))
        x += im.width + gap

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, quality=94)
    return output_path


def render_memo(
    doc: MemoDoc,
    output_dir: Path,
    stem: str = "memo",
    keep_html: bool = False,
) -> tuple[list[Path], Path | None]:
    """Render a MemoDoc into balanced high-res PNG pages + an X side-by-side preview."""
    chrome = find_chrome()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    width, height = ASPECT_DIMENSIONS.get(doc.aspect, ASPECT_DIMENSIONS["4:5"])
    pages = balance_sections_across_pages(doc.sections, num_pages=doc.pages)
    typo = _compute_typography_scale(pages, height)

    rendered_paths: list[Path] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        for idx, page_sections in enumerate(pages):
            html_str = build_page_html(doc, page_sections, idx, len(pages), typo)
            out_png = output_dir / f"{stem}_page_{idx + 1:02d}.png"
            html_path = out_png.with_suffix(".html") if keep_html else (tmp / f"page_{idx + 1:02d}.html")
            html_path.write_text(html_str, encoding="utf-8")

            cmd = [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--window-size={width},{height}",
                f"--force-device-scale-factor={max(1, min(3, doc.scale))}",
                f"--screenshot={out_png}",
                f"file://{html_path}",
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            rendered_paths.append(out_png)

    preview_path: Path | None = None
    if len(rendered_paths) >= 2:
        preview_path = build_x_side_by_side_preview(
            rendered_paths,
            output_dir / f"{stem}_x_preview.png",
        )

    return rendered_paths, preview_path
