#!/usr/bin/env python3
"""TUI bookmark manager — keyboard-only, ANSI-native for terminal themes.

Зависимости:
    pip install "textual>=8.2.5"
"""

import json
import webbrowser
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import DataTable, Input, Label, Static

# --- Persistence ---------------------------------------------------------

BOOKMARKS_FILE = Path.home() / ".config" / "bookmarks-tui" / "bookmarks.json"


def load_bookmarks() -> list[dict]:
    if BOOKMARKS_FILE.exists():
        try:
            data = json.loads(BOOKMARKS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return []


def save_bookmarks(items: list[dict]) -> None:
    BOOKMARKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    BOOKMARKS_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# --- Modal: add ----------------------------------------------------------

class AddBookmarkScreen(ModalScreen):
    BINDINGS = [Binding("escape", "cancel", "cancel", show=False)]

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("New bookmark", id="dialog-title")
            yield Label("Name", classes="field-label")
            yield Input(placeholder="My favourite site", id="name")
            yield Label("URL", classes="field-label")
            yield Input(placeholder="https://example.com", id="url")
            yield Label(
                "Tab to switch  ·  Enter to save  ·  Esc to cancel",
                classes="dialog-hint",
            )

    def on_mount(self) -> None:
        self.query_one("#name", Input).focus()

    def action_cancel(self) -> None:
        self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "name":
            self.query_one("#url", Input).focus()
        else:
            self._save()

    def _save(self) -> None:
        name = self.query_one("#name", Input).value.strip()
        url = self.query_one("#url", Input).value.strip()
        if not name or not url:
            self.notify("Both fields are required", severity="warning")
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        self.dismiss({"name": name, "url": url})


# --- Modal: confirm delete ----------------------------------------------

class ConfirmDeleteScreen(ModalScreen):
    BINDINGS = [
        Binding("y", "confirm", "yes", show=False),
        Binding("n", "cancel", "no", show=False),
        Binding("escape", "cancel", "cancel", show=False),
    ]

    def __init__(self, name: str, url: str) -> None:
        super().__init__()
        self._name, self._url = name, url

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("Delete bookmark?", id="dialog-title")
            yield Label(self._name, id="dialog-body")
            yield Label(self._url, classes="dialog-hint")
            yield Label("[ y ] yes      [ n ] no", classes="dialog-hint")

    def action_confirm(self) -> None:
        self.dismiss(True)

    def action_cancel(self) -> None:
        self.dismiss(False)


# --- Main app ------------------------------------------------------------

class BookmarkApp(App):
    TITLE = "Bookmarks"

    # None = наследовать ANSI-настройку из активной темы
    ansi_color = None

    CSS = """
    Screen {
        background: $background;
        color: $foreground;
    }

    /* ── top bar ───────────────────────────────────────────── */
    #topbar {
        height: 3;
        background: $panel;
        padding: 0 2;
        align-vertical: middle;
        border-bottom: solid $panel;
    }
    #app-name {
        width: auto;
        text-style: bold;
        color: $primary;
    }
    #count {
        width: auto;
        padding-left: 2;
        color: $text-muted;
    }

    /* ── search row ────────────────────────────────────────── */
    #search-box {
        display: none;
        height: 3;
        background: $surface;
        padding: 0 2;
        align-vertical: middle;
        border-bottom: solid $panel;
    }
    #search-box.active {
        display: block;
    }
    #search {
        background: $surface;
        border: none;
        color: $foreground;
        height: 3;
    }

    /* ── table ─────────────────────────────────────────────── */
    #table {
        height: 1fr;
        margin: 1 1 0 1;
        background: $background;
    }
    #table > .datatable--header {
        background: $panel;
        color: $primary;
        text-style: bold;
    }
    #table > .datatable--cursor {
        background: $primary;
        color: $background;
        text-style: bold;
    }
    #table > .datatable--even-row {
        background: $surface;
    }
    #table > .datatable--hover {
        background: $boost;
    }

    /* ── status bar ────────────────────────────────────────── */
    #statusbar {
        height: 1;
        background: $panel;
        color: $text-muted;
        padding: 0 2;
        border-top: solid $panel;
    }

    /* ── modals ────────────────────────────────────────────── */
    AddBookmarkScreen, ConfirmDeleteScreen {
        align: center middle;
        background: $background 65%;
    }
    #dialog {
        width: 66;
        height: auto;
        padding: 1 2;
        background: $surface;
        border: round $primary;
    }
    #dialog-title {
        text-style: bold;
        color: $accent;
        padding-bottom: 1;
    }
    #dialog-body {
        color: $foreground;
    }
    .field-label {
        color: $text-muted;
        padding-top: 1;
    }
    .dialog-hint {
        color: $text-muted;
        padding-top: 1;
    }
    #dialog Input {
        background: $background;
        border: round $panel;
        color: $foreground;
    }
    #dialog Input:focus {
        border: round $primary;
    }
    """

    BINDINGS = [
        Binding("a", "add", "add"),
        Binding("d", "delete", "delete"),
        Binding("o", "open", "open"),
        Binding("/", "search", "search"),
        Binding("t", "toggle_theme", "theme"),
        Binding("escape", "back", "back", show=False),
        Binding("g", "goto_top", "top", show=False),
        Binding("G", "goto_bottom", "bottom", show=False),
        Binding("q", "quit", "quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.bookmarks: list[dict] = []
        self._filter: str = ""

    # ── lifecycle ───────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        with Horizontal(id="topbar"):
            yield Label("Bookmarks", id="app-name")
            yield Label("", id="count")
        with Container(id="search-box"):
            yield Input(placeholder="filter…", id="search")
        yield DataTable(id="table", cursor_type="row", zebra_stripes=True)
        yield Static(
            "  [#7aa2f7]a[/] add    [#7aa2f7]d[/] delete    "
            "[#7aa2f7]o[/] open    [#7aa2f7]/[/] search    "
            "[#7aa2f7]t[/] theme    [#7aa2f7]Esc[/] back    "
            "[#7aa2f7]q[/] quit",
            id="statusbar",
            markup=True,
        )

    def on_mount(self) -> None:
        self.theme = "ansi-dark"
        self.bookmarks = load_bookmarks()
        table = self.query_one(DataTable)
        table.add_columns("Name", "URL")
        self._rebuild_table()
        table.focus()
        self._update_count()

    # ── helpers ─────────────────────────────────────────────────

    def _visible(self) -> list[dict]:
        if not self._filter:
            return self.bookmarks
        q = self._filter.lower()
        return [
            b for b in self.bookmarks
            if q in b.get("name", "").lower() or q in b.get("url", "").lower()
        ]

    def _rebuild_table(self) -> None:
        table = self.query_one(DataTable)
        prev = table.cursor_row
        table.clear()
        for b in self._visible():
            table.add_row(b["name"], b["url"])
        if self._visible():
            row = prev if 0 <= prev < len(self._visible()) else 0
            try:
                table.move_cursor(row=row)
            except Exception:
                pass

    def _update_count(self) -> None:
        total, visible = len(self.bookmarks), len(self._visible())
        label = self.query_one("#count", Label)
        if self._filter:
            label.update(f"{visible} / {total} matched")
        elif total == 0:
            label.update("empty — press \\[a] to add your first bookmark")
        else:
            label.update(f"{total} item" + ("s" if total != 1 else ""))

    def _current(self) -> dict | None:
        table = self.query_one(DataTable)
        vis = self._visible()
        if 0 <= table.cursor_row < len(vis):
            return vis[table.cursor_row]
        return None

    # ── actions ─────────────────────────────────────────────────

    def action_add(self) -> None:
        def handle(result: dict | None) -> None:
            if result:
                self.bookmarks.append(result)
                save_bookmarks(self.bookmarks)
                self._rebuild_table()
                self._update_count()

        self.push_screen(AddBookmarkScreen(), handle)

    def action_delete(self) -> None:
        bm = self._current()
        if not bm:
            self.notify("Nothing selected", severity="warning")
            return

        def handle(confirmed: bool | None) -> None:
            if confirmed:
                self.bookmarks.remove(bm)
                save_bookmarks(self.bookmarks)
                self._rebuild_table()
                self._update_count()

        self.push_screen(ConfirmDeleteScreen(bm["name"], bm["url"]), handle)

    def action_open(self) -> None:
        bm = self._current()
        if not bm:
            return
        try:
            webbrowser.open(bm["url"])
            self.notify(f"Opening {bm['url']}", severity="information")
        except Exception as exc:  # noqa: BLE001
            self.notify(f"Failed: {exc}", severity="error")

    def action_search(self) -> None:
        self.query_one("#search-box").add_class("active")
        self.query_one("#search", Input).focus()

    def action_back(self) -> None:
        search = self.query_one("#search", Input)
        if search.has_focus:
            search.value = ""
            self._filter = ""
            self.query_one("#search-box").remove_class("active")
            self._rebuild_table()
            self._update_count()
        self.query_one(DataTable).focus()

    def action_goto_top(self) -> None:
        if self._visible():
            self.query_one(DataTable).move_cursor(row=0)

    def action_goto_bottom(self) -> None:
        if self._visible():
            self.query_one(DataTable).move_cursor(row=len(self._visible()) - 1)

    def action_toggle_theme(self) -> None:
        self.theme = "ansi-light" if self.theme == "ansi-dark" else "ansi-dark"
        self.notify(f"Theme: {self.theme}", severity="information")

    # ── events ──────────────────────────────────────────────────

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search":
            self._filter = event.value
            self._rebuild_table()
            self._update_count()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search":
            self.query_one(DataTable).focus()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        self.action_open()


if __name__ == "__main__":
    BookmarkApp().run()
