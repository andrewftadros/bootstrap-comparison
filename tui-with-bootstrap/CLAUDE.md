# Port Monitor TUI

A real-time terminal UI that monitors active network ports, services, and processes on the local system. Built with Python 3 and Textual.

## Quick Reference
- **Stack**: Python 3.13, Textual 6.5, ss (iproute2)
- **Architecture**: Modular — data collection, parsing, and UI are separated
- **Entry point**: `python3 -m port_monitor` or `python3 port_monitor/app.py`

## Build & Run
- `python3 -m port_monitor` — Launch the TUI
- `sudo python3 -m port_monitor` — Launch with full PID/process visibility (recommended)

## Code Patterns
- **Data layer**: `port_monitor/collector.py` — subprocess calls to `ss`, returns structured dataclasses
- **UI layer**: `port_monitor/app.py` — Textual app, consumes data from collector
- **Models**: `port_monitor/models.py` — dataclasses for PortEntry, no raw dicts in UI code
- **Parsing**: All `ss` output parsing in `collector.py` — UI never touches raw strings
- **Refresh**: Use Textual's `set_interval()` for auto-refresh, not manual loops
- **Sorting**: DataTable should support column-click sorting

## Anti-Patterns (Do NOT)
- Do NOT parse `ss` output in the UI layer — always go through the collector
- Do NOT use `subprocess.run()` in the main thread without timeout
- Do NOT duplicate parsing logic for TCP/UDP — use a single parser with protocol param
- Do NOT hardcode terminal colors — use Textual's CSS theming
- Do NOT ignore permission errors — show a clear indicator when running without sudo

## UI Requirements
- Header with app title and system info (hostname, uptime)
- DataTable with columns: Protocol, Address, Port, PID, Process, State, Service Name
- Auto-refresh every 2 seconds with visual indicator
- Footer with keybindings (q=quit, r=refresh, f=filter, s=sort, t=toggle TCP/UDP)
- Status bar showing total port count and last refresh timestamp
- Color coding: green=LISTEN, yellow=ESTABLISHED, red=CLOSE_WAIT
