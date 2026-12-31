"""Background workers (keep the UI fluid on large trees)."""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal, Slot

from .compare_engine import ComparisonCancelled, FileRecord, compare_folders
from .copy_engine import copy_missing_files
from .html_report import write_html_report


class CompareWorker(QObject):
    progress = Signal(int, int, str)
    finished = Signal(object, str)   # ComparisonResult, report path
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, folder_a: str, folder_b: str, report_path: str) -> None:
        super().__init__()
        self._folder_a = folder_a
        self._folder_b = folder_b
        self._report_path = report_path
        self._cancel_requested = False

    @Slot()
    def request_cancel(self) -> None:
        self._cancel_requested = True

    def _is_cancelled(self) -> bool:
        return self._cancel_requested

    @Slot()
    def run(self) -> None:
        try:
            result = compare_folders(
                self._folder_a,
                self._folder_b,
                on_progress=lambda done, total, current: self.progress.emit(done, total, current),
                is_cancelled=self._is_cancelled,
            )
            write_html_report(result, self._report_path)
        except ComparisonCancelled:
            self.cancelled.emit()
            return
        except Exception as exc:  # surfaced to the user, never swallowed silently
            self.failed.emit(str(exc))
            return
        self.finished.emit(result, self._report_path)


class CompareThread(QThread):
    """Convenience wrapper owning one CompareWorker."""

    def __init__(self, folder_a: str, folder_b: str, report_path: str, parent=None) -> None:
        super().__init__(parent)
        self.worker = CompareWorker(folder_a, folder_b, report_path)
        self.worker.moveToThread(self)

    def start_comparison(self) -> None:
        self.started.connect(self.worker.run)
        self.start()

    def cancel(self) -> None:
        self.worker.request_cancel()


class CopyWorker(QObject):
    progress = Signal(int, int, str)
    finished = Signal(object)    # CopyOutcome
    failed = Signal(str)
    cancelled = Signal(object)   # CopyOutcome (partial)

    def __init__(self, source_root: str, dest_root: str,
                 records: list[FileRecord], direction: str) -> None:
        super().__init__()
        self._source_root = source_root
        self._dest_root = dest_root
        self._records = records
        self._direction = direction
        self._cancel_requested = False

    @Slot()
    def request_cancel(self) -> None:
        self._cancel_requested = True

    def _is_cancelled(self) -> bool:
        return self._cancel_requested

    @Slot()
    def run(self) -> None:
        try:
            outcome = copy_missing_files(
                self._source_root,
                self._dest_root,
                self._records,
                self._direction,
                on_progress=lambda done, total, current: self.progress.emit(done, total, current),
                is_cancelled=self._is_cancelled,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
            return
        if outcome.cancelled:
            self.cancelled.emit(outcome)
        else:
            self.finished.emit(outcome)


class CopyThread(QThread):
    """Convenience wrapper owning one CopyWorker."""

    def __init__(self, source_root: str, dest_root: str,
                 records: list[FileRecord], direction: str, parent=None) -> None:
        super().__init__(parent)
        self.worker = CopyWorker(source_root, dest_root, records, direction)
        self.worker.moveToThread(self)

    def start_copy(self) -> None:
        self.started.connect(self.worker.run)
        self.start()

    def cancel(self) -> None:
        self.worker.request_cancel()
