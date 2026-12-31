"""Tests for scripts/bump_version.py (keeps every version location in sync)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import bump_version  # noqa: E402

_FIXTURES = {
    "VERSION": "1.1.2\n",
    "app/__init__.py": '__version__ = "1.1.2"\n',
    "version_info.txt": (
        "    filevers=(1, 1, 2, 0),\n"
        "    prodvers=(1, 1, 2, 0),\n"
        "        StringStruct('FileVersion', '1.1.2.0'),\n"
        "        StringStruct('ProductVersion', '1.1.2')])\n"
    ),
    "build.bat": '@echo off\r\n    set "VERSION=1.1.2"\r\n',
}


class BumpVersionTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        for rel, content in _FIXTURES.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))

    def test_check_passes_on_synced_fixtures(self) -> None:
        self.assertEqual(bump_version.check(self.root), [])

    def test_bump_rewrites_every_location(self) -> None:
        changed = bump_version.bump("2.0.0", root=self.root)
        self.assertEqual(
            set(changed), {"VERSION", "app/__init__.py", "version_info.txt", "build.bat"}
        )
        self.assertEqual(bump_version.check(self.root), [])
        self.assertEqual(bump_version.current_version(self.root), "2.0.0")
        info = (self.root / "version_info.txt").read_text(encoding="utf-8")
        self.assertIn("filevers=(2, 0, 0, 0)", info)
        self.assertIn("'2.0.0.0'", info)

    def test_bump_preserves_crlf_in_build_bat(self) -> None:
        bump_version.bump("2.0.0", root=self.root)
        raw = (self.root / "build.bat").read_bytes()
        self.assertIn(b"\r\n", raw)
        self.assertIn(b'set "VERSION=2.0.0"', raw)

    def test_dry_run_writes_nothing(self) -> None:
        bump_version.bump("2.0.0", root=self.root, dry_run=True)
        self.assertEqual(bump_version.current_version(self.root), "1.1.2")

    def test_invalid_versions_rejected(self) -> None:
        for bad in ("v2.0.0", "2.0", "2.0.0.0", "2.0.0-beta", "", "two"):
            with self.assertRaises(ValueError):
                bump_version.bump(bad, root=self.root)

    def test_check_detects_desync(self) -> None:
        (self.root / "app" / "__init__.py").write_text(
            '__version__ = "9.9.9"\n', encoding="utf-8"
        )
        problems = bump_version.check(self.root)
        self.assertTrue(any("app/__init__.py" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
