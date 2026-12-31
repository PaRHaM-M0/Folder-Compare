"""Unit tests for the comparison engine and HTML report.

Run from the project root with either:
    python -m unittest discover -s tests -v
    python -m pytest tests -v
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.compare_engine import compare_folders  # noqa: E402
from app.html_report import write_html_report  # noqa: E402


def _write(root: Path, rel: str, data: bytes) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


class CompareEngineTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.a = base / "A"
        self.b = base / "B"
        self.a.mkdir()
        self.b.mkdir()

        _write(self.a, "same.txt", b"identical content")
        _write(self.b, "same.txt", b"identical content")

        _write(self.a, "sub/nested.bin", b"\x00\x01\x02\x03")
        _write(self.b, "sub/nested.bin", b"\x00\x01\x02\x03")

        _write(self.a, "only_a.txt", b"a only")
        _write(self.b, "only_b.txt", b"b only")

        _write(self.a, "diff_size.txt", b"short")
        _write(self.b, "diff_size.txt", b"much longer content")

        _write(self.a, "diff_content.txt", b"AAAA")
        _write(self.b, "diff_content.txt", b"BBBB")

    def test_classification(self) -> None:
        result = compare_folders(self.a, self.b)

        self.assertEqual(result.total_a, 5)
        self.assertEqual(result.total_b, 5)
        self.assertEqual(
            {rec_a.rel_path for rec_a, _ in result.identical},
            {"same.txt", "sub/nested.bin"},
        )
        self.assertEqual([r.rel_path for r in result.only_a], ["only_a.txt"])
        self.assertEqual([r.rel_path for r in result.only_b], ["only_b.txt"])

        different = {p.rel_path: p for p in result.different}
        self.assertEqual(set(different), {"diff_size.txt", "diff_content.txt"})
        self.assertEqual(different["diff_size.txt"].reason, "Size differs")
        self.assertEqual(different["diff_content.txt"].reason, "Content differs")
        self.assertEqual(result.incomplete_count, 4)

    def test_hashes_are_real_sha256(self) -> None:
        result = compare_folders(self.a, self.b)
        expected = hashlib.sha256(b"identical content").hexdigest()
        same = next(rec_a for rec_a, _ in result.identical if rec_a.name == "same.txt")
        self.assertEqual(same.sha256, expected)
        self.assertEqual(same.size, len(b"identical content"))

    def test_html_order_incomplete_before_identical(self) -> None:
        result = compare_folders(self.a, self.b)
        out = Path(self._tmp.name) / "report.html"
        write_html_report(result, out)
        text = out.read_text(encoding="utf-8")

        self.assertLess(text.index("Incomplete Files"), text.index("Identical Files"))
        self.assertLess(text.index("Only in Folder A"), text.index("Identical Files"))
        for needle in (
            "only_a.txt",
            "only_b.txt",
            "diff_size.txt",
            "diff_content.txt",
            "same.txt",
            "sub/nested.bin",
            hashlib.sha256(b"identical content").hexdigest(),
            "Size differs",
            "Content differs",
        ):
            self.assertIn(needle, text)
        self.assertEqual(text.count("Identical</span>"), 2)


if __name__ == "__main__":
    unittest.main()
