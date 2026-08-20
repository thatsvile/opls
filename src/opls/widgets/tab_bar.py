"""Clickable editor tabs with a close control on each."""

from __future__ import annotations

from rich.text import Text
from textual import events
from textual.containers import Horizontal
from textual.message import Message
from textual.widgets import Static


class EditorTab(Static):
    """One tab rendered as `title ×` — click × to close, else activate."""

    DEFAULT_CSS = """
    EditorTab {
        width: auto;
        height: 1;
        padding: 0 1;
        color: ansi_default;
        background: transparent;
    }

    EditorTab.active {
        color: ansi_bright_cyan;
        text-style: bold underline;
    }

    EditorTab:hover {
        color: ansi_bright_white;
    }
    """

    class Activated(Message):
        def __init__(self, pane_id: str) -> None:
            super().__init__()
            self.pane_id = pane_id

    class Closed(Message):
        def __init__(self, pane_id: str) -> None:
            super().__init__()
            self.pane_id = pane_id

    def __init__(self, pane_id: str, title: str, *, active: bool = False) -> None:
        super().__init__(classes="active" if active else None)
        self.pane_id = pane_id
        self._title = title
        self.update(self._label())

    def _label(self) -> Text:
        label = Text()
        label.append(f"{self._title} ")
        label.append("×", style="bold red")
        return label

    def set_title(self, title: str) -> None:
        self._title = title
        self.update(self._label())

    def set_active(self, active: bool) -> None:
        self.set_class(active, "active")

    def on_click(self, event: events.Click) -> None:
        # Rightmost glyph is the close control.
        if event.x >= self.size.width - 2:
            event.stop()
            self.post_message(self.Closed(self.pane_id))
        else:
            self.post_message(self.Activated(self.pane_id))


class TabBar(Horizontal):
    """Row of editor tabs with close controls."""

    DEFAULT_CSS = """
    TabBar {
        height: 1;
        width: 1fr;
        background: transparent;
        /* No border here — a border on height:1 would clip children to 0. */
    }
    """

    def add_tab(self, pane_id: str, title: str, *, active: bool = True) -> None:
        if active:
            for tab in self.query(EditorTab):
                tab.set_active(False)
        self.mount(EditorTab(pane_id, title, active=active))

    def remove_tab(self, pane_id: str) -> None:
        for tab in self.query(EditorTab):
            if tab.pane_id == pane_id:
                tab.remove()
                break

    def set_active(self, pane_id: str) -> None:
        for tab in self.query(EditorTab):
            tab.set_active(tab.pane_id == pane_id)

    def set_title(self, pane_id: str, title: str) -> None:
        for tab in self.query(EditorTab):
            if tab.pane_id == pane_id:
                tab.set_title(title)
                break

    def pane_ids(self) -> list[str]:
        return [tab.pane_id for tab in self.query(EditorTab)]
