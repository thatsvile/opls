"""Open buffers tracked independently of widgets."""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Document:
    """One editable buffer (saved file or untitled)."""

    path: Path | None
    text: str = ""
    encoding: str = "utf-8"
    dirty: bool = False
    pane_id: str = ""
    _untitled_n: int = 0

    @property
    def name(self) -> str:
        if self.path is not None:
            return self.path.name
        return f"untitled-{self._untitled_n}" if self._untitled_n else "untitled"

    @property
    def title(self) -> str:
        mark = "• " if self.dirty else ""
        return f"{mark}{self.name}"

    @property
    def display_path(self) -> str:
        if self.path is not None:
            return str(self.path)
        return self.name


@dataclass
class DocumentStore:
    documents: dict[str, Document] = field(default_factory=dict)
    _untitled_seq: itertools.count = field(default_factory=lambda: itertools.count(1))

    def get(self, pane_id: str) -> Document | None:
        return self.documents.get(pane_id)

    def find_by_path(self, path: Path) -> Document | None:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        for doc in self.documents.values():
            if doc.path is None:
                continue
            try:
                if doc.path.resolve() == resolved:
                    return doc
            except OSError:
                if doc.path == path:
                    return doc
        return None

    def create_untitled(self, text: str = "") -> Document:
        n = next(self._untitled_seq)
        pane_id = f"untitled-{n}"
        doc = Document(path=None, text=text, dirty=bool(text), pane_id=pane_id, _untitled_n=n)
        self.documents[pane_id] = doc
        return doc

    def open_path(self, path: Path) -> Document:
        existing = self.find_by_path(path)
        if existing is not None:
            return existing

        text = path.read_text(encoding="utf-8")
        pane_id = _pane_id_for(path)
        doc = Document(path=path, text=text, dirty=False, pane_id=pane_id)
        self.documents[pane_id] = doc
        return doc

    def remove(self, pane_id: str) -> None:
        self.documents.pop(pane_id, None)

    def any_dirty(self) -> bool:
        return any(doc.dirty for doc in self.documents.values())


def _pane_id_for(path: Path) -> str:
    # Stable, CSS-safe id from absolute path.
    raw = str(path.resolve())
    safe = "".join(ch if ch.isalnum() else "_" for ch in raw)
    return f"f_{safe[-80:]}"
