"""Port Monitor TUI application — extended with search."""

import socket
from datetime import datetime

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import DataTable, Footer, Header, Input, Static

from port_monitor.collector import collect_ports, is_root
from port_monitor.models import PortEntry


class StatusBar(Static):
    """Bottom status bar showing port count and refresh info."""
    pass


class PortMonitorApp(App):
    """Real-time port monitoring TUI."""

    TITLE = "Port Monitor"

    CSS = """
    Screen {
        layout: vertical;
    }

    #status-bar {
        dock: bottom;
        height: 1;
        background: $primary-background;
        color: $text-muted;
        padding: 0 1;
    }

    #info-bar {
        height: 3;
        padding: 0 1;
        background: $boost;
    }

    #hostname {
        width: 1fr;
        padding: 1 1;
    }

    #privilege-warn {
        width: auto;
        padding: 1 1;
        color: $warning;
    }

    #search {
        height: 3;
        padding: 0 1;
    }

    DataTable {
        height: 1fr;
    }

    DataTable > .datatable--cursor {
        background: $accent 30%;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
        Binding("t", "toggle_proto", "TCP/UDP"),
        Binding("f", "toggle_filter", "Filter *"),
        Binding("slash", "focus_search", "Search"),
    ]

    show_tcp: bool = True
    show_udp: bool = True
    hide_wildcard: bool = False
    search_term: str = ""
    _refresh_timer = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="info-bar"):
            yield Static(f" {socket.gethostname()}", id="hostname")
            if not is_root():
                yield Static(
                    "  Not root — PID/process hidden. Run with sudo.",
                    id="privilege-warn",
                )
        yield Input(placeholder="Search ports, processes, addresses... (/)", id="search")
        yield DataTable(id="port-table")
        yield StatusBar(id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#port-table", DataTable)
        table.add_columns(
            "Proto", "Address", "Port", "PID", "Process", "State", "Service"
        )
        table.cursor_type = "row"
        table.zebra_stripes = True
        self._load_data()
        self._refresh_timer = self.set_interval(2.0, self._load_data)

    def on_input_changed(self, event: Input.Changed) -> None:
        """React to search input changes."""
        self.search_term = event.value.lower()
        self._load_data()

    def _matches_search(self, entry: PortEntry) -> bool:
        """Check if a port entry matches the current search term."""
        if not self.search_term:
            return True
        searchable = (
            entry.protocol,
            entry.display_address,
            str(entry.port),
            entry.pid,
            entry.process,
            entry.state,
            entry.service,
        )
        return any(self.search_term in field.lower() for field in searchable)

    def _load_data(self) -> None:
        """Fetch ports from collector and populate the table."""
        table = self.query_one("#port-table", DataTable)
        table.clear()

        entries = collect_ports(tcp=self.show_tcp, udp=self.show_udp)

        if self.hide_wildcard:
            entries = [e for e in entries if e.display_address != "*"]

        # Apply search filter using the model's fields
        entries = [e for e in entries if self._matches_search(e)]

        for entry in entries:
            table.add_row(
                entry.protocol,
                entry.display_address,
                str(entry.port),
                entry.pid,
                entry.process,
                entry.state,
                entry.service,
            )

        # Update status bar
        now = datetime.now().strftime("%H:%M:%S")
        proto = []
        if self.show_tcp:
            proto.append("TCP")
        if self.show_udp:
            proto.append("UDP")
        filter_text = " | hiding *" if self.hide_wildcard else ""
        search_text = f' | search: "{self.search_term}"' if self.search_term else ""
        status = self.query_one("#status-bar", StatusBar)
        status.update(
            f" {len(entries)} ports | {'+'.join(proto)}"
            f"{filter_text}{search_text} | refreshed {now} | auto-refresh 2s"
        )

    def action_refresh(self) -> None:
        self._load_data()

    def action_toggle_proto(self) -> None:
        """Cycle through: TCP+UDP → TCP only → UDP only → TCP+UDP."""
        if self.show_tcp and self.show_udp:
            self.show_udp = False
        elif self.show_tcp:
            self.show_tcp = False
            self.show_udp = True
        else:
            self.show_tcp = True
        self._load_data()

    def action_toggle_filter(self) -> None:
        """Toggle hiding wildcard (*) addresses."""
        self.hide_wildcard = not self.hide_wildcard
        self._load_data()

    def action_focus_search(self) -> None:
        """Focus the search input."""
        self.query_one("#search", Input).focus()


if __name__ == "__main__":
    PortMonitorApp().run()
