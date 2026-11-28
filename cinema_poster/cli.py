"""CLI entrypoint for Cinema Interview Poster."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from .config import VALID_FONTS, VALID_LOOKS, VALID_THEMES, load_specs
from .media import sample_contact_sheet
from .renderer import build_contact_sheet, find_chrome, render_poster


def cmd_check_env(_args: argparse.Namespace) -> int:
    ok = True
    checks: list[tuple[str, bool, str]] = []

    try:
        chrome = find_chrome()
        checks.append(("Chrome/Chromium", True, chrome))
    except RuntimeError as exc:
        checks.append(("Chrome/Chromium", False, str(exc)))
        ok = False

    for tool in ("ffmpeg", "ffprobe"):
        path = shutil.which(tool)
        checks.append((tool, bool(path), path or "not found in PATH"))
        if not path:
            ok = False

    yt_dlp = shutil.which("yt-dlp")
    checks.append(("yt-dlp (optional)", bool(yt_dlp), yt_dlp or "not installed (only needed for URL mode)"))

    for name, passed, detail in checks:
        mark = "OK" if passed else "MISSING"
        print(f"[{mark:7s}] {name}: {detail}")

    return 0 if ok else 1


def cmd_sample(args: argparse.Namespace) -> int:
    video = Path(args.video)
    if not video.exists():
        print(f"Error: video file not found: {video}", file=sys.stderr)
        return 1
    out = Path(args.output)
    sample_contact_sheet(video, args.start, args.end, args.interval, out, cols=args.cols)
    print(f"Sample contact sheet written to: {out}")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec)
    if not spec_path.exists():
        print(f"Error: spec JSON not found: {spec_path}", file=sys.stderr)
        return 1

    specs = load_specs(spec_path)
    out_dir = Path(args.output_dir) if args.output_dir else spec_path.parent / "out"
    rendered: list[Path] = []

    for idx, spec in enumerate(specs, start=1):
        if args.theme:
            spec.theme = args.theme
        if args.look:
            spec.look = args.look
        if args.font:
            spec.font = args.font
        if args.scale:
            spec.scale = args.scale

        if args.output and len(specs) == 1:
            out_path = Path(args.output)
        elif spec.output:
            p = Path(spec.output)
            out_path = p if p.is_absolute() else (out_dir / p)
        else:
            out_path = out_dir / f"{spec_path.stem}_{idx:02d}_{spec.theme}.png"

        result = render_poster(spec, out_path, keep_html=args.keep_html)
        rendered.append(result)
        print(f"Rendered [{spec.theme} | {spec.look}]: {result}")

    if len(rendered) > 1 or args.contact_sheet:
        sheet_path = out_dir / "contact_sheet.jpg"
        build_contact_sheet(rendered, sheet_path)
        print(f"Contact sheet written to: {sheet_path}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cinema-poster",
        description="Cinema Interview Poster — Criterion Darkroom & A24 Full-Bleed editorial quote poster engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_env = sub.add_parser("check-env", help="Verify Chrome, ffmpeg, ffprobe, and optional yt-dlp.")
    p_env.set_defaults(func=cmd_check_env)

    p_sample = sub.add_parser("sample", help="Extract candidate frames into a labeled contact sheet.")
    p_sample.add_argument("video", help="Path to local video file.")
    p_sample.add_argument("--start", type=float, required=True, help="Start timestamp in seconds.")
    p_sample.add_argument("--end", type=float, required=True, help="End timestamp in seconds.")
    p_sample.add_argument("--interval", type=float, default=0.5, help="Sampling interval in seconds (default: 0.5).")
    p_sample.add_argument("--cols", type=int, default=4, help="Columns in contact sheet (default: 4).")
    p_sample.add_argument("-o", "--output", default="samples_contact_sheet.jpg", help="Output contact sheet path.")
    p_sample.set_defaults(func=cmd_sample)

    p_render = sub.add_parser("render", help="Render one or more posters from a JSON spec file.")
    p_render.add_argument("spec", help="Path to JSON spec (single card, array, or {cards: [...]})")
    p_render.add_argument("-o", "--output", help="Output PNG path (single-card spec only).")
    p_render.add_argument("--output-dir", help="Output directory for rendered posters.")
    p_render.add_argument("--theme", choices=VALID_THEMES, help="Override theme (darkroom | fullbleed).")
    p_render.add_argument("--look", choices=VALID_LOOKS, help="Override filmic look preset.")
    p_render.add_argument("--font", choices=VALID_FONTS, help="Override font mood (serif | sans).")
    p_render.add_argument("--scale", type=int, choices=[1, 2, 3], help="Device scale factor (default: 2 -> 2160x2880).")
    p_render.add_argument("--keep-html", action="store_true", help="Also save the generated HTML next to PNG.")
    p_render.add_argument("--contact-sheet", action="store_true", help="Always generate contact_sheet.jpg.")
    p_render.set_defaults(func=cmd_render)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
