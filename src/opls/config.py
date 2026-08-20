"""Load and create ~/.config/opls/config.toml."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Mapping

# Action name -> Textual key chord(s). Comma-separated chords are OR'd.
DEFAULT_BINDINGS: dict[str, str] = {
    "save": "ctrl+s",
    "save_as": "ctrl+shift+s",
    "quit": "ctrl+q",
    "new_file": "ctrl+n",
    "close_tab": "ctrl+w",
    "next_tab": "ctrl+tab",
    "prev_tab": "ctrl+shift+tab",
    "zen": "f11",
    "toggle_sidebar": "ctrl+b",
    "focus_tree": "ctrl+shift+e",
    "focus_editor": "ctrl+e",
    "find": "ctrl+f",
    "goto_line": "ctrl+g",
    "help": "f1",
}

BINDING_LABELS: dict[str, str] = {
    "save": "Save",
    "save_as": "Save As",
    "quit": "Quit",
    "new_file": "New",
    "close_tab": "Close tab",
    "next_tab": "Next tab",
    "prev_tab": "Prev tab",
    "zen": "Zen",
    "toggle_sidebar": "Sidebar",
    "focus_tree": "Files",
    "focus_editor": "Editor",
    "find": "Find",
    "goto_line": "Go to line",
    "help": "Help",
}

DEFAULT_EDITOR: dict[str, Any] = {
    "show_hidden": False,
    "show_line_numbers": True,
    "soft_wrap": False,
    "zen_on_start": False,
    "sidebar_width": 28,
    "tab_behavior": "indent",  # "indent" or "focus"
}


DEFAULT_CONFIG_TOML = """\
# opls config — edit bindings and editor preferences freely.
# Keys use Textual chord syntax: ctrl+s, ctrl+shift+s, f11, etc.
# Multiple chords for one action: "ctrl+s,super+s"

[editor]
show_hidden = false
show_line_numbers = true
soft_wrap = false
zen_on_start = false
sidebar_width = 28
tab_behavior = "indent"

[bindings]
save = "ctrl+s"
save_as = "ctrl+shift+s"
quit = "ctrl+q"
new_file = "ctrl+n"
close_tab = "ctrl+w"
next_tab = "ctrl+tab"
prev_tab = "ctrl+shift+tab"
zen = "f11"
toggle_sidebar = "ctrl+b"
focus_tree = "ctrl+shift+e"
focus_editor = "ctrl+e"
find = "ctrl+f"
goto_line = "ctrl+g"
help = "f1"
"""


@dataclass(frozen=True)
class EditorSettings:
    show_hidden: bool = False
    show_line_numbers: bool = True
    soft_wrap: bool = False
    zen_on_start: bool = False
    sidebar_width: int = 28
    tab_behavior: str = "indent"


@dataclass(frozen=True)
class AppConfig:
    path: Path
    editor: EditorSettings = field(default_factory=EditorSettings)
    bindings: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_BINDINGS))

    def binding(self, action: str) -> str:
        return self.bindings.get(action, DEFAULT_BINDINGS[action])


def default_config_dir() -> Path:
    root = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    return root / "opls"


def default_config_path() -> Path:
    return default_config_dir() / "config.toml"


def ensure_config(path: Path | None = None) -> Path:
    """Create a default config file if missing. Returns the path used."""
    config_path = path or default_config_path()
    if not config_path.exists():
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(DEFAULT_CONFIG_TOML, encoding="utf-8")
    return config_path


def load_config(path: Path | None = None) -> AppConfig:
    config_path = ensure_config(path)
    raw: dict[str, Any] = {}
    try:
        with config_path.open("rb") as handle:
            raw = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"Invalid config at {config_path}: {error}") from error

    editor = _parse_editor(raw.get("editor"))
    bindings = _parse_bindings(raw.get("bindings"))
    return AppConfig(path=config_path, editor=editor, bindings=bindings)


def _parse_editor(section: Any) -> EditorSettings:
    base = EditorSettings()
    if not isinstance(section, Mapping):
        return base

    width = section.get("sidebar_width", base.sidebar_width)
    try:
        sidebar_width = max(12, int(width))
    except (TypeError, ValueError):
        sidebar_width = base.sidebar_width

    tab_behavior = str(section.get("tab_behavior", base.tab_behavior)).strip().lower()
    if tab_behavior not in {"indent", "focus"}:
        tab_behavior = base.tab_behavior

    return EditorSettings(
        show_hidden=_as_bool(section.get("show_hidden"), base.show_hidden),
        show_line_numbers=_as_bool(section.get("show_line_numbers"), base.show_line_numbers),
        soft_wrap=_as_bool(section.get("soft_wrap"), base.soft_wrap),
        zen_on_start=_as_bool(section.get("zen_on_start"), base.zen_on_start),
        sidebar_width=sidebar_width,
        tab_behavior=tab_behavior,
    )


def _parse_bindings(section: Any) -> dict[str, str]:
    bindings = dict(DEFAULT_BINDINGS)
    if not isinstance(section, Mapping):
        return bindings

    for action, keys in section.items():
        name = str(action).strip()
        if name not in DEFAULT_BINDINGS:
            continue
        chord = str(keys).strip()
        if chord:
            bindings[name] = chord
    return bindings


def _as_bool(value: Any, fallback: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "on"}:
            return True
        if lowered in {"0", "false", "no", "off"}:
            return False
    return fallback


def with_bindings(config: AppConfig, bindings: Mapping[str, str]) -> AppConfig:
    merged = dict(config.bindings)
    merged.update({k: v for k, v in bindings.items() if k in DEFAULT_BINDINGS and v})
    return replace(config, bindings=merged)
