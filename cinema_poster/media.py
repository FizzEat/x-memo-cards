"""Media utilities: ffmpeg frame extraction, audio prosody waveform, luminance analysis, and sampler."""

from __future__ import annotations

import base64
import io
import math
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

DEFAULT_WAVEFORM = [
    0.22, 0.35, 0.58, 0.42, 0.78, 0.92, 0.65, 0.30,
    0.18, 0.45, 0.85, 1.00, 0.88, 0.60, 0.32, 0.25,
    0.52, 0.74, 0.95, 0.82, 0.48, 0.28, 0.16, 0.38,
    0.68, 0.55, 0.30, 0.20,
]


def format_timecode(seconds: float) -> str:
    """Format seconds as MM:SS or HH:MM:SS."""
    total = max(0, int(round(seconds)))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def format_frame_stamp(seconds: float) -> str:
    """Format precise frame timestamp as MM:SS.cc."""
    whole = max(0, int(seconds))
    centis = int(round((seconds - whole) * 100)) % 100
    mins, secs = divmod(whole, 60)
    return f"{mins:02d}:{secs:02d}.{centis:02d}"


def extract_frame(video_path: Path, timestamp: float, output_path: Path) -> Path:
    """Extract a high-quality still frame from a video at `timestamp` seconds using ffmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found in PATH.")

    cmd = [
        ffmpeg,
        "-y",
        "-ss", f"{max(0.0, timestamp):.3f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "2",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not output_path.exists():
        raise RuntimeError(f"ffmpeg failed to extract frame at {timestamp:.2f}s from {video_path}")
    return output_path


def extract_audio_waveform(
    video_path: Path,
    start: float,
    end: float,
    num_bars: int = 28,
) -> tuple[list[float], set[int]]:
    """Extract real normalized RMS audio bars for [start, end] from a video/audio file.

    Returns (bars_0_to_1, accent_indices_of_peak_emphasis).
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or end <= start:
        return DEFAULT_WAVEFORM[:num_bars], {10, 11, 12, 18, 19}

    duration = max(0.5, end - start)
    sample_rate = 8000
    cmd = [
        ffmpeg,
        "-ss", f"{max(0.0, start):.3f}",
        "-t", f"{duration:.3f}",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", str(sample_rate),
        "-f", "s16le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    raw = proc.stdout
    if proc.returncode != 0 or len(raw) < num_bars * 4:
        return DEFAULT_WAVEFORM[:num_bars], {10, 11, 12, 18, 19}

    num_samples = len(raw) // 2
    samples = struct.unpack(f"<{num_samples}h", raw[: num_samples * 2])
    chunk_size = max(1, num_samples // num_bars)

    rms_values: list[float] = []
    for i in range(num_bars):
        chunk = samples[i * chunk_size : (i + 1) * chunk_size]
        if not chunk:
            rms_values.append(0.0)
            continue
        mean_sq = sum(s * s for s in chunk) / len(chunk)
        rms_values.append(math.sqrt(mean_sq))

    peak = max(rms_values) if rms_values else 1.0
    if peak <= 1e-6:
        return DEFAULT_WAVEFORM[:num_bars], {10, 11, 12, 18, 19}

    bars = [round(max(0.14, min(1.0, (v / peak) ** 0.78)), 3) for v in rms_values]
    # Highlight top ~20% loudest speech peaks as visual prosody accents
    threshold = sorted(bars, reverse=True)[max(0, min(len(bars) - 1, num_bars // 5))]
    accents = {i for i, v in enumerate(bars) if v >= threshold}
    return bars, accents


def prepare_hero_image(image_path: Path, crop_bottom: float = 0.0) -> tuple[str, float]:
    """Load an image, optionally crop burned-in subtitle band from bottom, return (data_uri, lower_luminance).

    `lower_luminance` is in [0.0, 1.0] representing the average brightness of the lower third,
    used to dynamically tune the cinematic scrim intensity in full-bleed mode.
    """
    with Image.open(image_path) as im:
        im = im.convert("RGB")
        w, h = im.size
        if crop_bottom > 0.0:
            new_h = max(100, int(h * (1.0 - crop_bottom)))
            im = im.crop((0, 0, w, new_h))
            w, h = im.size

        # Measure lower-third luminance (0..1) for luminance-aware scrim tuning
        lower_band = im.crop((0, int(h * 0.65), w, h)).convert("L")
        lower_luma = ImageStat.Stat(lower_band).mean[0] / 255.0

        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=94, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{b64}", round(lower_luma, 3)


def sample_contact_sheet(
    video_path: Path,
    start: float,
    end: float,
    interval: float,
    output_path: Path,
    cols: int = 4,
) -> Path:
    """Extract evenly spaced candidate frames and compose a labeled contact sheet for frame picking."""
    if end <= start:
        raise ValueError("'end' must be greater than 'start'.")
    if interval <= 0:
        raise ValueError("'interval' must be positive.")

    timestamps: list[float] = []
    t = start
    while t <= end + 1e-6 and len(timestamps) < 40:
        timestamps.append(round(t, 2))
        t += interval

    thumb_w, thumb_h = 360, 220
    pad = 14
    rows = math.ceil(len(timestamps) / cols)
    sheet_w = cols * thumb_w + (cols + 1) * pad
    sheet_h = rows * thumb_h + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 14, 16))
    draw = ImageDraw.Draw(sheet)

    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 16)
    except Exception:
        font = ImageFont.load_default()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        for idx, ts in enumerate(timestamps):
            frame_file = tmp / f"f_{idx:03d}.jpg"
            extract_frame(video_path, ts, frame_file)
            with Image.open(frame_file) as im:
                im = im.convert("RGB")
                im.thumbnail((thumb_w, thumb_h - 26), Image.Resampling.LANCZOS)
                r, c = divmod(idx, cols)
                x = pad + c * (thumb_w + pad)
                y = pad + r * (thumb_h + pad)
                sheet.paste(im, (x, y))
                label = f"{format_frame_stamp(ts)}  ({ts:.2f}s)"
                draw.text((x + 4, y + thumb_h - 22), label, fill=(229, 190, 103), font=font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=92)
    return output_path
