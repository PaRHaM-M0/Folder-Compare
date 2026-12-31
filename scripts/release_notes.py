"""Extract one version's section from CHANGELOG.md for a GitHub Release.

Usage:
    python scripts/release_notes.py 1.2.0 > release-notes.md
    python scripts/release_notes.py 1.2.0 --output release-notes.md

Exits non-zero (and writes nothing useful) when the version has no
``## [X.Y.Z]`` section, so a mistagged release fails loudly instead of
publishing empty notes. Used by .github/workflows/release.yml.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def extract(changelog: str, version: str) -> str:
    """Return the body of the ``## [<version>]`` section (notes only)."""
    heading = re.compile(rf"^## \[{re.escape(version)}\].*$", re.MULTILINE)
    match = heading.search(changelog)
    if not match:
        raise ValueError(f"CHANGELOG.md has no '## [{version}]' section")
    rest = changelog[match.end():]
    next_heading = re.search(r"^## \[", rest, re.MULTILINE)
    body = rest[: next_heading.start()] if next_heading else rest
    # Drop trailing comparison-link reference lines if they got captured.
    body = re.sub(r"^\[[^\]]+\]:.*$", "", body, flags=re.MULTILINE).strip()
    if not body:
        raise ValueError(f"CHANGELOG section [{version}] is empty")
    return body + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", help="version to extract, e.g. 1.2.0 (no leading v)")
    parser.add_argument("--output", "-o", help="write to this file instead of stdout")
    parser.add_argument(
        "--changelog", default=str(ROOT / "CHANGELOG.md"), help="path to CHANGELOG.md"
    )
    args = parser.parse_args(argv)

    try:
        notes = extract(Path(args.changelog).read_text(encoding="utf-8"), args.version)
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.output:
        Path(args.output).write_text(notes, encoding="utf-8")
    else:
        sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
