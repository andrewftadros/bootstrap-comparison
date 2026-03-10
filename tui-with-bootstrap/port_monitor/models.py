"""Data models for port monitoring."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PortEntry:
    """A single listening port entry."""

    protocol: str
    address: str
    port: int
    pid: str
    process: str
    state: str
    service: str

    @property
    def display_address(self) -> str:
        """Formatted address for display."""
        if self.address in ("*", "0.0.0.0", "[::]", "::"):
            return "*"
        return self.address

    @property
    def sort_key(self) -> tuple:
        """Key for default sorting by port number."""
        return (self.port, self.protocol, self.address)
