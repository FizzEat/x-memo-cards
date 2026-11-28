"""Headless Chrome 2x Retina renderer and batch contact-sheet builder."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from .config import PosterSpec
from .media import extract_audio_waveform, extract_frame, prepare_hero_image
from .themes import build_darkroom_html, build_fullbleed_html

CHROME_CANDIDATES = [
    os.environ.get("CHROME_BIN", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]


def find_chrome() -> str:
    """Locate an installed Chrome/Chromium executable."""
    for candidate in CHROME_CANDIDATES:
        if candidate and Path(candidate).exists():
            return candidate
    raise RuntimeError(
        "No Chrome/Chromium binary found. Install Google Chrome or set CHROME_BIN=/path/to/chrome."
    )


def render_poster(
    spec: PosterSpec,
    output_path: Path,
    keep_html: bool = False,
) -> Path:
    """Render a PosterSpec to a high-res PNG via Headless Chrome."""
    chrome = find_chrome()
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # 1. Resolve hero image (from still image or ffmpeg frame extraction)
        if spec.image:
            hero_path = Path(spec.image)
            if not hero_path.exists():
                raise FileNotFoundError(f"Hero image not found: {hero_path}")
        else:
            assert spec.video is not None and spec.frame_time is not None
            video_path = Path(spec.video)
            if not video_path.exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            hero_path = tmp / "hero_frame.jpg"
            extract_frame(video_path, spec.frame_time, hero_path)

        hero_uri, lower_luma = prepare_hero_image(hero_path, crop_bottom=spec.crop_bottom)

        # 2. Extract real audio waveform if video + start/end available
        bars, accents = None, None
        if spec.video and spec.start_time is not None and spec.end_time is not None:
            video_path = Path(spec.video)
            if video_path.exists():
                bars, accents = extract_audio_waveform(video_path, spec.start_time, spec.end_time)

        # 3. Build HTML from selected cinema theme
        if spec.theme == "darkroom":
            html_str = build_darkroom_html(spec, hero_uri, bars, accents)
        elif spec.theme == "fullbleed":
            html_str = build_fullbleed_html(spec, hero_uri, lower_luminance=lower_luma)
        else:
            raise ValueError(f"Unknown theme: {spec.theme}")

        html_path = output_path.with_suffix(".html") if keep_html else (tmp / "poster.html")
        html_path.write_text(html_str, encoding="utf-8")

        # 4. Render via Headless Chrome at requested DPR scale (default 2x -> 2160x2880)
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--window-size=1080,1440",
            f"--force-device-scale-factor={max(1, min(3, spec.scale))}",
            f"--screenshot={output_path}",
            f"file://{html_path}",
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not output_path.exists():
        raise RuntimeError(f"Headless Chrome did not write output PNG: {output_path}")
    return output_path


def build_contact_sheet(image_paths: list[Path], output_path: Path, cols: int = 3) -> Path:
    """Create a darkroom gallery contact sheet from rendered posters."""
    if not image_paths:
        raise ValueError("No images provided for contact sheet.")

    thumb_w, thumb_h = 540, 720
    pad = 24
    cols = min(cols, len(image_paths))
    rows = math.ceil(len(image_paths) / cols)

    sheet = Image.new("RGB", (cols * thumb_w + (cols + 1) * pad, rows * thumb_h + (rows + 1) * pad), (12, 12, 14))
    for idx, p in enumerate(image_paths):
        with Image.open(p) as im:
            im = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            r, c = divmod(idx, cols)
            sheet.paste(im, (pad + c * (thumb_w + pad), pad + r * (thumb_h + pad)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=92)
    return output_path
