"""Unit and end-to-end tests for x-memo-cards."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from x_memo.parser import MemoSection, balance_sections_across_pages, load_memo
from x_memo.renderer import format_inline_markup, render_memo

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestXMemo(unittest.TestCase):
    def test_inline_markup(self) -> None:
        html_out = format_inline_markup("Grow ==4,600%== with **AEO** <script>")
        self.assertEqual(
            html_out,
            'Grow <mark class="hl">4,600%</mark> with <strong>AEO</strong> &lt;script&gt;',
        )

    def test_balanced_pagination(self) -> None:
        sections = [
            MemoSection(heading=f"Sec {i}", bullets=["One concise bullet point."] * 3)
            for i in range(10)
        ]
        pages = balance_sections_across_pages(sections, num_pages=2)
        self.assertEqual(len(pages), 2)
        self.assertEqual(sum(len(p) for p in pages), 10)
        # Page 1 has title overhead so it should take <= Page 2 sections
        self.assertLessEqual(len(pages[0]), len(pages[1]))

    def test_end_to_end_render_examples(self) -> None:
        for example in ("granola-aeo-en.md", "interview-growth-zh.md"):
            doc = load_memo(REPO_ROOT / "examples" / example)
            with tempfile.TemporaryDirectory() as tmp:
                pages, preview = render_memo(doc, Path(tmp), stem=example.replace(".md", ""))
                self.assertEqual(len(pages), 2)
                self.assertIsNotNone(preview)
                assert preview is not None
                self.assertTrue(preview.exists())
                with Image.open(pages[0]) as im:
                    self.assertEqual(im.size, (2160, 2700))


if __name__ == "__main__":
    unittest.main()
