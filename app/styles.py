"""Apple-inspired dark stylesheet (semantic system colours, layered materials)."""

from __future__ import annotations

from .fonts import FONT_FAMILIES


def _f(weight: int) -> str:
    family = FONT_FAMILIES.get(weight, "Barlow")
    return f'"{family}"'


def build_stylesheet() -> str:
    regular = _f(400)
    medium = _f(500)
    semibold = _f(600)
    light = _f(300)

    return f"""
* {{
    font-family: {regular};
    font-size: 13px;
    color: #F5F5F7;
    outline: none;
}}
QWidget#RootWindow {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #252528, stop:0.45 #1C1C1E, stop:1 #161617);
    border: 1px solid rgba(255,255,255,0.10);
    border-radius: 16px;
}}
QWidget#RootWindow[maximized="true"] {{ border-radius: 0px; border: none; }}
QWidget#TitleBar {{ background: transparent; }}
QLabel#AppTitle {{ font-family: {light}; font-size: 30px; color: #F5F5F7; }}
QLabel#AppTitleStrong {{ font-family: {semibold}; font-size: 30px; color: #F5F5F7; }}
QLabel#VersionLabel {{ font-family: {medium}; font-size: 12px; color: #6E6E73; }}
QLabel#SectionLabel {{
    font-family: {semibold}; font-size: 11px; color: #A1A1A6;
}}
QLabel#FolderKindA {{ font-family: {semibold}; font-size: 12px; color: #0A84FF; }}
QLabel#FolderKindB {{ font-family: {semibold}; font-size: 12px; color: #30D158; }}
QLabel#CurrentFile {{ font-family: {regular}; font-size: 12px; color: #86868B; }}
QLabel#PercentLabel {{ font-family: {medium}; font-size: 12px; color: #A1A1A6; }}
QLabel#ReportPath {{ font-family: {regular}; font-size: 12px; color: #6E6E73; }}

QFrame#FolderCard {{
    background: rgba(44,44,46,0.55);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 16px;
}}
QFrame#FolderCard[dragOver="true"] {{
    border: 1px solid rgba(10,132,255,0.85);
    background: rgba(10,132,255,0.10);
}}
QFrame#SummaryCard {{
    background: rgba(28,28,30,0.65);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px;
}}
QLineEdit#PathField {{
    font-family: {medium}; font-size: 13px; color: #F5F5F7;
    background: rgba(0,0,0,0.28);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 10px;
    padding: 0 12px;
    selection-background-color: rgba(10,132,255,0.45);
}}
QLineEdit#PathField:focus {{ border: 1px solid rgba(10,132,255,0.70); }}
QLineEdit#PathField::placeholder {{ color: #6E6E73; font-family: {regular}; }}

QPushButton {{
    font-family: {medium}; font-size: 13px; color: #F5F5F7;
    border-radius: 10px; padding: 0 16px;
}}
QPushButton#BrowseButton {{
    background: #2C2C2E; border: 1px solid rgba(255,255,255,0.10);
}}
QPushButton#BrowseButton:hover {{ background: #3A3A3C; }}
QPushButton#BrowseButton:pressed {{ background: #48484A; }}
QPushButton#BrowseButton:disabled {{
    background: rgba(44,44,46,0.45); color: #636366; border-color: rgba(255,255,255,0.05);
}}
QPushButton#PrimaryButton {{
    font-family: {semibold}; font-size: 15px;
    background: #0A84FF; border: 1px solid rgba(255,255,255,0.12);
    border-radius: 12px;
}}
QPushButton#PrimaryButton:hover {{ background: #2A95FF; }}
QPushButton#PrimaryButton:pressed {{ background: #0070E0; }}
QPushButton#PrimaryButton:disabled {{
    background: rgba(10,132,255,0.35); color: rgba(245,245,247,0.55); border-color: transparent;
}}
QPushButton#PrimaryButton[cancel="true"] {{
    background: rgba(255,69,58,0.90);
}}
QPushButton#PrimaryButton[cancel="true"]:hover {{ background: #FF6961; }}
QPushButton#GhostButton {{
    background: rgba(44,44,46,0.70); border: 1px solid rgba(255,255,255,0.10);
}}
QPushButton#GhostButton:hover {{ background: #3A3A3C; }}
QPushButton#GhostButton:pressed {{ background: #48484A; }}
QPushButton#SwapButton {{
    background: #2C2C2E; border: 1px solid rgba(255,255,255,0.12);
    border-radius: 17px; padding: 0;
}}
QPushButton#SwapButton:hover {{ background: #3A3A3C; }}
QPushButton#SwapButton:pressed {{ background: #0A84FF; }}
QPushButton#SwapButton:disabled {{ background: rgba(44,44,46,0.45); }}

QPushButton#TrafficClose {{ background-color: #FF5F57; border-radius: 6px; padding:0; font-size:10px; color: rgba(0,0,0,0.55); }}
QPushButton#TrafficMin {{ background-color: #FEBC2E; border-radius: 6px; padding:0; font-size:10px; color: rgba(0,0,0,0.55); }}
QPushButton#TrafficMax {{ background-color: #28C840; border-radius: 6px; padding:0; font-size:10px; color: rgba(0,0,0,0.55); }}

QProgressBar {{
    background: rgba(255,255,255,0.10);
    border: none; border-radius: 2px; height: 4px;
}}
QProgressBar::chunk {{ background: #0A84FF; border-radius: 2px; }}

QLabel#StatNumber {{ font-family: {light}; font-size: 27px; color: #F5F5F7; }}
QLabel#StatLabel {{ font-family: {semibold}; font-size: 11px; color: #A1A1A6; }}
QFrame#StatDivider {{ background: rgba(255,255,255,0.08); border: none; }}

QMessageBox {{ background-color: #2C2C2E; }}
QMessageBox QLabel {{ font-family: {regular}; font-size: 13px; color: #F5F5F7; }}
QMessageBox QPushButton {{
    font-family: {medium}; background: #48484A; border-radius: 8px;
    padding: 6px 18px; min-width: 76px;
}}
QMessageBox QPushButton:hover {{ background: #636366; }}

QFileDialog {{ background-color: #1C1C1E; }}
QToolTip {{
    background-color: #2C2C2E; color: #F5F5F7;
    border: 1px solid rgba(255,255,255,0.12); border-radius: 8px; padding: 5px 10px;
    font-family: {regular}; font-size: 12px;
}}
"""
