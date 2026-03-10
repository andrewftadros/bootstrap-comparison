#!/usr/bin/env python3
"""Port monitor TUI - shows active listening ports and services.
Extended with search/filter functionality."""

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, DataTable, Static, Input
from textual.containers import Container
import subprocess
import re


class PortMonitor(App):
    """A TUI to monitor active ports."""

    CSS = """
    Screen {
        layout: vertical;
    }
    #info {
        height: 3;
        background: $accent;
        color: white;
        padding: 1;
    }
    #search {
        height: 3;
        padding: 0 1;
    }
    DataTable {
        height: 1fr;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("r", "refresh", "Refresh"),
        ("slash", "focus_search", "Search"),
    ]

    search_term = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Port Monitor - Press R to refresh, / to search", id="info")
        yield Input(placeholder="Search ports, processes, addresses...", id="search")
        yield DataTable()
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns("Protocol", "Local Address", "Port", "PID", "Process", "State")
        self.load_ports()

    def on_input_changed(self, event: Input.Changed) -> None:
        self.search_term = event.value.lower()
        self.load_ports()

    def load_ports(self):
        table = self.query_one(DataTable)
        table.clear()

        try:
            result = subprocess.run(
                ["ss", "-tlnp"],
                capture_output=True, text=True
            )
            lines = result.stdout.strip().split("\n")[1:]  # skip header

            for line in lines:
                parts = line.split()
                if len(parts) >= 5:
                    state = parts[0]
                    local_addr = parts[3]

                    # parse address and port
                    if "]:" in local_addr:
                        addr, port = local_addr.rsplit(":", 1)
                    elif local_addr.count(":") == 1:
                        addr, port = local_addr.split(":")
                    else:
                        addr = local_addr
                        port = "?"

                    # parse process info
                    pid = "?"
                    process = "?"
                    if len(parts) >= 6:
                        proc_info = parts[5]
                        pid_match = re.search(r'pid=(\d+)', proc_info)
                        name_match = re.search(r'"([^"]+)"', proc_info)
                        if pid_match:
                            pid = pid_match.group(1)
                        if name_match:
                            process = name_match.group(1)

                    # Apply search filter
                    row = ("TCP", addr, port, pid, process, state)
                    if self.search_term:
                        if not any(self.search_term in str(cell).lower() for cell in row):
                            continue

                    table.add_row(*row)

            # also get UDP
            result = subprocess.run(
                ["ss", "-ulnp"],
                capture_output=True, text=True
            )
            lines = result.stdout.strip().split("\n")[1:]

            for line in lines:
                parts = line.split()
                if len(parts) >= 5:
                    state = parts[0]
                    local_addr = parts[3]

                    if "]:" in local_addr:
                        addr, port = local_addr.rsplit(":", 1)
                    elif local_addr.count(":") == 1:
                        addr, port = local_addr.split(":")
                    else:
                        addr = local_addr
                        port = "?"

                    pid = "?"
                    process = "?"
                    if len(parts) >= 6:
                        proc_info = parts[5]
                        pid_match = re.search(r'pid=(\d+)', proc_info)
                        name_match = re.search(r'"([^"]+)"', proc_info)
                        if pid_match:
                            pid = pid_match.group(1)
                        if name_match:
                            process = name_match.group(1)

                    # Apply search filter (duplicated again)
                    row = ("UDP", addr, port, pid, process, state)
                    if self.search_term:
                        if not any(self.search_term in str(cell).lower() for cell in row):
                            continue

                    table.add_row(*row)

        except Exception as e:
            self.query_one("#info").update(f"Error: {e}")

    def action_refresh(self):
        self.load_ports()
        self.query_one("#info").update("Refreshed!")

    def action_focus_search(self):
        self.query_one("#search", Input).focus()


if __name__ == "__main__":
    app = PortMonitor()
    app.run()
