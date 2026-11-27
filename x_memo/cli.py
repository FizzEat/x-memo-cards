"""CLI entrypoint for X Memo Cards."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from .parser import HIGHLIGHT_PALETTES, PAPER_THEMES, load_memo
from .renderer import ASPECT_DIMENSIONS, find_chrome, render_memo
from .transcript import fetch_video_transcript


def cmd_check_env(_args: argparse.Namespace) -> int:
    ok = True
    try:
        chrome = find_chrome()
        print(f"[OK     ] Chrome/Chromium: {chrome}")
    except RuntimeError as exc:
        print(f"[MISSING] Chrome/Chromium: {exc}")
        ok = False

    yt_dlp = shutil.which("yt-dlp")
    print(f"[{'OK' if yt_dlp else 'OPTIONAL':7s}] yt-dlp: {yt_dlp or 'not installed (only needed for fetch-transcript)'}")
    return 0 if ok else 1


def cmd_fetch_transcript(args: argparse.Namespace) -> int:
    out_dir = Path(args.output_dir)
    transcript_path, meta_path = fetch_video_transcript(args.url, out_dir, langs=args.langs)
    print(f"Transcript saved: {transcript_path}")
    print(f"Metadata saved:   {meta_path}")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    src = Path(args.input)
    if not src.exists():
        print(f"Error: input file not found: {src}", file=sys.stderr)
        return 1

    doc = load_memo(src)
    if args.highlight:
        doc.highlight = args.highlight
    if args.paper:
        doc.paper = args.paper
    if args.pages:
        doc.pages = args.pages
    if args.aspect:
        doc.aspect = args.aspect
    if args.scale:
        doc.scale = args.scale
    if args.footer is not None:
        doc.footer = args.footer

    out_dir = Path(args.output_dir) if args.output_dir else src.parent / "out"
    pages, preview = render_memo(doc, out_dir, stem=src.stem, keep_html=args.keep_html)
    for p in pages:
        print(f"Rendered page:    {p}")
    if preview:
        print(f"X 2-card preview: {preview}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="x-memo",
        description="High-density 2-page X (Twitter) memo & video takeaway card generator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_env = sub.add_parser("check-env", help="Verify Chrome/Chromium and optional yt-dlp.")
    p_env.set_defaults(func=cmd_check_env)

    p_fetch = sub.add_parser("fetch-transcript", help="Extract clean video subtitles & metadata via yt-dlp.")
    p_fetch.add_argument("url", help="Video URL (YouTube, etc.).")
    p_fetch.add_argument("--langs", default="zh-Hans,zh,en", help="Preferred subtitle languages.")
    p_fetch.add_argument("-o", "--output-dir", default="./transcripts", help="Directory to save transcript.txt")
    p_fetch.set_defaults(func=cmd_fetch_transcript)

    p_render = sub.add_parser("render", help="Render a Markdown or JSON memo into high-density X cards.")
    p_render.add_argument("input", help="Path to .md or .json memo file.")
    p_render.add_argument("--output-dir", help="Output directory (default: <input_dir>/out).")
    p_render.add_argument("--highlight", choices=list(HIGHLIGHT_PALETTES.keys()), help="Highlighter accent color.")
    p_render.add_argument("--paper", choices=list(PAPER_THEMES.keys()), help="Paper finish (white | ivory | dark).")
    p_render.add_argument("--pages", type=int, choices=[1, 2, 3, 4], help="Number of balanced pages (default: 2).")
    p_render.add_argument("--aspect", choices=list(ASPECT_DIMENSIONS.keys()), help="Card aspect ratio (4:5 | 3:4).")
    p_render.add_argument("--scale", type=int, choices=[1, 2, 3], help="Retina scale factor (default: 2).")
    p_render.add_argument("--footer", help="Optional subtle footer attribution text.")
    p_render.add_argument("--keep-html", action="store_true", help="Save generated HTML alongside PNGs.")
    p_render.set_defaults(func=cmd_render)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
