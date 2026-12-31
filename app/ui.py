"""Main window — minimal, dark, macOS-inspired (Clarity · Deference · Depth)."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QPoint,
    QRect,
    QSettings,
    QSize,
    Qt,
    QUrl,
)
from PySide6.QtGui import QColor, QDesktopServices, QFontMetrics, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QFileDialog,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import __version__
from .compare_engine import ComparisonResult
from .copy_engine import CopyOutcome, apply_copy_outcome
from .fonts import barlow, load_fonts, resource_dir
from .html_report import write_html_report
from .styles import build_stylesheet
from .worker import CompareThread, CopyThread


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def svg_icon(name: str, color: str = "#F5F5F7", size: int = 18) -> QIcon:
    path = resource_dir() / "assets" / "icons" / name
    try:
        svg = path.read_text(encoding="utf-8").replace("%COLOR%", color)
        pixmap = QPixmap()
        pixmap.loadFromData(svg.encode("utf-8"))
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                size, size, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            return QIcon(pixmap)
    except OSError:
        pass
    return QIcon()


def elide(text: str, font, width: int) -> str:
    metrics = QFontMetrics(font)
    return metrics.elidedText(text, Qt.TextElideMode.ElideMiddle, max(width, 40))


# --------------------------------------------------------------------------- #
# Custom title bar / traffic lights (drag + double-click zoom)
# --------------------------------------------------------------------------- #
class TrafficButton(QPushButton):
    def __init__(self, object_name: str, symbol: str, tooltip: str, parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setFixedSize(12, 12)
        self.setToolTip(tooltip)
        self._symbol = symbol
        self.setText("")

    def enterEvent(self, event):  # noqa: N802 (Qt naming)
        self.setText(self._symbol)
        super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self.setText("")
        super().leaveEvent(event)


class TitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setFixedHeight(52)
        self._drag_offset: QPoint | None = None

    def _window(self):
        win = self.window()
        return win if isinstance(win, MainWindow) else None

    def mousePressEvent(self, event):  # noqa: N802
        win = self._window()
        if win and event.button() == Qt.MouseButton.LeftButton and not win.isMaximized():
            self._drag_offset = event.globalPosition().toPoint() - win.pos()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):  # noqa: N802
        win = self._window()
        if win and self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            win.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        win = self._window()
        if win:
            win.toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


# --------------------------------------------------------------------------- #
# Folder card (drop target)
# --------------------------------------------------------------------------- #
class FolderCard(QFrame):
    def __init__(self, kind: str, dot_color: str, on_browse, on_drop, parent=None):
        super().__init__(parent)
        self.setObjectName("FolderCard")
        self.setAcceptDrops(True)
        self.setMinimumHeight(96)
        self._on_drop = on_drop

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        dot = QLabel()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background-color:{dot_color};border-radius:4px;")
        kind_label = QLabel(kind)
        kind_label.setObjectName("FolderKindA" if kind == "FOLDER A" else "FolderKindB")
        header.addWidget(dot)
        header.addSpacing(2)
        header.addWidget(kind_label)
        header.addStretch(1)
        layout.addLayout(header)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.path_edit = QLineEdit()
        self.path_edit.setObjectName("PathField")
        self.path_edit.setReadOnly(True)
        self.path_edit.setPlaceholderText("No folder selected")
        self.path_edit.setFixedHeight(38)
        self.path_edit.setCursorPosition(0)
        row.addWidget(self.path_edit, 1)

        self.browse_btn = QPushButton()
        self.browse_btn.setObjectName("BrowseButton")
        self.browse_btn.setFixedHeight(38)
        self.browse_btn.setMinimumWidth(104)
        self.browse_btn.setIcon(svg_icon("folder.svg", "#F5F5F7", 16))
        self.browse_btn.setIconSize(QSize(16, 16))
        self.browse_btn.setText("Browse")
        self.browse_btn.clicked.connect(on_browse)
        row.addWidget(self.browse_btn)
        layout.addLayout(row)
        self._layout_widget = self

    def set_path(self, path: str) -> None:
        self.path_edit.setText(path)
        self.path_edit.setCursorPosition(0)
        self.path_edit.setToolTip(path)

    def path(self) -> str:
        return self.path_edit.text().strip()

    def set_enabled_controls(self, enabled: bool) -> None:
        self.browse_btn.setEnabled(enabled)

    def _set_drag_over(self, over: bool) -> None:
        self.setProperty("dragOver", "true" if over else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def dragEnterEvent(self, event):  # noqa: N802
        if self._has_local_dir(event.mimeData()):
            event.acceptProposedAction()
            self._set_drag_over(True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):  # noqa: N802
        self._set_drag_over(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):  # noqa: N802
        self._set_drag_over(False)
        path = self._first_local_dir(event.mimeData())
        if path:
            self._on_drop(path)
            event.acceptProposedAction()
        else:
            event.ignore()

    @staticmethod
    def _urls(mime):
        if mime is None or not mime.hasUrls():
            return []
        return mime.urls()

    @classmethod
    def _first_local_dir(cls, mime) -> str:
        for url in cls._urls(mime):
            if url.isLocalFile():
                candidate = url.toLocalFile()
                if os.path.isdir(candidate):
                    return candidate
        return ""

    @classmethod
    def _has_local_dir(cls, mime) -> bool:
        return bool(cls._first_local_dir(mime))


# --------------------------------------------------------------------------- #
# Main window
# --------------------------------------------------------------------------- #
class MainWindow(QWidget):
    EDGE = 8

    def __init__(self) -> None:
        super().__init__()
        load_fonts()
        self.setWindowTitle("Folder Compare")
        self.setWindowIcon(QIcon(str(resource_dir() / "assets" / "icon.png")))
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumSize(800, 492)
        self.resize(920, 520)

        self._settings = QSettings("FolderCompare", "FolderCompare")
        self._thread: CompareThread | None = None
        self._result: ComparisonResult | None = None
        self._report_path = ""
        self._running = False
        self._resize_dir: str | None = None
        self._resize_start_geom: QRect | None = None
        self._resize_start_pos: QPoint | None = None

        self._build_ui()
        self.setStyleSheet(build_stylesheet())
        self._restore_state()
        self._refresh_primary_state()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(0)
        self._outer_layout = outer

        self._root = QWidget()
        self._root.setObjectName("RootWindow")
        self._shadow = QGraphicsDropShadowEffect(self._root)
        self._shadow.setBlurRadius(36)
        self._shadow.setOffset(0, 8)
        self._shadow.setColor(QColor(0, 0, 0, 170))
        self._root.setGraphicsEffect(self._shadow)
        outer.addWidget(self._root)

        root_layout = QVBoxLayout(self._root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Title bar ------------------------------------------------------
        title_bar = TitleBar(self._root)
        tb = QHBoxLayout(title_bar)
        tb.setContentsMargins(20, 0, 20, 0)
        tb.setSpacing(8)

        self._close_btn = TrafficButton("TrafficClose", "✕", "Close")
        self._min_btn = TrafficButton("TrafficMin", "−", "Minimize")
        self._max_btn = TrafficButton("TrafficMax", "+", "Zoom")
        self._close_btn.clicked.connect(self.close)
        self._min_btn.clicked.connect(self.showMinimized)
        self._max_btn.clicked.connect(self.toggle_maximized)
        tb.addWidget(self._close_btn)
        tb.addWidget(self._min_btn)
        tb.addWidget(self._max_btn)
        tb.addStretch(1)
        root_layout.addWidget(title_bar)

        # Content --------------------------------------------------------
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(38, 10, 38, 30)
        content_layout.setSpacing(0)

        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        self._title_a = QLabel("Folder")
        self._title_a.setObjectName("AppTitle")
        self._title_a.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._title_b = QLabel("Compare")
        self._title_b.setObjectName("AppTitleStrong")
        self._title_b.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        version = QLabel(f"v{__version__}")
        version.setObjectName("VersionLabel")
        version.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        title_row.addWidget(self._title_a)
        title_row.addWidget(self._title_b)
        title_row.addStretch(1)
        title_row.addWidget(version)
        content_layout.addLayout(title_row)
        content_layout.addSpacing(28)

        # Folder cards + swap -------------------------------------------
        folders = QHBoxLayout()
        folders.setSpacing(10)

        self._card_a = FolderCard(
            "FOLDER A", "#0A84FF",
            on_browse=lambda: self._browse("a"),
            on_drop=lambda p: self._set_folder("a", p),
        )
        self._card_b = FolderCard(
            "FOLDER B", "#30D158",
            on_browse=lambda: self._browse("b"),
            on_drop=lambda p: self._set_folder("b", p),
        )

        swap_wrap = QVBoxLayout()
        swap_wrap.addStretch(1)
        self._swap_btn = QPushButton()
        self._swap_btn.setObjectName("SwapButton")
        self._swap_btn.setFixedSize(34, 34)
        self._swap_btn.setToolTip("Swap")
        self._swap_btn.setIcon(svg_icon("swap.svg", "#F5F5F7", 16))
        self._swap_btn.setIconSize(QSize(16, 16))
        self._swap_btn.clicked.connect(self._swap_folders)
        swap_wrap.addWidget(self._swap_btn)
        swap_wrap.addStretch(1)

        folders.addWidget(self._card_a, 1)
        folders.addLayout(swap_wrap)
        folders.addWidget(self._card_b, 1)
        content_layout.addLayout(folders)
        content_layout.addSpacing(26)

        # Actions ---------------------------------------------------------
        actions = QHBoxLayout()
        actions.setSpacing(10)
        actions.addStretch(1)
        self._primary_btn = QPushButton("Compare")
        self._primary_btn.setObjectName("PrimaryButton")
        self._primary_btn.setFixedSize(196, 44)
        self._primary_btn.clicked.connect(self._on_primary_clicked)
        actions.addWidget(self._primary_btn)

        self._open_btn = QPushButton("Open Report")
        self._open_btn.setObjectName("GhostButton")
        self._open_btn.setFixedSize(156, 44)
        self._open_btn.setIcon(svg_icon("document.svg", "#F5F5F7", 16))
        self._open_btn.setIconSize(QSize(16, 16))
        self._open_btn.setToolTip("Open Report")
        self._open_btn.clicked.connect(self._open_report)
        self._open_btn.hide()
        actions.addWidget(self._open_btn)

        self._save_btn = QPushButton("Save As…")
        self._save_btn.setObjectName("GhostButton")
        self._save_btn.setFixedSize(116, 44)
        self._save_btn.setToolTip("Save As")
        self._save_btn.clicked.connect(self._save_report_as)
        self._save_btn.hide()
        actions.addWidget(self._save_btn)
        actions.addStretch(1)
        content_layout.addLayout(actions)

        # Copy missing (directional, shown after a comparison)-----------
        self._copy_row = QWidget()
        copy_layout = QHBoxLayout(self._copy_row)
        copy_layout.setContentsMargins(0, 0, 0, 0)
        copy_layout.setSpacing(10)
        copy_layout.addStretch(1)

        self._copy_to_a_btn = QPushButton("Copy to A")
        self._copy_to_a_btn.setObjectName("GhostButton")
        self._copy_to_a_btn.setFixedSize(196, 40)
        self._copy_to_a_btn.setIcon(svg_icon("folder.svg", "#0A84FF", 16))
        self._copy_to_a_btn.setIconSize(QSize(16, 16))
        self._copy_to_a_btn.setToolTip("Copy files that exist only in B into A")
        self._copy_to_a_btn.clicked.connect(lambda: self._start_copy("to_a"))
        copy_layout.addWidget(self._copy_to_a_btn)

        self._copy_to_b_btn = QPushButton("Copy to B")
        self._copy_to_b_btn.setObjectName("GhostButton")
        self._copy_to_b_btn.setFixedSize(196, 40)
        self._copy_to_b_btn.setIcon(svg_icon("folder.svg", "#30D158", 16))
        self._copy_to_b_btn.setIconSize(QSize(16, 16))
        self._copy_to_b_btn.setToolTip("Copy files that exist only in A into B")
        self._copy_to_b_btn.clicked.connect(lambda: self._start_copy("to_b"))
        copy_layout.addWidget(self._copy_to_b_btn)

        copy_layout.addStretch(1)
        self._copy_row.hide()
        content_layout.addSpacing(16)
        content_layout.addWidget(self._copy_row)

        # Progress --------------------------------------------------------
        self._progress_wrap = QWidget()
        pw = QVBoxLayout(self._progress_wrap)
        pw.setContentsMargins(2, 0, 2, 0)
        pw.setSpacing(9)
        top_row = QHBoxLayout()
        self._current_label = QLabel("")
        self._current_label.setObjectName("CurrentFile")
        self._current_label.setMinimumWidth(0)
        self._percent_label = QLabel("")
        self._percent_label.setObjectName("PercentLabel")
        top_row.addWidget(self._current_label, 1)
        top_row.addWidget(self._percent_label)
        pw.addLayout(top_row)
        self._progress = QProgressBar()
        self._progress.setRange(0, 1000)
        self._progress.setValue(0)
        self._progress.setFixedHeight(4)
        self._progress.setTextVisible(False)
        pw.addWidget(self._progress)
        self._progress_wrap.hide()
        content_layout.addSpacing(22)
        content_layout.addWidget(self._progress_wrap)

        # Summary ---------------------------------------------------------
        self._summary_card = QFrame()
        self._summary_card.setObjectName("SummaryCard")
        srow = QHBoxLayout(self._summary_card)
        srow.setContentsMargins(22, 18, 22, 18)
        srow.setSpacing(0)
        self._stat_numbers: dict[str, QLabel] = {}
        stat_defs = [
            ("incomplete", "Incomplete", "#FF9F0A"),
            ("only_a", "Only in A", "#FF453A"),
            ("only_b", "Only in B", "#FF9F0A"),
            ("identical", "Identical", "#30D158"),
        ]
        for idx, (key, label, color) in enumerate(stat_defs):
            if idx > 0:
                divider = QFrame()
                divider.setObjectName("StatDivider")
                divider.setFixedWidth(1)
                srow.addWidget(divider)
                srow.addSpacing(22)
            block = QVBoxLayout()
            block.setSpacing(5)
            number = QLabel("0")
            number.setObjectName("StatNumber")
            block.addWidget(number)
            label_row = QHBoxLayout()
            label_row.setSpacing(7)
            dot = QLabel()
            dot.setFixedSize(8, 8)
            dot.setStyleSheet(f"background-color:{color};border-radius:4px;")
            text = QLabel(label)
            text.setObjectName("StatLabel")
            label_row.addWidget(dot)
            label_row.addWidget(text)
            label_row.addStretch(1)
            block.addLayout(label_row)
            srow.addLayout(block, 1)
            if idx < len(stat_defs) - 1:
                srow.addSpacing(22)
            self._stat_numbers[key] = number
        self._summary_card.hide()
        content_layout.addSpacing(22)
        content_layout.addWidget(self._summary_card)

        content_layout.addStretch(1)

        self._report_label = QLabel("")
        self._report_label.setObjectName("ReportPath")
        self._report_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        content_layout.addWidget(self._report_label)

        root_layout.addWidget(content, 1)

        # Edge-resize event filtering on every child widget.
        for widget in self.findChildren(QWidget):
            widget.setMouseTracking(True)
            widget.installEventFilter(self)
        self.setMouseTracking(True)

    # -------------------------------------------------------------- state
    def _restore_state(self) -> None:
        folder_a = self._settings.value("folder_a", "")
        folder_b = self._settings.value("folder_b", "")
        if folder_a:
            self._card_a.set_path(folder_a)
        if folder_b:
            self._card_b.set_path(folder_b)
        geometry = self._settings.value("geometry")
        if geometry:
            try:
                self.restoreGeometry(geometry)
            except Exception:
                pass

    def _save_state(self) -> None:
        self._settings.setValue("folder_a", self._card_a.path())
        self._settings.setValue("folder_b", self._card_b.path())
        if not self.isMaximized():
            self._settings.setValue("geometry", self.saveGeometry())

    def _refresh_primary_state(self) -> None:
        ready = bool(self._card_a.path() and self._card_b.path())
        if self._running:
            self._primary_btn.setEnabled(True)
        else:
            self._primary_btn.setEnabled(ready)

    def _refresh_copy_buttons(self) -> None:
        if self._result is None:
            self._copy_row.hide()
            return
        to_a = len(self._result.only_b)   # only in B -> copy into A
        to_b = len(self._result.only_a)   # only in A -> copy into B
        self._copy_to_a_btn.setText(f"Copy to A \u00b7 {to_a:,}")
        self._copy_to_b_btn.setText(f"Copy to B \u00b7 {to_b:,}")
        self._copy_to_a_btn.setVisible(to_a > 0)
        self._copy_to_b_btn.setVisible(to_b > 0)
        self._copy_row.setVisible(to_a > 0 or to_b > 0)

    def _update_stats(self) -> None:
        if self._result is None:
            return
        result = self._result
        self._stat_numbers["incomplete"].setText(f"{result.incomplete_count:,}")
        self._stat_numbers["only_a"].setText(f"{len(result.only_a):,}")
        self._stat_numbers["only_b"].setText(f"{len(result.only_b):,}")
        self._stat_numbers["identical"].setText(f"{len(result.identical):,}")

    def _begin_busy(self) -> None:
        self._running = True
        self._primary_btn.setText("Cancel")
        self._primary_btn.setProperty("cancel", "true")
        self._primary_btn.style().unpolish(self._primary_btn)
        self._primary_btn.style().polish(self._primary_btn)
        self._card_a.set_enabled_controls(False)
        self._card_b.set_enabled_controls(False)
        self._swap_btn.setEnabled(False)
        self._copy_to_a_btn.setEnabled(False)
        self._copy_to_b_btn.setEnabled(False)
        self._progress_wrap.show()
        self._progress.setValue(0)
        self._percent_label.setText("")
        self._current_label.setText("")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

    def _set_folder(self, kind: str, path: str) -> None:
        if not path:
            return
        card = self._card_a if kind == "a" else self._card_b
        card.set_path(path)
        self._clear_results()
        self._save_state()
        self._refresh_primary_state()

    def _clear_results(self) -> None:
        self._result = None
        self._report_path = ""
        self._summary_card.hide()
        self._open_btn.hide()
        self._save_btn.hide()
        self._report_label.setText("")

    def _browse(self, kind: str) -> None:
        card = self._card_a if kind == "a" else self._card_b
        start = card.path() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(
            self, "Folder A" if kind == "a" else "Folder B", start
        )
        if chosen:
            self._set_folder(kind, chosen)

    def _swap_folders(self) -> None:
        path_a, path_b = self._card_a.path(), self._card_b.path()
        self._card_a.set_path(path_b)
        self._card_b.set_path(path_a)
        self._clear_results()
        self._save_state()
        self._refresh_primary_state()

    # ------------------------------------------------------------ actions
    def _on_primary_clicked(self) -> None:
        if self._running:
            if self._thread is not None:
                self._thread.cancel()
            return
        self._start_compare()

    def _start_compare(self) -> None:
        folder_a = self._card_a.path()
        folder_b = self._card_b.path()
        if not folder_a or not folder_b:
            return
        if os.path.normcase(os.path.realpath(folder_a)) == os.path.normcase(
            os.path.realpath(folder_b)
        ):
            QMessageBox.information(self, "Folder Compare", "Select two different folders.")
            return

        self._clear_results()
        self._summary_card.hide()
        self._report_label.setText("")

        self._begin_busy()

        report_path = self._default_report_path()
        thread = CompareThread(folder_a, folder_b, report_path, parent=self)
        thread.worker.progress.connect(self._on_progress)
        thread.worker.finished.connect(self._on_finished)
        thread.worker.finished.connect(thread.quit)
        thread.worker.failed.connect(self._on_failed)
        thread.worker.failed.connect(thread.quit)
        thread.worker.cancelled.connect(self._on_cancelled)
        thread.worker.cancelled.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        self._thread = thread
        thread.start_comparison()

    def _default_report_path(self) -> str:
        from PySide6.QtCore import QStandardPaths

        documents = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )
        base = Path(documents) if documents else Path.home() / "Documents"
        folder = base / "FolderCompare Reports"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return str(folder / f"FolderCompare_Report_{stamp}.html")

    def _end_running_state(self) -> None:
        self._running = False
        QApplication.restoreOverrideCursor()
        self._primary_btn.setText("Compare")
        self._primary_btn.setProperty("cancel", "false")
        self._primary_btn.style().unpolish(self._primary_btn)
        self._primary_btn.style().polish(self._primary_btn)
        self._card_a.set_enabled_controls(True)
        self._card_b.set_enabled_controls(True)
        self._swap_btn.setEnabled(True)
        self._copy_to_a_btn.setEnabled(True)
        self._copy_to_b_btn.setEnabled(True)
        self._progress_wrap.hide()
        self._thread = None
        self._refresh_primary_state()
        self._refresh_copy_buttons()

    def _on_progress(self, done: int, total: int, current: str) -> None:
        if total <= 0:
            self._progress.setRange(0, 0)
            self._percent_label.setText("")
        else:
            self._progress.setRange(0, 1000)
            value = int(done * 1000 / total)
            self._progress.setValue(value)
            self._percent_label.setText(f"{int(done * 100 / total)}%")
        font = self._current_label.font()
        self._current_label.setText(elide(current, font, 620))
        self._current_label.setToolTip(current)

    def _on_finished(self, result: ComparisonResult, report_path: str) -> None:
        self._result = result
        self._report_path = report_path
        self._update_stats()
        self._summary_card.show()
        self._open_btn.show()
        self._save_btn.show()
        name = Path(report_path).name
        font = self._report_label.font()
        self._report_label.setText(elide(name, font, 700))
        self._report_label.setToolTip(report_path)
        self._end_running_state()

    def _on_failed(self, message: str) -> None:
        self._end_running_state()
        QMessageBox.critical(self, "Folder Compare", message)

    def _on_cancelled(self) -> None:
        self._end_running_state()

    def _start_copy(self, direction: str) -> None:
        if self._running or self._result is None:
            return
        if direction == "to_a":
            records = list(self._result.only_b)   # in B, missing in A
            source_root, dest_root = self._result.folder_b, self._result.folder_a
        else:
            records = list(self._result.only_a)   # in A, missing in B
            source_root, dest_root = self._result.folder_a, self._result.folder_b
        if not records:
            return

        self._open_btn.hide()
        self._save_btn.hide()
        self._begin_busy()

        thread = CopyThread(source_root, dest_root, records, direction, parent=self)
        thread.worker.progress.connect(self._on_progress)
        thread.worker.finished.connect(self._on_copy_finished)
        thread.worker.finished.connect(thread.quit)
        thread.worker.cancelled.connect(self._on_copy_cancelled)
        thread.worker.cancelled.connect(thread.quit)
        thread.worker.failed.connect(self._on_failed)
        thread.worker.failed.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        self._thread = thread
        thread.start_copy()

    def _finish_copy(self, outcome: CopyOutcome) -> None:
        if self._result is not None and outcome.copied:
            apply_copy_outcome(self._result, outcome)
            self._update_stats()
            # Regenerate the HTML report so it reflects the new state.
            try:
                new_report = self._default_report_path()
                write_html_report(self._result, new_report)
                self._report_path = new_report
            except OSError:
                pass
            self._open_btn.show()
            self._save_btn.show()
            font = self._report_label.font()
            self._report_label.setText(elide(Path(self._report_path).name, font, 700))
            self._report_label.setToolTip(self._report_path)
        elif self._result is not None:
            self._open_btn.show()
            self._save_btn.show()
        self._end_running_state()
        if outcome.skipped or outcome.errors:
            lines = []
            if outcome.skipped:
                lines.append(f"Skipped (already exists): {len(outcome.skipped):,}")
            if outcome.errors:
                lines.append(f"Failed: {len(outcome.errors):,}")
                lines.append(outcome.errors[0][0] + ": " + outcome.errors[0][1])
            QMessageBox.information(
                self, "Folder Compare", "\n".join(lines)
            )

    def _on_copy_finished(self, outcome: CopyOutcome) -> None:
        self._finish_copy(outcome)

    def _on_copy_cancelled(self, outcome: CopyOutcome) -> None:
        self._finish_copy(outcome)

    def _open_report(self) -> None:
        if self._report_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._report_path))

    def _save_report_as(self) -> None:
        if self._result is None:
            return
        start_dir = str(Path(self._report_path).parent) if self._report_path else str(Path.home())
        start_name = Path(self._report_path).name if self._report_path else "FolderCompare_Report.html"
        chosen, _filter = QFileDialog.getSaveFileName(
            self, "Save Report", str(Path(start_dir) / start_name), "HTML (*.html)"
        )
        if not chosen:
            return
        if not chosen.lower().endswith(".html"):
            chosen += ".html"
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            write_html_report(self._result, chosen)
        finally:
            QApplication.restoreOverrideCursor()
        self._report_path = chosen
        font = self._report_label.font()
        self._report_label.setText(elide(Path(chosen).name, font, 700))
        self._report_label.setToolTip(chosen)

    # ------------------------------------------------------- window frame
    def toggle_maximized(self) -> None:
        if self.isMaximized():
            self.showNormal()
            self._outer_layout.setContentsMargins(24, 24, 24, 24)
            self._shadow.setEnabled(True)
            self._root.setProperty("maximized", "false")
        else:
            self.showMaximized()
            self._outer_layout.setContentsMargins(0, 0, 0, 0)
            self._shadow.setEnabled(False)
            self._root.setProperty("maximized", "true")
        self._root.style().unpolish(self._root)
        self._root.style().polish(self._root)
        self.update()

    def changeEvent(self, event):  # noqa: N802
        if event.type() == QEvent.Type.WindowStateChange:
            maximized = self.isMaximized()
            self._outer_layout.setContentsMargins(
                0, 0, 0, 0
            ) if maximized else self._outer_layout.setContentsMargins(24, 24, 24, 24)
            self._shadow.setEnabled(not maximized)
            self._root.setProperty("maximized", "true" if maximized else "false")
            self._root.style().unpolish(self._root)
            self._root.style().polish(self._root)
        super().changeEvent(event)

    # Edge resize ---------------------------------------------------------
    def _edge_dirs(self, global_pos: QPoint) -> str:
        if self.isMaximized():
            return ""
        local = self._root.mapFromGlobal(global_pos)
        rect = self._root.rect()
        dirs = ""
        if local.x() < self.EDGE:
            dirs += "L"
        elif local.x() >= rect.width() - self.EDGE:
            dirs += "R"
        if local.y() < self.EDGE:
            dirs += "T"
        elif local.y() >= rect.height() - self.EDGE:
            dirs += "B"
        return dirs

    def eventFilter(self, watched, event):  # noqa: N802
        if self._running and event.type() in (
            QEvent.Type.MouseButtonRelease,
        ):
            pass  # resizing stays available; no special handling needed
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            dirs = self._edge_dirs(event.globalPosition().toPoint())
            if dirs and not isinstance(watched, (QPushButton, QLineEdit)):
                self._resize_dir = dirs
                self._resize_start_geom = self.geometry()
                self._resize_start_pos = event.globalPosition().toPoint()
                QApplication.setOverrideCursor(
                    {
                        "L": Qt.CursorShape.SizeHorCursor, "R": Qt.CursorShape.SizeHorCursor,
                        "T": Qt.CursorShape.SizeVerCursor, "B": Qt.CursorShape.SizeVerCursor,
                        "LT": Qt.CursorShape.SizeFDiagCursor, "RB": Qt.CursorShape.SizeFDiagCursor,
                        "RT": Qt.CursorShape.SizeBDiagCursor, "LB": Qt.CursorShape.SizeBDiagCursor,
                    }.get(dirs, Qt.CursorShape.ArrowCursor)
                )
                return True
        elif event.type() == QEvent.Type.MouseMove and self._resize_dir is not None:
            if event.buttons() & Qt.MouseButton.LeftButton:
                self._apply_resize(event.globalPosition().toPoint())
                return True
        elif event.type() == QEvent.Type.MouseButtonRelease and self._resize_dir is not None:
            self._resize_dir = None
            self._resize_start_geom = None
            self._resize_start_pos = None
            QApplication.restoreOverrideCursor()
            return True
        return super().eventFilter(watched, event)

    def _apply_resize(self, global_pos: QPoint) -> None:
        if self._resize_start_geom is None or self._resize_start_pos is None or not self._resize_dir:
            return
        start = self._resize_start_geom
        delta = global_pos - self._resize_start_pos
        left, top, right, bottom = start.left(), start.top(), start.right(), start.bottom()
        if "L" in self._resize_dir:
            left = min(left + delta.x(), right - self.minimumWidth())
        if "R" in self._resize_dir:
            right = max(right + delta.x(), left + self.minimumWidth())
        if "T" in self._resize_dir:
            top = min(top + delta.y(), bottom - self.minimumHeight())
        if "B" in self._resize_dir:
            bottom = max(bottom + delta.y(), top + self.minimumHeight())
        self.setGeometry(QRect(QPoint(left, top), QPoint(right, bottom)))

    def closeEvent(self, event):  # noqa: N802
        if self._thread is not None and self._thread.isRunning():
            self._thread.cancel()
            self._thread.wait(3000)
        self._save_state()
        super().closeEvent(event)
