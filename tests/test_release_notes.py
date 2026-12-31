"""Tests for scripts/release_notes.py (CHANGELOG -> GitHub Release notes)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import release_notes  # noqa: E402

_SAMPLE = """# Changelog

## [Unreleased]

### Added

- Unreleased thing.

## [1.2.0] - 2026-01-01

### Added

- New thing.

## [1.1.2] - 2025-12-31

### Fixed

- Old thing.

[Unreleased]: https://example.com/compare/v1.2.0...HEAD
[1.2.0]: https://example.com/releases/tag/v1.2.0
[1.1.2]: https://example.com/releases/tag/v1.1.2
"""


class ReleaseNotesTest(unittest.TestCase):
    def test_extracts_requested_section_only(self) -> None:
        body = release_notes.extract(_SAMPLE, "1.2.0")
        self.assertIn("New thing.", body)
        self.assertNotIn("Old thing.", body)
        self.assertNotIn("Unreleased thing.", body)

    def test_extracts_last_section_without_link_lines(self) -> None:
        body = release_notes.extract(_SAMPLE, "1.1.2")
        self.assertIn("Old thing.", body)
        self.assertNotIn("https://example.com", body)

    def test_missing_version_raises(self) -> None:
        with self.assertRaises(ValueError):
            release_notes.extract(_SAMPLE, "9.9.9")

    def test_empty_section_raises(self) -> None:
        with self.assertRaises(ValueError):
            release_notes.extract("## [1.0.0] - 2026-01-01\n\n## [0.1.0]\n\n- x\n", "1.0.0")


if __name__ == "__main__":
    unittest.main()
