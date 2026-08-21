"""Resolve accent colors from pywal when available, else ANSI indices."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from rich.color import Color as RichColor
from rich.style import Style


def _wal_colors_path() -> Path | None:
    cache_root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")).expanduser()
    candidate = cache_root / "wal" / "colors.json"
    return candidate if candidate.is_file() else None


@lru_cache(maxsize=1)
def load_wal_colors() -> dict[str, str] | None:
    """Return pywal color map (color0..color15, background, foreground) or None."""
    path = _wal_colors_path()
    if path is None:
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    colors = data.get("colors")
    if not isinstance(colors, dict):
        return None

    out: dict[str, str] = {}
    for key, value in colors.items():
        if isinstance(value, str) and value.startswith("#"):
            out[key] = value

    special = data.get("special")
    if isinstance(special, dict):
        for key in ("background", "foreground", "cursor"):
            value = special.get(key)
            if isinstance(value, str) and value.startswith("#"):
                out[key] = value
    return out or None


def clear_palette_cache() -> None:
    load_wal_colors.cache_clear()
    browser_styles.cache_clear()


@lru_cache(maxsize=1)
def browser_styles() -> dict[str, Style]:
    """Styles for file-browser rows that track the active terminal palette."""
    wal = load_wal_colors()
    if wal:
        # Prefer wal slots that usually carry accent / muted roles.
        directory = wal.get("color4") or wal.get("color6") or wal.get("foreground")
        parent = wal.get("color6") or wal.get("color4") or directory
        file_color = wal.get("color8") or wal.get("color7") or wal.get("foreground")
        return {
            "directory": Style(color=directory, bold=True),
            "parent": Style(color=parent, bold=True),
            "file": Style(color=file_color, dim=True),
        }

    # No pywal: use real ANSI indexes so the terminal palette applies (not RGB names).
    return {
        "directory": Style(color=RichColor.from_ansi(4), bold=True),
        "parent": Style(color=RichColor.from_ansi(6), bold=True),
        "file": Style(color=RichColor.from_ansi(8), dim=True),
    }
