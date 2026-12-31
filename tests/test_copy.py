"""Tests for directional copy of missing files (Copy to A / Copy to B)."""

from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.compare_engine import compare_folders  # noqa: E402
from app.copy_engine import apply_copy_outcome, copy_missing_files  # noqa: E402


def _write(root: Path, rel: str, data: bytes) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


class CopyMissingTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.a = base / "A"
        self.b = base / "B"
        self.a.mkdir()
        self.b.mkdir()

        _write(self.a, "same.txt", b"identical")
        _write(self.b, "same.txt", b"identical")
        _write(self.b, "nested/only_in_b.bin", b"b-only-bytes")
        _write(self.a, "only_in_a.txt", b"a-only")
        _write(self.a, "diff.txt", b"AAAA")
        _write(self.b, "diff.txt", b"BBBB")

    def test_copy_to_a_copies_only_missing_and_preserves_paths(self) -> None:
        result = compare_folders(self.a, self.b)
        self.assertEqual([r.rel_path for r in result.only_b], ["nested/only_in_b.bin"])

        outcome = copy_missing_files(self.b, self.a, result.only_b, "to_a")
        self.assertEqual([r.rel_path for r in outcome.copied], ["nested/only_in_b.bin"])
        self.assertEqual(outcome.errors, [])
        self.assertEqual(outcome.skipped, [])

        copied = self.a / "nested" / "only_in_b.bin"
        self.assertTrue(copied.is_file())
        self.assertEqual(copied.read_bytes(), b"b-only-bytes")
        # "Different" and the other direction's file remain untouched.
        self.assertEqual((self.a / "diff.txt").read_bytes(), b"AAAA")
        self.assertFalse((self.b / "only_in_a.txt").exists())

        apply_copy_outcome(result, outcome)
        self.assertEqual(result.only_b, [])
        self.assertIn(
            "nested/only_in_b.bin",
            {rec_a.rel_path for rec_a, _ in result.identical},
        )
        self.assertEqual([r.rel_path for r in result.only_a], ["only_in_a.txt"])
        self.assertIsNotNone(result.updated_at)

    def test_copy_to_b(self) -> None:
        result = compare_folders(self.a, self.b)
        outcome = copy_missing_files(self.a, self.b, result.only_a, "to_b")
        self.assertEqual([r.rel_path for r in outcome.copied], ["only_in_a.txt"])
        self.assertEqual((self.b / "only_in_a.txt").read_bytes(), b"a-only")

        apply_copy_outcome(result, outcome)
        self.assertEqual(result.only_a, [])
        self.assertEqual(len(result.only_b), 1)

    def test_never_overwrites_existing_destination(self) -> None:
        result = compare_folders(self.a, self.b)
        # Simulate a file appearing in A after the comparison.
        _write(self.a, "nested/only_in_b.bin", b"pre-existing")

        outcome = copy_missing_files(self.b, self.a, result.only_b, "to_a")
        self.assertEqual(outcome.copied, [])
        self.assertEqual(outcome.skipped, ["nested/only_in_b.bin"])
        self.assertEqual((self.a / "nested" / "only_in_b.bin").read_bytes(), b"pre-existing")

        apply_copy_outcome(result, outcome)
        self.assertEqual(len(result.only_b), 1)  # still missing, not identical

    def test_copied_file_hash_matches_source(self) -> None:
        result = compare_folders(self.a, self.b)
        outcome = copy_missing_files(self.b, self.a, result.only_b, "to_a")
        record = outcome.copied[0]
        self.assertEqual(record.sha256, hashlib.sha256(b"b-only-bytes").hexdigest())

    def test_cancellation_is_partial_and_reported(self) -> None:
        result = compare_folders(self.a, self.b)
        outcome = copy_missing_files(
            self.b, self.a, result.only_b, "to_a", is_cancelled=lambda: True
        )
        self.assertTrue(outcome.cancelled)
        self.assertEqual(outcome.copied, [])
        self.assertFalse((self.a / "nested" / "only_in_b.bin").exists())


if __name__ == "__main__":
    unittest.main()
