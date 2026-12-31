"""Directional copy of missing files between the two compared folders.

Semantics (exactly what the UI promises):
  * "Copy to A" copies every file that exists only in Folder B into Folder A.
  * "Copy to B" copies every file that exists only in Folder A into Folder B.
  * Relative paths are preserved (subfolders are created as needed).
  * Nothing is ever overwritten: if the destination path already exists
    (e.g. a file appeared after the comparison), that file is *skipped*.
  * After copying, the destination file is verified (size + SHA-256)
    against the source record; a mismatch is reported as an error and the
    file is not counted as copied.
  * "Different" files (present on both sides with different content) are
    never touched by this feature.
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Callable, Optional

from .compare_engine import CHUNK_SIZE, ComparisonResult, FileRecord

ProgressCallback = Callable[[int, int, str], None]
CancelCheck = Callable[[], bool]


@dataclass
class CopyOutcome:
    direction: str  # "to_a" | "to_b"
    copied: list[FileRecord] = field(default_factory=list)  # source-side records
    skipped: list[str] = field(default_factory=list)        # rel paths
    errors: list[tuple[str, str]] = field(default_factory=list)  # (rel path, message)
    cancelled: bool = False


def _dest_path(root: Path, rel_path: str) -> Path:
    return root.joinpath(*PurePosixPath(rel_path).parts)


def _sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def copy_missing_files(
    source_root: str | Path,
    dest_root: str | Path,
    records: list[FileRecord],
    direction: str,
    on_progress: Optional[ProgressCallback] = None,
    is_cancelled: Optional[CancelCheck] = None,
) -> CopyOutcome:
    """Copy `records` (files missing in the destination) preserving rel paths."""
    source = Path(source_root)
    dest = Path(dest_root)
    outcome = CopyOutcome(direction=direction)
    total = len(records)

    for index, record in enumerate(records, 1):
        if is_cancelled is not None and is_cancelled():
            outcome.cancelled = True
            break

        src = _dest_path(source, record.rel_path)
        dst = _dest_path(dest, record.rel_path)
        try:
            if dst.exists():
                outcome.skipped.append(record.rel_path)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                # Verify the copy is byte-identical to the source record.
                if dst.stat().st_size != record.size:
                    raise OSError("Size mismatch after copy")
                if record.sha256 and _sha256_of(dst) != record.sha256:
                    raise OSError("SHA-256 mismatch after copy")
                outcome.copied.append(record)
        except OSError as exc:
            outcome.errors.append((record.rel_path, str(exc)))

        if on_progress:
            on_progress(index, total, record.rel_path)

    return outcome


def apply_copy_outcome(result: ComparisonResult, outcome: CopyOutcome) -> ComparisonResult:
    """Fold a finished (or partially cancelled) copy back into the result.

    Copied files move from the "only in source" list to the identical list,
    so the summary counts and any regenerated HTML report stay accurate.
    """
    if not outcome.copied:
        return result

    copied_keys = {record.rel_path.casefold() for record in outcome.copied}
    existing_identical = {rec_a.rel_path.casefold() for rec_a, _ in result.identical}

    def as_dest_record(record: FileRecord) -> FileRecord:
        return FileRecord(record.rel_path, record.name, record.size, record.sha256)

    if outcome.direction == "to_a":
        result.only_b = [r for r in result.only_b if r.rel_path.casefold() not in copied_keys]
        for record in outcome.copied:
            if record.rel_path.casefold() not in existing_identical:
                result.identical.append((as_dest_record(record), record))
    elif outcome.direction == "to_b":
        result.only_a = [r for r in result.only_a if r.rel_path.casefold() not in copied_keys]
        for record in outcome.copied:
            if record.rel_path.casefold() not in existing_identical:
                result.identical.append((record, as_dest_record(record)))
    else:
        return result

    result.identical.sort(key=lambda pair: pair[0].rel_path.casefold())
    result.updated_at = datetime.now()
    return result
