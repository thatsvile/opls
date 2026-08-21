"""Flat single-directory file browser (no nested tree)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rich.text import Text
from textual import events
from textual.binding import Binding
from textual.message import Message
from textual.widgets import OptionList
from textual.widgets.option_list import Option

from opls.palette import browser_styles, clear_palette_cache


@dataclass(frozen=True)
class BrowserEntry:
    path: Path
    is_dir: bool
    is_parent: bool = False


class FileBrowser(OptionList):
    """Shows one directory at a time; enter dirs, open files."""

    BINDINGS = [
        Binding(".", "toggle_hidden", "Hidden", show=False),
    ]

    DEFAULT_CSS = """
    FileBrowser {
        height: 1fr;
        width: 1fr;
        background: transparent;
        padding: 0;
        border: none;
        /* Keep layout stable — no focus/hover border that steals cells. */
        scrollbar-size-vertical: 1;
        scrollbar-size-horizontal: 1;
        scrollbar-background: ansi_bright_black;
        scrollbar-background-hover: ansi_bright_black;
        scrollbar-background-active: ansi_bright_black;
        scrollbar-color: ansi_cyan;
        scrollbar-color-hover: ansi_bright_cyan;
        scrollbar-color-active: ansi_bright_cyan;
        scrollbar-corner-color: transparent;

        &:focus {
            border: none;
            padding: 0;
        }

        &:hover {
            border: none;
            padding: 0;
        }

        &.-textual-compact {
            border: none !important;
            padding: 0;
        }

        & > .option-list--option {
            padding: 0 1;
            color: ansi_default;
            background: transparent;
            text-style: none;
        }

        /* Selected row: reverse so text uses the terminal background for contrast. */
        & > .option-list--option-highlighted {
            color: ansi_default;
            background: ansi_blue;
            text-style: reverse bold;
        }

        &:focus > .option-list--option-highlighted {
            color: ansi_default;
            background: ansi_blue;
            text-style: reverse bold;
        }

        /* Hover is disabled in code; keep style inert if it ever fires. */
        & > .option-list--option-hover {
            color: ansi_default;
            background: transparent;
            text-style: none;
        }
    }
    """

    class Navigated(Message):
        """Posted when the displayed directory changes."""

        def __init__(self, path: Path) -> None:
            super().__init__()
            self.path = path

    class FileOpened(Message):
        """Posted when a file should be opened in the editor."""

        def __init__(self, path: Path) -> None:
            super().__init__()
            self.path = path

    def __init__(
        self,
        path: Path,
        *,
        show_hidden: bool = False,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(id=id, classes=classes, compact=True)
        self.current_path = path.resolve()
        self.show_hidden = show_hidden
        self._entries: list[BrowserEntry] = []
        self._last_styled_highlight: int | None = None

    def on_mount(self) -> None:
        clear_palette_cache()
        self.refresh_listing()

    def _on_mouse_move(self, event: events.MouseMove) -> None:
        # OptionList's default hover tracking is a reactive that repaints the
        # entire list on every cell change — fine for tiny lists, brutal when
        # waving the mouse over a directory. Keyboard + click still highlight.
        return

    def _on_leave(self, event: events.Leave) -> None:
        # Avoid a reactive refresh unless hover was somehow set.
        if self._mouse_hovering_over is not None:
            self._mouse_hovering_over = None

    def action_toggle_hidden(self) -> None:
        """Show or hide dotfiles and directories (names starting with '.')."""
        # Remember selection so we can restore it after refresh.
        selected: Path | None = None
        if self.highlighted is not None and 0 <= self.highlighted < len(self._entries):
            selected = self._entries[self.highlighted].path

        self.show_hidden = not self.show_hidden
        self.refresh_listing()

        if selected is not None:
            for index, entry in enumerate(self._entries):
                if entry.path == selected or (
                    entry.is_parent is False and entry.path.resolve() == selected.resolve()
                ):
                    self.highlighted = index
                    break

        state = "shown" if self.show_hidden else "hidden"
        self.notify(f"Dotfiles {state}")

    def refresh_listing(self) -> None:
        self._entries = self._scan(self.current_path)
        options: list[Option] = []
        for index, entry in enumerate(self._entries):
            options.append(Option(self._prompt(entry), id=f"entry-{index}"))
        self.clear_options()
        self.add_options(options)
        self._last_styled_highlight = None
        if options:
            self.highlighted = 0

    def navigate(self, path: Path) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        if not resolved.is_dir():
            return
        self.current_path = resolved
        self.refresh_listing()
        self.post_message(self.Navigated(self.current_path))

    def go_parent(self) -> None:
        parent = self.current_path.parent
        if parent != self.current_path:
            self.navigate(parent)

    def _scan(self, directory: Path) -> list[BrowserEntry]:
        entries: list[BrowserEntry] = []
        parent = directory.parent
        if parent != directory:
            entries.append(BrowserEntry(path=parent, is_dir=True, is_parent=True))

        try:
            children = list(directory.iterdir())
        except OSError:
            return entries

        dirs: list[Path] = []
        files: list[Path] = []
        for child in children:
            if not self.show_hidden and child.name.startswith("."):
                continue
            try:
                is_dir = child.is_dir()
            except OSError:
                continue
            (dirs if is_dir else files).append(child)

        dirs.sort(key=lambda p: p.name.lower())
        files.sort(key=lambda p: p.name.lower())

        for path in dirs:
            entries.append(BrowserEntry(path=path, is_dir=True))
        for path in files:
            entries.append(BrowserEntry(path=path, is_dir=False))
        return entries

    def _prompt(self, entry: BrowserEntry, *, highlighted: bool = False) -> Text:
        """Build a row label using pywal/ANSI palette colors (never color-emoji)."""
        styles = browser_styles()
        if entry.is_parent:
            label = "↑ .."
            text = Text(label)
            if not highlighted:
                text.stylize(styles["parent"])
            else:
                text.stylize("bold")
            return text

        if entry.is_dir:
            label = f"▸ {entry.path.name}"
            text = Text(label)
            if not highlighted:
                text.stylize(styles["directory"])
            else:
                text.stylize("bold")
            return text

        label = f"  {entry.path.name}"
        text = Text(label)
        if not highlighted:
            text.stylize(styles["file"])
        return text

    def watch_highlighted(self, highlighted: int | None) -> None:
        self._restyle_highlight_change(highlighted)
        super().watch_highlighted(highlighted)

    def _restyle_highlight_change(self, highlighted: int | None) -> None:
        """Only recolor the rows that entered/left the highlight."""
        previous = self._last_styled_highlight
        if previous == highlighted:
            return
        for index in {previous, highlighted}:
            if index is None or not (0 <= index < len(self._entries)):
                continue
            try:
                self.replace_option_prompt_at_index(
                    index,
                    self._prompt(self._entries[index], highlighted=(index == highlighted)),
                )
            except Exception:
                pass
        self._last_styled_highlight = highlighted

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        if event.option_index is None or event.option_index >= len(self._entries):
            return
        entry = self._entries[event.option_index]
        if entry.is_dir:
            self.navigate(entry.path)
        else:
            self.post_message(self.FileOpened(entry.path))
