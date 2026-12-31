"""Barlow font loading (all bundled weights)."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase

# weight -> (file name, fallback family names in preference order)
_WEIGHT_FILES: dict[int, tuple[str, tuple[str, ...]]] = {
    200: ("Barlow-ExtraLight.ttf", ("Barlow ExtraLight", "BarlowExtraLight", "Barlow")),
    300: ("Barlow-Light.ttf", ("Barlow Light", "BarlowLight", "Barlow")),
    400: ("Barlow-Regular.ttf", ("Barlow", "Barlow Regular", "Segoe UI")),
    500: ("Barlow-Medium.ttf", ("Barlow Medium", "BarlowMedium", "Barlow")),
    600: ("Barlow-SemiBold.ttf", ("Barlow SemiBold", "BarlowSemiBold", "Barlow")),
    700: ("Barlow-Bold.ttf", ("Barlow Bold", "BarlowBold", "Barlow")),
}

FONT_FAMILIES: dict[int, str] = {}


def resource_dir() -> Path:
    """Base directory that contains assets/ (works frozen and from source)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent.parent


def load_fonts() -> dict[int, str]:
    fonts_dir = resource_dir() / "assets" / "fonts"
    available: set[str] = set()
    database = QFontDatabase()
    for family in database.families():
        available.add(family)

    for weight, (filename, fallbacks) in _WEIGHT_FILES.items():
        chosen = next((name for name in fallbacks if name in available), fallbacks[0])
        font_path = fonts_dir / filename
        if font_path.is_file():
            font_id = QFontDatabase.addApplicationFont(str(font_path))
            if font_id >= 0:
                getter = getattr(
                    QFontDatabase, "applicationFontFamilies", None
                ) or getattr(QFontDatabase, "fontFamilies", None)
                families = getter(font_id) if getter else []
                if families:
                    # e.g. ['Barlow', 'Barlow SemiBold'] -> prefer the
                    # weight-specific family (last entry) when present.
                    chosen = families[-1] if len(families) > 1 else families[0]
        FONT_FAMILIES[weight] = chosen
    return FONT_FAMILIES


def barlow(weight: int = 400, size: float = 13, italic: bool = False) -> QFont:
    family = FONT_FAMILIES.get(weight) or FONT_FAMILIES.get(400, "Barlow")
    font = QFont(family)
    font.setPixelSize(int(round(size)))
    font.setItalic(italic)
    # When the distinct static file is registered, its own family name is used;
    # asking Qt for the matching weight keeps the plain "Barlow" fallback correct.
    font.setWeight(QFont.Weight(weight))
    return font
