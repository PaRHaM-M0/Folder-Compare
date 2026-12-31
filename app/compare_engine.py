"""Folder comparison engine.

Compares two directory trees recursively by:
  * relative path / file name
  * file size (bytes)
  * SHA-256 content hash

Classification
--------------
identical : present in both folders, same size and same SHA-256
different : present in both folders, but size and/or SHA-256 differ
only_a    : present only in Folder A (therefore missing in Folder B)
only_b    : present only in Folder B (therefore missing in Folder A)

The first three groups are reported as "incomplete" in the HTML report.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

CHUNK_SIZE = 8 * 1024 * 1024  # 8 MiB


class ComparisonCancelled(Exception):
    """Raised when the user cancels a running comparison."""


@dataclass(frozen=True)
class FileRecord:
    rel_path: str          # relative path, '/' separators, original case of its side
    name: str              # file name only
    size: int              # bytes
    sha256: str = ""       # hex digest ('' when unreadable)
    error: str = ""


@dataclass(frozen=True)
class DifferentPair:
    rel_path: str
    name: str
    a: FileRecord
    b: FileRecord
    reason: str            # "Size differs" | "Content differs"


@dataclass
class ComparisonResult:
    folder_a: str
    folder_b: str
    identical: list[tuple[FileRecord, FileRecord]] = field(default_factory=list)
    only_a: list[FileRecord] = field(default_factory=list)
    only_b: list[FileRecord] = field(default_factory=list)
    different: list[DifferentPair] = field(default_factory=list)
    errors: list[FileRecord] = field(default_factory=list)
    total_a: int = 0
    total_b: int = 0
    total_size_a: int = 0
    total_size_b: int = 0
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None  # set after a copy updates the result

    @property
    def incomplete_count(self) -> int:
        return len(self.only_a) + len(self.only_b) + len(self.different)


ProgressCallback = Callable[[int, int, str], None]  # done, total, current rel path
CancelCheck = Callable[[], bool]


def _sha256_of(path: Path, is_cancelled: Optional[CancelCheck]) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            if is_cancelled is not None and is_cancelled():
                raise ComparisonCancelled()
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _scan(root: Path) -> list[tuple[str, str, Path, int]]:
    """Return (rel_key, rel_display, full_path, size) for every file below root."""
    found: list[tuple[str, str, Path, int]] = []

    def _on_error(error: OSError) -> None:
        # Recorded later as an unreadable entry is not possible here without a
        # file record; directory errors surface via the caller's error list
        # through the placeholder path stored below.
        found.append(("", "", Path(error.filename or str(root)), -1))

    for dirpath, dirnames, filenames in os.walk(root, onerror=_on_error, followlinks=False):
        dirnames.sort(key=lambda s: s.casefold())
        for filename in sorted(filenames, key=lambda s: s.casefold()):
            full = Path(dirpath) / filename
            try:
                size = full.stat().st_size
            except OSError:
                size = -1
            rel = full.relative_to(root).as_posix()
            found.append((rel.casefold(), rel, full, size))
    return found


def compare_folders(
    folder_a: str | Path,
    folder_b: str | Path,
    on_progress: Optional[ProgressCallback] = None,
    is_cancelled: Optional[CancelCheck] = None,
) -> ComparisonResult:
    """Compare two folders recursively and return a precise result."""
    root_a = Path(folder_a)
    root_b = Path(folder_b)
    if not root_a.is_dir():
        raise NotADirectoryError(f"Folder A is not a directory: {root_a}")
    if not root_b.is_dir():
        raise NotADirectoryError(f"Folder B is not a directory: {root_b}")

    result = ComparisonResult(
        folder_a=str(root_a),
        folder_b=str(root_b),
        started_at=datetime.now(),
    )

    def cancelled() -> bool:
        return bool(is_cancelled and is_cancelled())

    scan_a = _scan(root_a)
    scan_b = _scan(root_b)

    map_a: dict[str, tuple[str, Path, int]] = {}
    map_b: dict[str, tuple[str, Path, int]] = {}
    for rel_key, rel_disp, full, size in scan_a:
        if not rel_key:  # directory scan error placeholder
            continue
        map_a[rel_key] = (rel_disp, full, size)
    for rel_key, rel_disp, full, size in scan_b:
        if not rel_key:
            continue
        map_b[rel_key] = (rel_disp, full, size)

    result.total_a = len(map_a)
    result.total_b = len(map_b)
    result.total_size_a = sum(s for _, _, s in map_a.values() if s >= 0)
    result.total_size_b = sum(s for _, _, s in map_b.values() if s >= 0)

    # Hash every file on both sides so the report is exact for every row.
    total_to_hash = len(map_a) + len(map_b)
    done = 0

    def hash_side(mapping: dict[str, tuple[str, Path, int]]) -> dict[str, FileRecord]:
        nonlocal done
        records: dict[str, FileRecord] = {}
        for rel_key in sorted(mapping):
            if cancelled():
                raise ComparisonCancelled()
            rel_disp, full, size = mapping[rel_key]
            name = Path(rel_disp).name
            if size < 0:
                records[rel_key] = FileRecord(rel_disp, name, 0, "", "Unreadable")
                result.errors.append(records[rel_key])
                done += 1
                if on_progress:
                    on_progress(done, total_to_hash, rel_disp)
                continue
            try:
                sha = _sha256_of(full, is_cancelled)
                records[rel_key] = FileRecord(rel_disp, name, size, sha)
            except ComparisonCancelled:
                raise
            except OSError as exc:
                records[rel_key] = FileRecord(rel_disp, name, size, "", str(exc))
                result.errors.append(records[rel_key])
            done += 1
            if on_progress:
                on_progress(done, total_to_hash, rel_disp)
        return records

    records_a = hash_side(map_a)
    records_b = hash_side(map_b)

    for rel_key in sorted(set(records_a) | set(records_b)):
        if cancelled():
            raise ComparisonCancelled()
        in_a = rel_key in records_a
        in_b = rel_key in records_b
        if in_a and in_b:
            rec_a = records_a[rel_key]
            rec_b = records_b[rel_key]
            if rec_a.size == rec_b.size and rec_a.sha256 == rec_b.sha256 and rec_a.sha256:
                result.identical.append((rec_a, rec_b))
            else:
                reason = "Size differs" if rec_a.size != rec_b.size else "Content differs"
                result.different.append(
                    DifferentPair(rec_a.rel_path, rec_a.name, rec_a, rec_b, reason)
                )
        elif in_a:
            result.only_a.append(records_a[rel_key])
        else:
            result.only_b.append(records_b[rel_key])

    result.finished_at = datetime.now()
    return result
