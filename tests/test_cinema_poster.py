"""Unit and end-to-end tests for cinema-interview-poster."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from cinema_poster.config import PosterSpec, load_specs
from cinema_poster.media import format_frame_stamp, format_timecode
from cinema_poster.renderer import render_poster
from cinema_poster.themes import build_darkroom_html, build_fullbleed_html, parse_semantic_markup

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestCinemaPoster(unittest.TestCase):
    def test_semantic_markup_escaping_and_highlight(self) -> None:
        html_out = parse_semantic_markup("把创意比作==一片云== <test>", "accent")
        self.assertEqual(html_out, '把创意比作<span class="accent">一片云</span> &lt;test&gt;')

    def test_timecode_formatting(self) -> None:
        self.assertEqual(format_timecode(23.12), "00:23")
        self.assertEqual(format_timecode(3665), "01:01:05")
        self.assertEqual(format_frame_stamp(35.08), "00:35.08")

    def test_lead_shorthand_parsing(self) -> None:
        spec = PosterSpec.from_dict({
            "theme": "darkroom",
            "image": "dummy.jpg",
            "lines": ["~背景引入~", "核心==金句=="],
        })
        self.assertEqual(spec.lines[0].role, "lead")
        self.assertEqual(spec.lines[0].text, "背景引入")
        self.assertEqual(spec.lines[1].role, "body")

    def test_html_builders(self) -> None:
        spec = PosterSpec.from_dict({
            "theme": "darkroom",
            "image": "dummy.jpg",
            "speaker": "Rick Rubin",
            "lines": ["~Lead~", "Core ==Cloud=="],
        })
        h1 = build_darkroom_html(spec, "data:image/jpeg;base64,AAA")
        self.assertIn("RICK RUBIN", h1)
        self.assertIn('<span class="accent">Cloud</span>', h1)

        spec.theme = "fullbleed"
        h2 = build_fullbleed_html(spec, "data:image/jpeg;base64,AAA", lower_luminance=0.7)
        self.assertIn('<span class="hl">Cloud</span>', h2)

    def test_end_to_end_render_both_flagship_themes(self) -> None:
        for name in ("rick-rubin-darkroom.json", "rick-rubin-fullbleed.json"):
            specs = load_specs(REPO_ROOT / "examples" / "cinema" / name)
            self.assertEqual(len(specs), 1)
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / f"{name}.png"
                render_poster(specs[0], out)
                self.assertTrue(out.exists())
                with Image.open(out) as im:
                    self.assertEqual(im.size, (2160, 2880))


if __name__ == "__main__":
    unittest.main()
