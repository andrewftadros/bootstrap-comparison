"""Data collection layer — parses `ss` output into PortEntry models."""

import re
import socket
import subprocess
from port_monitor.models import PortEntry


def _resolve_service(port: int, protocol: str) -> str:
    """Resolve port number to service name via /etc/services."""
    try:
        return socket.getservbyport(port, protocol.lower())
    except OSError:
        return ""


def _parse_ss_output(output: str, protocol: str) -> list[PortEntry]:
    """Parse ss output lines into PortEntry objects.

    Works for both TCP (-t) and UDP (-u) output formats.
    """
    entries = []
    lines = output.strip().split("\n")[1:]  # skip header

    for line in lines:
        parts = line.split()
        if len(parts) < 5:
            continue

        state = parts[0]
        local_addr = parts[3]

        # Parse address:port — handles IPv4, IPv6, and bracket notation
        if "]:" in local_addr:
            addr, port_str = local_addr.rsplit(":", 1)
            addr = addr.strip("[]")
        elif local_addr.startswith("["):
            addr = local_addr.strip("[]")
            port_str = "0"
        elif local_addr.count(":") == 1:
            addr, port_str = local_addr.split(":")
        else:
            addr = local_addr
            port_str = "0"

        try:
            port_num = int(port_str)
        except ValueError:
            port_num = 0

        # Parse process info from the users: column
        pid = "-"
        process = "-"
        proc_col = " ".join(parts[5:]) if len(parts) > 5 else ""
        if proc_col:
            pid_match = re.search(r"pid=(\d+)", proc_col)
            name_match = re.search(r'"([^"]+)"', proc_col)
            if pid_match:
                pid = pid_match.group(1)
            if name_match:
                process = name_match.group(1)

        service = _resolve_service(port_num, protocol)

        entries.append(
            PortEntry(
                protocol=protocol.upper(),
                address=addr,
                port=port_num,
                pid=pid,
                process=process,
                state=state,
                service=service or f"port-{port_num}",
            )
        )

    return entries


def collect_ports(tcp: bool = True, udp: bool = True) -> list[PortEntry]:
    """Collect all listening ports from the system.

    Args:
        tcp: Include TCP ports.
        udp: Include UDP ports.

    Returns:
        Sorted list of PortEntry objects.
    """
    entries: list[PortEntry] = []

    if tcp:
        try:
            result = subprocess.run(
                ["ss", "-tlnp"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            entries.extend(_parse_ss_output(result.stdout, "tcp"))
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

    if udp:
        try:
            result = subprocess.run(
                ["ss", "-ulnp"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            entries.extend(_parse_ss_output(result.stdout, "udp"))
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

    return sorted(entries, key=lambda e: e.sort_key)


def is_root() -> bool:
    """Check if running with elevated privileges."""
    import os
    return os.geteuid() == 0
