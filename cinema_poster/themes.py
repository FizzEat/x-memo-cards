"""Editorial cinema themes: `darkroom` (Criterion 35mm) and `fullbleed` (A24 Seamless Poster)."""

from __future__ import annotations

import html
import re
from typing import Iterable

from .config import PosterSpec
from .media import DEFAULT_WAVEFORM, format_frame_stamp, format_timecode

LOOK_FILTERS: dict[str, str] = {
    "kodak-500t": "contrast(1.07) saturate(0.88) brightness(0.95) sepia(0.07)",
    "portra-400": "contrast(1.03) saturate(0.95) brightness(1.01) sepia(0.09)",
    "ilford-hp5": "grayscale(1) contrast(1.22) brightness(0.94)",
    "neutral": "none",
}

FONT_STACKS: dict[str, str] = {
    "serif": '"Songti SC", "STSong", "Noto Serif CJK SC", "Source Han Serif SC", Georgia, serif',
    "sans": '"PingFang SC", "Source Han Sans SC", "Hiragino Sans GB", "Helvetica Neue", sans-serif',
}

GRAIN_SVG = """
<svg style="position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:99;opacity:0.045;mix-blend-mode:overlay;" xmlns="http://www.w3.org/2000/svg">
  <filter id="grain">
    <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="3" stitchTiles="stitch"/>
    <feColorMatrix type="saturate" values="0"/>
  </filter>
  <rect width="100%" height="100%" filter="url(#grain)"/>
</svg>
"""


def parse_semantic_markup(text: str, accent_class: str = "accent") -> str:
    """Convert inline `==highlighted phrase==` into escaped HTML spans."""
    parts = re.split(r"(==.+?==)", text)
    out: list[str] = []
    for part in parts:
        if part.startswith("==") and part.endswith("==") and len(part) > 4:
            inner = html.escape(part[2:-2])
            out.append(f'<span class="{accent_class}">{inner}</span>')
        else:
            out.append(html.escape(part))
    return "".join(out)


def render_svg_waveform(
    bars: list[float],
    color: str,
    accent_color: str,
    accent_indices: set[int],
) -> str:
    width = len(bars) * 6
    rects: list[str] = []
    for i, h in enumerate(bars):
        bar_h = max(3, int(h * 22))
        y = 24 - bar_h
        fill = accent_color if i in accent_indices else color
        opacity = "0.95" if i in accent_indices else "0.38"
        rects.append(
            f'<rect x="{i * 6}" y="{y}" width="2.5" height="{bar_h}" rx="1.25" fill="{fill}" opacity="{opacity}"/>'
        )
    return (
        f'<svg width="{width}" height="24" viewBox="0 0 {width} 24" '
        f'fill="none" xmlns="http://www.w3.org/2000/svg">{"".join(rects)}</svg>'
    )


def _compute_timecode(spec: PosterSpec) -> str:
    if spec.timecode_label:
        return spec.timecode_label
    if spec.start_time is not None and spec.end_time is not None:
        return f"{format_timecode(spec.start_time)} — {format_timecode(spec.end_time)}"
    if spec.frame_time is not None:
        return format_timecode(spec.frame_time)
    return "EXCERPT"


def _compute_excerpt_duration_label(spec: PosterSpec) -> str:
    if spec.start_time is not None and spec.end_time is not None and spec.end_time > spec.start_time:
        secs = int(round(spec.end_time - spec.start_time))
        return f"VOICE PROSODY · {secs}S EXCERPT"
    return "VOICE PROSODY · INTERVIEW"


def _adaptive_font_size(lines: Iterable[str], base: int, compact: int, roomy: int) -> int:
    line_list = list(lines)
    count = len(line_list)
    max_len = max((len(re.sub(r"==", "", s)) for s in line_list), default=12)
    if count >= 6 or max_len >= 22:
        return compact
    if count <= 3 and max_len <= 16:
        return roomy
    return base


def build_darkroom_html(
    spec: PosterSpec,
    hero_uri: str,
    waveform_bars: list[float] | None = None,
    waveform_accents: set[int] | None = None,
) -> str:
    """Theme A: Cinema Darkroom (Criterion 35mm framed portrait + editorial quote block)."""
    bars = waveform_bars or DEFAULT_WAVEFORM
    accents = waveform_accents if waveform_accents is not None else {10, 11, 12, 18, 19}
    wave_svg = render_svg_waveform(bars, "#EAE6DF", spec.accent_color, accents)

    img_filter = LOOK_FILTERS.get(spec.look, LOOK_FILTERS["kodak-500t"])
    font_stack = FONT_STACKS.get(spec.font, FONT_STACKS["serif"])
    timecode = html.escape(_compute_timecode(spec))
    show_title = html.escape(spec.show.upper())
    if spec.episode:
        show_title = f"{show_title} · {html.escape(spec.episode.upper())}"

    frame_tag = (
        f"35MM · FRAME {format_frame_stamp(spec.frame_time)}"
        if spec.frame_time is not None
        else "35MM · ARCHIVAL STILL"
    )
    body_size = _adaptive_font_size((l.text for l in spec.lines), base=40, compact=34, roomy=44)
    lead_size = max(26, body_size - 10)
    frame_height = 730 if len(spec.lines) <= 4 else 680

    lines_html: list[str] = []
    for line in spec.lines:
        cls = "line dim" if line.role == "lead" else "line"
        lines_html.append(f'<div class="{cls}">{parse_semantic_markup(line.text, "accent")}</div>')

    en_html = ""
    if spec.en_subtitle:
        en_html = f'<div class="en-sub">{html.escape(spec.en_subtitle)}</div>'

    speaker_name = html.escape(spec.speaker.upper()) if spec.speaker else "GUEST"
    speaker_role = html.escape(spec.speaker_role.upper()) if spec.speaker_role else "INTERVIEW DIALOGUE"
    wave_label = html.escape(spec.footer_tag.upper() if spec.footer_tag else _compute_excerpt_duration_label(spec))
    grain_layer = GRAIN_SVG if spec.grain else ""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: 1080px;
    height: 1440px;
    overflow: hidden;
    background: #0C0C0E;
    color: #EAE6DF;
    font-family: {font_stack};
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{
    position: relative;
    width: 1080px;
    height: 1440px;
    padding: 52px 64px 56px 64px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    background:
      radial-gradient(ellipse at 50% 28%, rgba(196, 152, 82, 0.08) 0%, rgba(12, 12, 14, 0) 62%),
      #0C0C0E;
  }}
  .top-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: "Menlo", "Courier New", monospace;
    font-size: 16px;
    letter-spacing: 0.16em;
    color: rgba(234, 230, 223, 0.56);
    padding-bottom: 22px;
    border-bottom: 1px solid rgba(234, 230, 223, 0.12);
  }}
  .top-bar .dot {{
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: {spec.accent_color};
    margin-right: 12px;
    vertical-align: 1px;
  }}
  .frame-wrap {{
    position: relative;
    width: 952px;
    height: {frame_height}px;
    margin-top: 28px;
    overflow: hidden;
    background: #050506;
    border: 1px solid rgba(234, 230, 223, 0.12);
  }}
  .frame-wrap img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: {html.escape(spec.focus)};
    filter: {img_filter};
    transform: scale(1.02);
  }}
  .frame-vignette {{
    position: absolute;
    inset: 0;
    background:
      radial-gradient(ellipse at 55% 38%, rgba(0,0,0,0) 46%, rgba(8,8,10,0.68) 100%),
      linear-gradient(to bottom, rgba(8,8,10,0.18) 0%, rgba(8,8,10,0) 18%, rgba(8,8,10,0) 72%, rgba(12,12,14,0.88) 100%);
  }}
  .frame-tag {{
    position: absolute;
    right: 22px;
    bottom: 18px;
    font-family: "Menlo", monospace;
    font-size: 13px;
    letter-spacing: 0.14em;
    color: rgba(234, 230, 223, 0.52);
  }}
  .quote-section {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    padding: 32px 8px 22px 8px;
  }}
  .quote-lines {{
    display: flex;
    flex-direction: column;
    gap: 14px;
  }}
  .line {{
    font-size: {body_size}px;
    line-height: 1.38;
    font-weight: 500;
    letter-spacing: 0.04em;
    color: rgba(234, 230, 223, 0.92);
  }}
  .line.dim {{
    font-size: {lead_size}px;
    color: rgba(234, 230, 223, 0.54);
    letter-spacing: 0.05em;
    margin-bottom: 4px;
  }}
  .accent {{
    color: {spec.accent_color};
    font-weight: 700;
  }}
  .en-sub {{
    margin-top: 26px;
    font-family: "Baskerville", Georgia, serif;
    font-style: italic;
    font-size: 20px;
    letter-spacing: 0.04em;
    color: rgba(234, 230, 223, 0.42);
  }}
  .footer {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    padding-top: 24px;
    border-top: 1px solid rgba(234, 230, 223, 0.12);
  }}
  .speaker-name {{
    font-family: "Helvetica Neue", "PingFang SC", sans-serif;
    font-size: 18px;
    font-weight: 600;
    letter-spacing: 0.18em;
    color: #EAE6DF;
  }}
  .speaker-role {{
    margin-top: 6px;
    font-family: "Menlo", monospace;
    font-size: 13px;
    letter-spacing: 0.12em;
    color: rgba(234, 230, 223, 0.45);
  }}
  .wave-box {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 8px;
  }}
  .wave-label {{
    font-family: "Menlo", monospace;
    font-size: 12px;
    letter-spacing: 0.14em;
    color: {spec.accent_color};
    opacity: 0.78;
  }}
</style>
</head>
<body>
  {grain_layer}
  <div class="canvas">
    <div class="top-bar">
      <div><span class="dot"></span>{show_title}</div>
      <div>{timecode}</div>
    </div>

    <div class="frame-wrap">
      <img src="{hero_uri}" alt="Interview Portrait"/>
      <div class="frame-vignette"></div>
      <div class="frame-tag">{frame_tag}</div>
    </div>

    <div class="quote-section">
      <div class="quote-lines">
        {"".join(lines_html)}
      </div>
      {en_html}
    </div>

    <div class="footer">
      <div>
        <div class="speaker-name">{speaker_name}</div>
        <div class="speaker-role">{speaker_role}</div>
      </div>
      <div class="wave-box">
        {wave_svg}
        <div class="wave-label">{wave_label}</div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def build_fullbleed_html(
    spec: PosterSpec,
    hero_uri: str,
    lower_luminance: float = 0.35,
) -> str:
    """Theme C: A24 Full-Bleed (edge-to-edge portrait + luminance-aware seamless cinematic scrim)."""
    img_filter = LOOK_FILTERS.get(spec.look, LOOK_FILTERS["kodak-500t"])
    font_stack = FONT_STACKS.get(spec.font, FONT_STACKS["serif"])
    timecode = html.escape(_compute_timecode(spec))

    top_left = html.escape(
        f"{spec.speaker.upper()} × {spec.show.upper()}" if spec.speaker else spec.show.upper()
    )
    bottom_left = html.escape(
        f"{spec.episode.upper()} · {spec.speaker_role.upper()}"
        if spec.episode and spec.speaker_role
        else (spec.episode or spec.speaker_role or spec.show).upper()
    )
    bottom_right = html.escape((spec.footer_tag or "CINEMA EDITORIAL").upper())

    # Luminance-aware scrim: brighter lower-third images get a slightly higher, deeper scrim
    mid_stop = max(0.46, min(0.76, 0.44 + lower_luminance * 0.42))
    high_stop = max(0.88, min(0.97, 0.86 + lower_luminance * 0.14))

    body_size = _adaptive_font_size((l.text for l in spec.lines), base=42, compact=36, roomy=46)
    lead_size = max(28, body_size - 10)

    lines_html: list[str] = []
    for line in spec.lines:
        cls = "s-line lead" if line.role == "lead" else "s-line"
        lines_html.append(f'<div class="{cls}">{parse_semantic_markup(line.text, "hl")}</div>')

    grain_layer = GRAIN_SVG if spec.grain else ""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: 1080px;
    height: 1440px;
    overflow: hidden;
    background: #09090B;
    color: #F4F1EB;
    font-family: {font_stack};
    -webkit-font-smoothing: antialiased;
  }}
  .poster {{
    position: relative;
    width: 1080px;
    height: 1440px;
    overflow: hidden;
    background: #09090B;
  }}
  .hero-img {{
    position: absolute;
    top: 0;
    left: 0;
    width: 1080px;
    height: 1060px;
    object-fit: cover;
    object-position: {html.escape(spec.focus)};
    filter: {img_filter};
  }}
  .scrim {{
    position: absolute;
    inset: 0;
    background:
      radial-gradient(ellipse at 56% 32%, rgba(0,0,0,0) 35%, rgba(9,9,11,0.55) 100%),
      linear-gradient(
        to bottom,
        rgba(9, 9, 11, 0.44) 0%,
        rgba(9, 9, 11, 0.02) 16%,
        rgba(9, 9, 11, 0.00) 45%,
        rgba(9, 9, 11, {mid_stop:.2f}) 61%,
        rgba(9, 9, 11, {high_stop:.2f}) 74%,
        rgba(9, 9, 11, 0.99) 86%,
        #09090B 100%
      );
  }}
  .top-meta {{
    position: absolute;
    top: 46px;
    left: 58px;
    right: 58px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: "Menlo", monospace;
    font-size: 15px;
    letter-spacing: 0.18em;
    color: rgba(244, 241, 235, 0.70);
    text-shadow: 0 2px 12px rgba(0,0,0,0.65);
  }}
  .subtitle-stage {{
    position: absolute;
    left: 64px;
    right: 64px;
    bottom: 62px;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
  }}
  .hairline {{
    width: 48px;
    height: 2px;
    background: {spec.accent_color};
    margin-bottom: 30px;
    opacity: 0.88;
  }}
  .lines {{
    display: flex;
    flex-direction: column;
    gap: 13px;
  }}
  .s-line {{
    font-size: {body_size}px;
    line-height: 1.32;
    font-weight: 500;
    letter-spacing: 0.05em;
    color: rgba(244, 241, 235, 0.94);
    text-shadow: 0 4px 24px rgba(0, 0, 0, 0.85);
  }}
  .s-line.lead {{
    font-size: {lead_size}px;
    color: rgba(244, 241, 235, 0.62);
    margin-bottom: 4px;
  }}
  .s-line .hl {{
    color: {spec.accent_color};
    font-weight: 700;
  }}
  .bottom-credit {{
    margin-top: 38px;
    width: 100%;
    padding-top: 20px;
    border-top: 1px solid rgba(244, 241, 235, 0.14);
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: "Menlo", monospace;
    font-size: 13px;
    letter-spacing: 0.16em;
    color: rgba(244, 241, 235, 0.46);
  }}
  .progress-track {{
    width: 180px;
    height: 2px;
    background: rgba(244, 241, 235, 0.18);
    position: relative;
  }}
  .progress-fill {{
    position: absolute;
    left: 22%;
    width: 28%;
    height: 2px;
    background: {spec.accent_color};
  }}
</style>
</head>
<body>
  {grain_layer}
  <div class="poster">
    <img class="hero-img" src="{hero_uri}" alt="Interview Portrait"/>
    <div class="scrim"></div>

    <div class="top-meta">
      <div>{top_left}</div>
      <div>{timecode}</div>
    </div>

    <div class="subtitle-stage">
      <div class="hairline"></div>
      <div class="lines">
        {"".join(lines_html)}
      </div>

      <div class="bottom-credit">
        <div>{bottom_left}</div>
        <div class="progress-track"><div class="progress-fill"></div></div>
        <div>{bottom_right}</div>
      </div>
    </div>
  </div>
</body>
</html>
"""
