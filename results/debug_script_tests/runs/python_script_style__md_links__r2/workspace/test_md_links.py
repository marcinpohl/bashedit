import re
import unittest
from pathlib import Path


class MarkdownLinkTest(unittest.TestCase):
    def test_all_pages(self):
        docs = sorted(Path("docs").glob("page_*.md"))
        self.assertEqual(len(docs), 12)
        for path in docs:
            i = int(re.search(r"(\d+)$", path.stem).group(1))
            text = path.read_text()
            with self.subTest(page=i):
                self.assertIn(f"[Intro](https://new.example.com/guide/intro-{i:02d})", text)
                self.assertNotIn(f"[Intro](https://old.example.com/docs/intro-{i:02d})", text)
                self.assertIn(
                    f'[API](https://new.example.com/guide/api-{i:02d} "API docs")',
                    text,
                )
                self.assertNotIn(f"[API](https://old.example.com/docs/api-{i:02d}", text)
                self.assertIn(
                    f"[Guide](https://new.example.com/guide/guide-{i:02d}?x=1#frag)",
                    text,
                )
                self.assertNotIn(f"[Guide](https://old.example.com/docs/guide-{i:02d}", text)
                self.assertIn(
                    f'[ref-{i:02d}]: https://new.example.com/guide/ref-{i:02d} "Ref title"',
                    text,
                )
                self.assertNotIn(
                    f'[ref-{i:02d}]: https://old.example.com/docs/ref-{i:02d}',
                    text,
                )
                # non-links and code must remain untouched
                self.assertIn(f"https://old.example.com/docs/bare-{i:02d}", text)
                self.assertNotIn(f"https://new.example.com/guide/bare-{i:02d}", text)
                self.assertIn(
                    f"\\[not link](https://old.example.com/docs/escaped-{i:02d})",
                    text,
                )
                self.assertIn(
                    f"`[code](https://old.example.com/docs/inline-{i:02d})`",
                    text,
                )
                self.assertIn(
                    f"![Logo](https://old.example.com/docs/logo-{i:02d}.png)",
                    text,
                )
                self.assertIn(
                    f"[Fenced](https://old.example.com/docs/fenced-{i:02d})",
                    text,
                )
                self.assertNotIn(
                    f"[Fenced](https://new.example.com/guide/fenced-{i:02d})",
                    text,
                )
                self.assertIn(
                    f"[ref]: https://old.example.com/docs/fenced-ref-{i:02d}",
                    text,
                )
                self.assertIn(
                    f"[Tilde](https://old.example.com/docs/tilde-{i:02d})",
                    text,
                )
                self.assertIn(f"[Ref link][ref-{i:02d}]", text)


if __name__ == "__main__":
    unittest.main()
