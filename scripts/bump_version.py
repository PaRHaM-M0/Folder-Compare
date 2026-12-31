"""Bump (or verify) the Folder Compare version everywhere it is recorded.

The version lives in a handful of files that must agree:

    VERSION                plain ``X.Y.Z``
    app/__init__.py        ``__version__ = "X.Y.Z"``  (single source of
                           truth at runtime; main.py imports it)
    version_info.txt       Windows resource: filevers/prodvers tuples,
                           FileVersion ``X.Y.Z.0``, ProductVersion ``X.Y.Z``
    build.bat              fallback ``VERSION`` used only if the VERSION
                           file is missing

Usage:
    python scripts/bump_version.py 1.2.0           # bump all files
    python scripts/bump_version.py 1.2.0 --dry-run # show what would change
    python scripts/bump_version.py --check         # verify sync, exit != 0
                                                   # if anything disagrees

CI runs ``--check`` so a half-bumped version can never be merged by
accident. After bumping, also move the CHANGELOG ``[Unreleased]`` section
to the new version and tag the release (see README -> "Versioning").
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")

# (path relative to root, substitution pattern, replacement template)
# Replacement templates use {v} = X.Y.Z and {v4} = X.Y.Z.0
_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("VERSION", re.compile(r"^\d+\.\d+\.\d+\s*$", re.MULTILINE), "{v}\n"),
    (
        "app/__init__.py",
        re.compile(r'__version__\s*=\s*"[^"]*"'),
        '__version__ = "{v}"',
    ),
    (
        "version_info.txt",
        re.compile(r"filevers=\(\d+, \d+, \d+, \d+\)"),
        "filevers={tup}",
    ),
    (
        "version_info.txt",
        re.compile(r"prodvers=\(\d+, \d+, \d+, \d+\)"),
        "prodvers={tup}",
    ),
    (
        "version_info.txt",
        re.compile(r"(StringStruct\('FileVersion', ')[^']*(')"),
        r"\g<1>{v4}\g<2>",
    ),
    (
        "version_info.txt",
        re.compile(r"(StringStruct\('ProductVersion', ')[^']*(')"),
        r"\g<1>{v}\g<2>",
    ),
    (
        "build.bat",
        re.compile(r'set "VERSION=[^"]*"'),
        'set "VERSION={v}"',
    ),
)


def _validate(version: str) -> tuple[int, int, int]:
    if not VERSION_RE.match(version):
        raise ValueError(
            f"Invalid version {version!r}: expected MAJOR.MINOR.PATCH "
            "(e.g. 1.2.0, no leading 'v', no pre-release suffix)."
        )
    major, minor, patch = (int(part) for part in version.split("."))
    return major, minor, patch


def _read(path: Path) -> str:
    # Bytes round-trip so CRLF files (build.bat) keep their line endings.
    return path.read_bytes().decode("utf-8")


def _write(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def current_version(root: Path = ROOT) -> str:
    """Version recorded in the VERSION file (the release-facing value)."""
    return _read(root / "VERSION").strip()


def check(root: Path = ROOT) -> list[str]:
    """Return a list of problems; empty means every file agrees."""
    try:
        version = current_version(root)
        _validate(version)
    except (OSError, ValueError) as exc:
        return [f"VERSION: {exc}"]

    major, minor, patch = _validate(version)
    problems: list[str] = []

    def text_of(rel: str) -> str:
        try:
            return _read(root / rel)
        except OSError as exc:
            problems.append(f"{rel}: cannot read ({exc})")
            return ""

    init_text = text_of("app/__init__.py")
    if init_text and f'__version__ = "{version}"' not in init_text:
        problems.append(f'app/__init__.py: __version__ is not "{version}"')

    info_text = text_of("version_info.txt")
    if info_text:
        tup = f"({major}, {minor}, {patch}, 0)"
        for key in ("filevers", "prodvers"):
            if f"{key}={tup}" not in info_text:
                problems.append(f"version_info.txt: {key} is not {tup}")
        if f"'{version}.0'" not in info_text:
            problems.append(f"version_info.txt: FileVersion is not '{version}.0'")
        if f"StringStruct('ProductVersion', '{version}')" not in info_text:
            problems.append(f"version_info.txt: ProductVersion is not '{version}'")

    bat_text = text_of("build.bat")
    if bat_text and f'set "VERSION={version}"' not in bat_text:
        problems.append(f'build.bat: fallback VERSION is not "{version}"')

    return problems


def bump(version: str, root: Path = ROOT, dry_run: bool = False) -> list[str]:
    """Rewrite every version location to `version`. Returns changed files."""
    major, minor, patch = _validate(version)
    changed: list[str] = []
    cache: dict[str, str] = {}

    for rel, pattern, template in _RULES:
        path = root / rel
        if rel not in cache:
            cache[rel] = _read(path)
        text = cache[rel]
        replacement = template.format(
            v=version,
            v4=f"{version}.0",
            tup=f"({major}, {minor}, {patch}, 0)",
        )
        # Group templates contain back-references meant for re.sub; the
        # .format() above only fills {v}/{v4}, the \g<..> stay intact.
        new_text, count = pattern.subn(replacement, text)
        if count == 0:
            raise ValueError(f"{rel}: no version pattern matched -- file layout changed?")
        if new_text != text and rel not in changed:
            changed.append(rel)
        cache[rel] = new_text

    if not dry_run:
        for rel in changed:
            _write(root / rel, cache[rel])
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", nargs="?", help="new version, e.g. 1.2.0")
    parser.add_argument("--dry-run", action="store_true", help="print changes without writing")
    parser.add_argument("--check", action="store_true", help="verify all version files agree")
    args = parser.parse_args(argv)

    if args.check:
        problems = check()
        if problems:
            print("Version files are out of sync:")
            for problem in problems:
                print(f"  - {problem}")
            return 1
        print(f"[OK] All version files agree on {current_version()}")
        return 0

    if not args.version:
        parser.error("a version is required unless --check is given")

    try:
        changed = bump(args.version, dry_run=args.dry_run)
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    verb = "Would update" if args.dry_run else "Updated"
    print(f"{verb} to {args.version}:")
    for rel in changed:
        print(f"  - {rel}")
    if not changed:
        print("  (nothing to change -- already at this version)")
    if not args.dry_run:
        print(
            "Next: move the CHANGELOG [Unreleased] section to "
            f"[{args.version}], run the tests, commit, then tag v{args.version}."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
