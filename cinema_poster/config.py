"""Configuration schema and validation for Cinema Interview Poster specs."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VALID_THEMES = ("darkroom", "fullbleed")
VALID_LOOKS = ("kodak-500t", "portra-400", "ilford-hp5", "neutral")
VALID_FONTS = ("serif", "sans")


@dataclass
class QuoteLine:
    text: str
    role: str = "body"  # "lead" | "body"


@dataclass
class PosterSpec:
    """Validated specification for a single cinema interview poster."""

    theme: str = "darkroom"
    look: str = "kodak-500t"
    font: str = "serif"

    # Source: either video + frame_time, or still image path
    video: str | None = None
    frame_time: float | None = None
    image: str | None = None

    # Optional vertical/horizontal focus for object-position (e.g. "50% 14%")
    focus: str = "center 14%"
    # Optional crop to strip burned-in subtitles from bottom of source image (0.0 - 0.5)
    crop_bottom: float = 0.0

    # Quote content
    lines: list[QuoteLine] = field(default_factory=list)
    en_subtitle: str | None = None

    # Interview archive metadata
    show: str = "INTERVIEW ARCHIVE"
    episode: str | None = None
    speaker: str = ""
    speaker_role: str = ""
    start_time: float | None = None
    end_time: float | None = None
    timecode_label: str | None = None
    footer_tag: str | None = None

    # Output options
    output: str | None = None
    scale: int = 2
    grain: bool = True
    accent_color: str = "#E5BE67"

    @classmethod
    def from_dict(cls, data: dict[str, Any], base_dir: Path | None = None) -> "PosterSpec":
        theme = str(data.get("theme", "darkroom")).strip().lower()
        if theme not in VALID_THEMES:
            raise ValueError(f"Unsupported theme '{theme}'. Choose from: {', '.join(VALID_THEMES)}")

        look = str(data.get("look", "kodak-500t")).strip().lower()
        if look not in VALID_LOOKS:
            raise ValueError(f"Unsupported look '{look}'. Choose from: {', '.join(VALID_LOOKS)}")

        font = str(data.get("font", "serif")).strip().lower()
        if font not in VALID_FONTS:
            raise ValueError(f"Unsupported font '{font}'. Choose from: {', '.join(VALID_FONTS)}")

        raw_lines = data.get("lines", [])
        if not raw_lines or not isinstance(raw_lines, list):
            raise ValueError("'lines' must be a non-empty list of strings or {text, role} objects.")

        lines: list[QuoteLine] = []
        for item in raw_lines:
            if isinstance(item, str):
                text = item.strip()
                if text.startswith("~") and text.endswith("~") and len(text) > 2:
                    lines.append(QuoteLine(text=text[1:-1].strip(), role="lead"))
                else:
                    lines.append(QuoteLine(text=text, role="body"))
            elif isinstance(item, dict):
                text = str(item.get("text", "")).strip()
                role = str(item.get("role", "body")).strip().lower()
                if role not in ("lead", "body"):
                    role = "body"
                if text:
                    lines.append(QuoteLine(text=text, role=role))
            else:
                raise ValueError(f"Invalid line entry: {item!r}")

        def resolve_path(val: str | None) -> str | None:
            if not val:
                return None
            p = Path(val)
            if not p.is_absolute() and base_dir is not None:
                candidate = (base_dir / p).resolve()
                if candidate.exists():
                    return str(candidate)
            return str(p)

        video = resolve_path(data.get("video"))
        image = resolve_path(data.get("image"))
        if not video and not image:
            raise ValueError("Spec must provide either 'video' (with 'frame_time') or 'image'.")
        if video and data.get("frame_time") is None and not image:
            raise ValueError("Spec with 'video' must also specify 'frame_time' (seconds).")

        crop_bottom = float(data.get("crop_bottom", 0.0))
        if not (0.0 <= crop_bottom < 0.55):
            raise ValueError("'crop_bottom' must be in [0.0, 0.55).")

        return cls(
            theme=theme,
            look=look,
            font=font,
            video=video,
            frame_time=float(data["frame_time"]) if data.get("frame_time") is not None else None,
            image=image,
            focus=str(data.get("focus", "center 14%")),
            crop_bottom=crop_bottom,
            lines=lines,
            en_subtitle=data.get("en_subtitle"),
            show=str(data.get("show", "INTERVIEW ARCHIVE")),
            episode=data.get("episode"),
            speaker=str(data.get("speaker", "")),
            speaker_role=str(data.get("speaker_role", "")),
            start_time=float(data["start_time"]) if data.get("start_time") is not None else None,
            end_time=float(data["end_time"]) if data.get("end_time") is not None else None,
            timecode_label=data.get("timecode_label"),
            footer_tag=data.get("footer_tag"),
            output=data.get("output"),
            scale=int(data.get("scale", 2)),
            grain=bool(data.get("grain", True)),
            accent_color=str(data.get("accent_color", "#E5BE67")),
        )


def load_specs(path: Path) -> list[PosterSpec]:
    """Load either a single PosterSpec JSON object or a list of PosterSpec objects."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    base_dir = path.parent
    if isinstance(raw, dict):
        if "cards" in raw and isinstance(raw["cards"], list):
            defaults = {k: v for k, v in raw.items() if k != "cards"}
            return [PosterSpec.from_dict({**defaults, **card}, base_dir=base_dir) for card in raw["cards"]]
        return [PosterSpec.from_dict(raw, base_dir=base_dir)]
    if isinstance(raw, list):
        return [PosterSpec.from_dict(item, base_dir=base_dir) for item in raw]
    raise ValueError("JSON spec must be an object, a {cards: [...]} bundle, or an array of objects.")
