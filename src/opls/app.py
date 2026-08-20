"""Textual application: file browser, tabs, editor, zen mode."""

from __future__ import annotations

from pathlib import Path

from textual.app import App, ComposeResult, SystemCommand
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import ContentSwitcher, Footer, Input, Label, Static, TextArea

from opls.config import BINDING_LABELS, AppConfig, load_config
from opls.documents import Document, DocumentStore
from opls.widgets import EditorTab, FileBrowser, TabBar


class PromptScreen(ModalScreen[str | None]):
    """Single-line prompt (find, goto, save-as)."""

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=False),
    ]

    def __init__(self, title: str, placeholder: str = "", initial: str = "") -> None:
        super().__init__()
        self._title = title
        self._placeholder = placeholder
        self._initial = initial

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt"):
            yield Label(self._title, id="prompt-title")
            yield Input(value=self._initial, placeholder=self._placeholder, id="prompt-input")

    def on_mount(self) -> None:
        self.query_one("#prompt-input", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value)

    def action_cancel(self) -> None:
        self.dismiss(None)


class ConfirmScreen(ModalScreen[bool]):
    BINDINGS = [
        Binding("y", "yes", "Yes", show=False),
        Binding("n", "no", "No", show=False),
        Binding("escape", "no", "No", show=False),
    ]

    def __init__(self, message: str) -> None:
        super().__init__()
        self._message = message

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt"):
            yield Label(self._message, id="prompt-title")
            yield Static("y = yes · n / esc = no", id="prompt-hint")

    def action_yes(self) -> None:
        self.dismiss(True)

    def action_no(self) -> None:
        self.dismiss(False)


class OplsApp(App[None]):
    """Minimal tabbed editor."""

    TITLE = "opls"
    # Prefer terminal / pywal 16-color palette — no theme picker.
    ansi_color = True
    ENABLE_COMMAND_PALETTE = False

    CSS = """
    Screen {
        background: transparent;
    }

    #body {
        height: 1fr;
        scrollbar-size-vertical: 1;
        scrollbar-size-horizontal: 1;
        scrollbar-background: ansi_bright_black;
        scrollbar-background-hover: ansi_bright_black;
        scrollbar-background-active: ansi_bright_black;
        scrollbar-color: ansi_cyan;
        scrollbar-color-hover: ansi_bright_cyan;
        scrollbar-color-active: ansi_bright_cyan;
        scrollbar-corner-color: transparent;
    }

    #sidebar-pane {
        width: 28;
        border-right: solid ansi_bright_black;
        background: transparent;
        scrollbar-size-vertical: 1;
        scrollbar-color: ansi_cyan;
        scrollbar-background: ansi_bright_black;
    }

    .zen #sidebar-pane {
        display: none;
        width: 0;
    }

    #browser-path {
        height: 1;
        padding: 0 1;
        color: ansi_cyan;
        text-style: bold;
        overflow: hidden hidden;
        background: transparent;
    }

    #sidebar {
        height: 1fr;
        border: none;
        padding: 0;
    }

    #sidebar:focus {
        border: none;
        padding: 0;
    }

    #sidebar:hover {
        border: none;
        padding: 0;
    }

    #main {
        width: 1fr;
        scrollbar-size-vertical: 1;
        scrollbar-color: ansi_cyan;
        scrollbar-background: ansi_bright_black;
    }

    #editors {
        height: 1fr;
    }

    TextArea {
        height: 1fr;
        border: none;
        background: transparent;
        color: ansi_default;
        scrollbar-size-vertical: 1;
        scrollbar-size-horizontal: 1;
        scrollbar-background: ansi_bright_black;
        scrollbar-background-hover: ansi_bright_black;
        scrollbar-background-active: ansi_bright_black;
        scrollbar-color: ansi_cyan;
        scrollbar-color-hover: ansi_bright_cyan;
        scrollbar-color-active: ansi_bright_cyan;
        scrollbar-corner-color: transparent;
    }

    TextArea:focus {
        border: none;
    }

    /*
     * Cursor / selection must track the terminal palette (pywal), not fixed
     * ANSI names that often match foreground. Reverse swaps the cell's real
     * fg/bg. No cursor-line wash — it competed with the caret.
     */
    TextArea .text-area--cursor-line {
        background: transparent;
    }

    TextArea .text-area--cursor-gutter {
        color: ansi_default;
        background: transparent;
        text-style: bold;
    }

    TextArea .text-area--cursor {
        color: ansi_default;
        background: transparent;
        text-style: reverse bold;
    }

    TextArea:ansi .text-area--cursor {
        color: ansi_default;
        background: transparent;
        text-style: reverse bold;
    }

    TextArea .text-area--selection {
        color: ansi_default;
        background: transparent;
        text-style: reverse;
    }

    TextArea:ansi .text-area--selection {
        color: ansi_default;
        background: transparent;
        text-style: reverse;
    }

    #status {
        height: 1;
        dock: bottom;
        padding: 0 1;
        color: ansi_bright_black;
        background: transparent;
    }

    #prompt {
        width: 60;
        max-width: 90%;
        height: auto;
        padding: 1 2;
        border: solid ansi_blue;
        background: ansi_black;
    }

    #prompt-title {
        text-style: bold;
        color: ansi_default;
        margin-bottom: 1;
    }

    #prompt-hint {
        color: ansi_bright_black;
        margin-top: 1;
    }

    /* Force footer hotkeys onto the terminal/pywal ANSI palette */
    Footer {
        background: transparent;
        color: ansi_default;
        dock: bottom;
        height: 1;
    }

    FooterKey {
        background: transparent;
        color: ansi_default;
    }

    FooterKey .footer-key--key {
        color: ansi_cyan;
        background: transparent;
        text-style: bold;
        padding: 0 1;
    }

    FooterKey .footer-key--description {
        color: ansi_default;
        background: transparent;
        padding: 0 1 0 0;
    }

    FooterKey:hover {
        background: ansi_bright_black;
        color: ansi_bright_white;
    }

    FooterKey:hover .footer-key--key {
        color: ansi_bright_cyan;
        background: transparent;
    }

    FooterKey:hover .footer-key--description {
        color: ansi_bright_white;
        background: transparent;
    }

    FooterLabel {
        color: ansi_bright_black;
        background: transparent;
    }
    """

    def __init__(
        self,
        *,
        root: Path,
        files: list[Path] | None = None,
        config: AppConfig | None = None,
        open_untitled: bool = False,
    ) -> None:
        super().__init__()
        self.config = config or load_config()
        self.root = root.resolve()
        self.initial_files = list(files or [])
        self.open_untitled = open_untitled
        self.store = DocumentStore()
        self.zen = False
        self._bindings_installed = False
        self._active_pane: str | None = None

    def compose(self) -> ComposeResult:
        width = self.config.editor.sidebar_width
        with Horizontal(id="body"):
            with Vertical(id="sidebar-pane"):
                yield Static(str(self.root), id="browser-path")
                browser = FileBrowser(
                    self.root,
                    show_hidden=self.config.editor.show_hidden,
                    id="sidebar",
                )
                yield browser
            with Vertical(id="main"):
                yield TabBar(id="tab-bar")
                yield ContentSwitcher(id="editors")
                yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        pane = self.query_one("#sidebar-pane")
        pane.styles.width = self.config.editor.sidebar_width
        self._install_bindings()
        if self.config.editor.zen_on_start:
            self.action_zen()

        opened = False
        for path in self.initial_files:
            if path.exists() and path.is_file():
                self.open_file(path)
                opened = True
            elif not path.exists():
                self.open_new(path=path)
                opened = True

        if not opened and self.open_untitled:
            self.open_new()
            opened = True

        if opened:
            self._focus_active_editor()
        else:
            self._browser().focus()
        self._refresh_status()

    def _install_bindings(self) -> None:
        if self._bindings_installed:
            return
        for action, keys in self.config.bindings.items():
            label = BINDING_LABELS.get(action, action)
            self._bindings.bind(keys, action, description=label, show=True, priority=True)
        self.refresh_bindings()
        self._bindings_installed = True

    def get_system_commands(self, screen: Screen) -> list[SystemCommand]:
        return []

    def get_theme_variable_defaults(self) -> dict[str, str]:
        # Keep Footer / chrome / scrollbars on the terminal (pywal) 16-color set.
        return {
            "footer-background": "transparent",
            "footer-key-foreground": "ansi_cyan",
            "footer-key-background": "transparent",
            "footer-description-foreground": "ansi_default",
            "footer-description-background": "transparent",
            "footer-item-background": "transparent",
            "foreground": "ansi_default",
            "background": "transparent",
            "surface": "transparent",
            "panel": "transparent",
            "boost": "ansi_bright_black",
            "primary": "ansi_cyan",
            "secondary": "ansi_blue",
            "accent": "ansi_cyan",
            "warning": "ansi_yellow",
            "error": "ansi_red",
            "success": "ansi_green",
            "scrollbar": "ansi_cyan",
            "scrollbar-hover": "ansi_bright_cyan",
            "scrollbar-active": "ansi_bright_cyan",
            "scrollbar-background": "ansi_bright_black",
            "scrollbar-background-hover": "ansi_bright_black",
            "scrollbar-background-active": "ansi_bright_black",
            "scrollbar-corner-color": "transparent",
            "border": "ansi_bright_black",
            "border-blurred": "ansi_bright_black",
        }

    # --- helpers ----------------------------------------------------------------

    def _tab_bar(self) -> TabBar:
        return self.query_one("#tab-bar", TabBar)

    def _editors(self) -> ContentSwitcher:
        return self.query_one("#editors", ContentSwitcher)

    def _browser(self) -> FileBrowser:
        return self.query_one("#sidebar", FileBrowser)

    def _active_doc(self) -> Document | None:
        if not self._active_pane:
            return None
        return self.store.get(self._active_pane)

    def _editor_for(self, pane_id: str) -> TextArea | None:
        try:
            return self.query_one(f"#editor-{pane_id}", TextArea)
        except Exception:
            return None

    def _make_editor(self, doc: Document) -> TextArea:
        return TextArea.code_editor(
            doc.text,
            language=None,
            soft_wrap=self.config.editor.soft_wrap,
            tab_behavior=self.config.editor.tab_behavior,
            show_line_numbers=self.config.editor.show_line_numbers,
            theme="css",
            id=f"editor-{doc.pane_id}",
            highlight_cursor_line=False,
        )

    def _activate(self, pane_id: str) -> None:
        if pane_id not in self.store.documents:
            return
        self._active_pane = pane_id
        self._editors().current = f"editor-{pane_id}"
        self._tab_bar().set_active(pane_id)
        self._focus_active_editor()
        self._refresh_status()

    def open_new(self, path: Path | None = None, text: str = "") -> None:
        if path is not None:
            existing = self.store.find_by_path(path)
            if existing is not None:
                self._activate(existing.pane_id)
                return
            doc = Document(path=path, text=text, dirty=True, pane_id=_new_path_pane_id(path))
            while doc.pane_id in self.store.documents:
                doc.pane_id = doc.pane_id + "_n"
            self.store.documents[doc.pane_id] = doc
        else:
            doc = self.store.create_untitled(text=text)

        self._mount_doc(doc)

    def open_file(self, path: Path) -> None:
        path = path.expanduser()
        existing = self.store.find_by_path(path)
        if existing is not None:
            self._activate(existing.pane_id)
            return

        try:
            doc = self.store.open_path(path)
        except OSError as error:
            self.notify(f"Cannot open: {error}", severity="error")
            return
        except UnicodeDecodeError:
            self.notify("File is not valid UTF-8", severity="error")
            return

        self._mount_doc(doc)

    def _mount_doc(self, doc: Document) -> None:
        editors = self._editors()
        editor = self._make_editor(doc)
        editors.mount(editor)
        self._tab_bar().add_tab(doc.pane_id, doc.title, active=True)
        self._activate(doc.pane_id)

    def _relabel_tab(self, doc: Document) -> None:
        self._tab_bar().set_title(doc.pane_id, doc.title)

    def _focus_active_editor(self) -> None:
        doc = self._active_doc()
        if doc is None:
            return
        editor = self._editor_for(doc.pane_id)
        if editor is not None:
            editor.focus()

    def _sync_doc_from_editor(self, doc: Document) -> None:
        editor = self._editor_for(doc.pane_id)
        if editor is None:
            return
        text = editor.text
        if text != doc.text:
            doc.text = text
            if not doc.dirty:
                doc.dirty = True
                self._relabel_tab(doc)

    def _refresh_status(self) -> None:
        status = self.query_one("#status", Static)
        doc = self._active_doc()
        if doc is None:
            status.update("")
            return
        editor = self._editor_for(doc.pane_id)
        loc = ""
        if editor is not None:
            row, col = editor.cursor_location
            loc = f"{row + 1}:{col + 1}"
        zen = " · zen" if self.zen else ""
        dirty = " · modified" if doc.dirty else ""
        status.update(f"{doc.display_path}{dirty} · {loc}{zen}")

    def _close_pane(self, pane_id: str) -> None:
        doc = self.store.get(pane_id)
        if doc is None:
            return
        self._sync_doc_from_editor(doc)

        def _do_close() -> None:
            self.store.remove(pane_id)
            self._tab_bar().remove_tab(pane_id)
            editor = self._editor_for(pane_id)
            if editor is not None:
                editor.remove()
            remaining = self._tab_bar().pane_ids()
            if not remaining:
                self._active_pane = None
                self._browser().focus()
                self._refresh_status()
            else:
                next_id = remaining[-1]
                if self._active_pane == pane_id:
                    self._activate(next_id)
                else:
                    self._refresh_status()

        if doc.dirty:

            def _confirm(ok: bool | None) -> None:
                if ok:
                    _do_close()

            self.push_screen(ConfirmScreen(f"Discard changes to {doc.name}?"), _confirm)
        else:
            _do_close()

    # --- events -----------------------------------------------------------------

    def on_file_browser_file_opened(self, event: FileBrowser.FileOpened) -> None:
        self.open_file(event.path)

    def on_file_browser_navigated(self, event: FileBrowser.Navigated) -> None:
        self.query_one("#browser-path", Static).update(str(event.path))

    def on_editor_tab_activated(self, event: EditorTab.Activated) -> None:
        self._activate(event.pane_id)

    def on_editor_tab_closed(self, event: EditorTab.Closed) -> None:
        self._close_pane(event.pane_id)

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        editor_id = event.text_area.id or ""
        if not editor_id.startswith("editor-"):
            return
        pane_id = editor_id.removeprefix("editor-")
        doc = self.store.get(pane_id)
        if doc is None:
            return
        text = event.text_area.text
        if text != doc.text:
            doc.text = text
            if not doc.dirty:
                doc.dirty = True
                self._relabel_tab(doc)
        self._refresh_status()

    def on_text_area_selection_changed(self, event: TextArea.SelectionChanged) -> None:
        self._refresh_status()

    # --- actions ----------------------------------------------------------------

    def action_save(self) -> None:
        doc = self._active_doc()
        if doc is None:
            return
        self._sync_doc_from_editor(doc)
        if doc.path is None:
            self.action_save_as()
            return
        self._write_doc(doc)

    def action_save_as(self) -> None:
        doc = self._active_doc()
        if doc is None:
            return
        self._sync_doc_from_editor(doc)
        browser = self._browser()
        initial = str(doc.path) if doc.path else str(browser.current_path / "untitled.txt")

        def _done(result: str | None) -> None:
            if not result:
                return
            path = Path(result).expanduser()
            doc.path = path
            self._write_doc(doc)
            self._relabel_tab(doc)
            self._refresh_status()

        self.push_screen(PromptScreen("Save as", placeholder="path", initial=initial), _done)

    def _write_doc(self, doc: Document) -> None:
        if doc.path is None:
            return
        try:
            doc.path.parent.mkdir(parents=True, exist_ok=True)
            doc.path.write_text(doc.text, encoding=doc.encoding)
        except OSError as error:
            self.notify(f"Save failed: {error}", severity="error")
            return
        doc.dirty = False
        self._relabel_tab(doc)
        self.notify(f"Saved {doc.path.name}")
        self._refresh_status()

    def action_new_file(self) -> None:
        self.open_new()

    def action_close_tab(self) -> None:
        if self._active_pane:
            self._close_pane(self._active_pane)

    def action_next_tab(self) -> None:
        self._cycle_tab(1)

    def action_prev_tab(self) -> None:
        self._cycle_tab(-1)

    def _cycle_tab(self, delta: int) -> None:
        ids = self._tab_bar().pane_ids()
        if not ids:
            return
        active = self._active_pane or ids[0]
        try:
            index = ids.index(active)
        except ValueError:
            index = 0
        self._activate(ids[(index + delta) % len(ids)])

    def action_zen(self) -> None:
        self.zen = not self.zen
        self.set_class(self.zen, "zen")
        self._refresh_status()
        self._focus_active_editor()

    def action_toggle_sidebar(self) -> None:
        self.action_zen()

    def action_focus_tree(self) -> None:
        if self.zen:
            self.action_zen()
        self._browser().focus()

    def action_focus_editor(self) -> None:
        self._focus_active_editor()

    def action_find(self) -> None:
        doc = self._active_doc()
        if doc is None:
            return
        editor = self._editor_for(doc.pane_id)
        if editor is None:
            return

        def _done(query: str | None) -> None:
            if not query:
                return
            text = editor.text
            start = editor.cursor_location
            lines = text.splitlines(keepends=True)
            offset = sum(len(lines[i]) for i in range(start[0])) + start[1]
            found = text.find(query, offset + 1)
            if found < 0:
                found = text.find(query)
            if found < 0:
                self.notify("Not found", severity="warning")
                return
            row, col = _offset_to_location(text, found)
            from textual.widgets.text_area import Selection

            editor.selection = Selection((row, col), (row, col + len(query)))
            editor.focus()
            self._refresh_status()

        self.push_screen(PromptScreen("Find", placeholder="text"), _done)

    def action_goto_line(self) -> None:
        doc = self._active_doc()
        if doc is None:
            return
        editor = self._editor_for(doc.pane_id)
        if editor is None:
            return

        def _done(value: str | None) -> None:
            if not value:
                return
            try:
                line = int(value.strip())
            except ValueError:
                self.notify("Enter a line number", severity="error")
                return
            editor.move_cursor((max(0, line - 1), 0))
            editor.focus()
            self._refresh_status()

        self.push_screen(PromptScreen("Go to line", placeholder="line number"), _done)

    def action_help(self) -> None:
        lines = ["Bindings (from config):"]
        for action, keys in self.config.bindings.items():
            label = BINDING_LABELS.get(action, action)
            lines.append(f"  {label}: {keys}")
        lines.append(f"\nConfig: {self.config.path}")
        self.notify("\n".join(lines), timeout=8)

    def action_quit(self) -> None:
        for doc in list(self.store.documents.values()):
            self._sync_doc_from_editor(doc)

        if not self.store.any_dirty():
            self.exit()
            return

        def _confirm(ok: bool | None) -> None:
            if ok:
                self.exit()

        self.push_screen(ConfirmScreen("Quit without saving modified buffers?"), _confirm)


def _new_path_pane_id(path: Path) -> str:
    raw = str(path.expanduser())
    safe = "".join(ch if ch.isalnum() else "_" for ch in raw)
    return f"n_{safe[-80:]}"


def _offset_to_location(text: str, offset: int) -> tuple[int, int]:
    row = 0
    col = 0
    for index, ch in enumerate(text):
        if index == offset:
            return row, col
        if ch == "\n":
            row += 1
            col = 0
        else:
            col += 1
    return row, col
