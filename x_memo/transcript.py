"""Extract clean text transcripts & metadata from YouTube/podcast URLs via yt-dlp."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def _clean_vtt(vtt_text: str) -> str:
    """Strip WebVTT timestamps, tags, and duplicate rolling lines into clean prose."""
    lines: list[str] = []
    seen_recent: list[str] = []
    for raw in vtt_text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        if "-->" in line or re.match(r"^\d+$", line):
            continue
        # Remove inline VTT tags like <00:01:02.000><c>
        line = re.sub(r"<[^>]+>", "", line).strip()
        if not line:
            continue
        if line in seen_recent:
            continue
        lines.append(line)
        seen_recent.append(line)
        if len(seen_recent) > 6:
            seen_recent.pop(0)
    return "\n".join(lines)


def fetch_video_transcript(url: str, output_dir: Path, langs: str = "zh-Hans,zh,en") -> tuple[Path, Path]:
    """Download video metadata and subtitle transcript (no heavy video download) via yt-dlp."""
    yt_dlp = shutil.which("yt-dlp")
    if not yt_dlp:
        raise RuntimeError("yt-dlp not found in PATH. Install via `pip install yt-dlp`.")

    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        cmd = [
            yt_dlp,
            "--skip-download",
            "--write-info-json",
            "--write-subs",
            "--write-auto-subs",
            "--sub-langs", langs,
            "--sub-format", "vtt",
            "-o", str(tmp / "source.%(ext)s"),
            url,
        ]
        subprocess.run(cmd, check=True)

        info_files = list(tmp.glob("*.info.json"))
        meta: dict = {}
        if info_files:
            raw_meta = json.loads(info_files[0].read_text(encoding="utf-8"))
            meta = {
                "title": raw_meta.get("title", ""),
                "uploader": raw_meta.get("uploader", ""),
                "duration": raw_meta.get("duration", 0),
                "webpage_url": raw_meta.get("webpage_url", url),
            }

        vtt_files = sorted(tmp.glob("*.vtt"))
        if not vtt_files:
            raise RuntimeError(f"No subtitles available for URL: {url}")

        cleaned = _clean_vtt(vtt_files[0].read_text(encoding="utf-8", errors="ignore"))

        meta_path = output_dir / "source_meta.json"
        transcript_path = output_dir / "transcript.txt"
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        transcript_path.write_text(cleaned, encoding="utf-8")
        return transcript_path, meta_path
