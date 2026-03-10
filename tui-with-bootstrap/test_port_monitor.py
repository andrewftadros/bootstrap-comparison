#!/usr/bin/env python3
"""Unit tests for port_monitor/ package (With-Bootstrap / Modular version).

Testability Assessment:
    The modular design separates concerns cleanly:
      - models.py:     Pure data classes with properties — fully testable, zero mocking.
      - collector.py:  Parsing logic is a standalone function (_parse_ss_output).
                       Only collect_ports() needs subprocess mocking.
      - app.py:        UI layer — requires Textual context, but ALL business logic
                       lives outside it, so there is little need to test it directly.

    Key advantage: _parse_ss_output() accepts a raw string and returns dataclass
    instances. This is the core business logic and is 100% testable without any
    mocking whatsoever.
"""

import unittest
from unittest.mock import patch, MagicMock

# Direct imports — the modular structure makes this clean and straightforward.
from port_monitor.models import PortEntry
from port_monitor.collector import _parse_ss_output, _resolve_service, collect_ports, is_root


# ===========================================================================
# Sample `ss` outputs for realistic testing
# ===========================================================================

SAMPLE_TCP_OUTPUT = """\
State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process
LISTEN  0       4096    0.0.0.0:22          0.0.0.0:*          users:(("sshd",pid=1234,fd=3))
LISTEN  0       128     127.0.0.1:3306      0.0.0.0:*          users:(("mysqld",pid=5678,fd=21))
LISTEN  0       4096    [::]:80             [::]:*             users:(("nginx",pid=9999,fd=6))
LISTEN  0       511     0.0.0.0:443         0.0.0.0:*          users:(("nginx",pid=9999,fd=7))
LISTEN  0       128     127.0.0.1:8080      0.0.0.0:*
"""

SAMPLE_UDP_OUTPUT = """\
State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process
UNCONN  0       0       0.0.0.0:5353        0.0.0.0:*          users:(("avahi-daemon",pid=400,fd=12))
UNCONN  0       0       0.0.0.0:68          0.0.0.0:*          users:(("dhclient",pid=500,fd=8))
"""

SAMPLE_EMPTY_OUTPUT = """\
State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process
"""

SAMPLE_MALFORMED_OUTPUT = """\
State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process
LISTEN  0
this is garbage
LISTEN  0  128  127.0.0.1:9090  0.0.0.0:*  users:(("app",pid=111,fd=5))
"""


# ===========================================================================
# Test Suite: PortEntry Model (models.py)
# ===========================================================================


class TestPortEntryModel(unittest.TestCase):
    """Tests for the PortEntry dataclass. No mocking needed."""

    def _make_entry(self, **overrides):
        """Factory helper for creating PortEntry instances with defaults."""
        defaults = dict(
            protocol="TCP",
            address="0.0.0.0",
            port=22,
            pid="1234",
            process="sshd",
            state="LISTEN",
            service="ssh",
        )
        defaults.update(overrides)
        return PortEntry(**defaults)

    def test_create_entry(self):
        entry = self._make_entry()
        self.assertEqual(entry.protocol, "TCP")
        self.assertEqual(entry.address, "0.0.0.0")
        self.assertEqual(entry.port, 22)
        self.assertEqual(entry.pid, "1234")
        self.assertEqual(entry.process, "sshd")
        self.assertEqual(entry.state, "LISTEN")
        self.assertEqual(entry.service, "ssh")

    def test_entry_is_frozen(self):
        """Frozen dataclass should raise on attribute assignment."""
        entry = self._make_entry()
        with self.assertRaises(AttributeError):
            entry.port = 9999

    def test_display_address_wildcard_ipv4(self):
        entry = self._make_entry(address="0.0.0.0")
        self.assertEqual(entry.display_address, "*")

    def test_display_address_wildcard_star(self):
        entry = self._make_entry(address="*")
        self.assertEqual(entry.display_address, "*")

    def test_display_address_wildcard_ipv6(self):
        entry = self._make_entry(address="::")
        self.assertEqual(entry.display_address, "*")

    def test_display_address_wildcard_ipv6_bracket(self):
        entry = self._make_entry(address="[::]")
        self.assertEqual(entry.display_address, "*")

    def test_display_address_specific(self):
        entry = self._make_entry(address="127.0.0.1")
        self.assertEqual(entry.display_address, "127.0.0.1")

    def test_display_address_specific_ipv6(self):
        entry = self._make_entry(address="::1")
        self.assertEqual(entry.display_address, "::1")

    def test_sort_key_ordering(self):
        """Entries should sort by port, then protocol, then address."""
        entry_a = self._make_entry(port=80, protocol="TCP", address="0.0.0.0")
        entry_b = self._make_entry(port=22, protocol="TCP", address="0.0.0.0")
        entry_c = self._make_entry(port=80, protocol="UDP", address="0.0.0.0")
        self.assertLess(entry_b.sort_key, entry_a.sort_key)
        self.assertLess(entry_a.sort_key, entry_c.sort_key)

    def test_sort_key_same_port_different_address(self):
        entry_a = self._make_entry(port=80, address="0.0.0.0")
        entry_b = self._make_entry(port=80, address="127.0.0.1")
        self.assertLess(entry_a.sort_key, entry_b.sort_key)

    def test_entry_equality(self):
        """Frozen dataclass supports equality comparison."""
        entry_a = self._make_entry()
        entry_b = self._make_entry()
        self.assertEqual(entry_a, entry_b)

    def test_entry_inequality(self):
        entry_a = self._make_entry(port=22)
        entry_b = self._make_entry(port=80)
        self.assertNotEqual(entry_a, entry_b)

    def test_entry_hashable(self):
        """Frozen dataclass should be hashable (usable in sets/dicts)."""
        entry = self._make_entry()
        entry_set = {entry}
        self.assertIn(entry, entry_set)


# ===========================================================================
# Test Suite: Parsing Logic (collector.py — _parse_ss_output)
# ===========================================================================


class TestParseSsOutput(unittest.TestCase):
    """Tests for _parse_ss_output — the core parsing function.

    This is the biggest win of the modular design: the function accepts
    a plain string and returns a list of PortEntry objects. ZERO mocking
    needed. ZERO Textual dependency. Pure input/output testing.
    """

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_tcp_output_count(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        self.assertEqual(len(entries), 5)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_tcp_first_entry(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        entry = entries[0]
        self.assertEqual(entry.protocol, "TCP")
        self.assertEqual(entry.address, "0.0.0.0")
        self.assertEqual(entry.port, 22)
        self.assertEqual(entry.pid, "1234")
        self.assertEqual(entry.process, "sshd")
        self.assertEqual(entry.state, "LISTEN")

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_tcp_mysql_entry(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        mysql = entries[1]
        self.assertEqual(mysql.address, "127.0.0.1")
        self.assertEqual(mysql.port, 3306)
        self.assertEqual(mysql.process, "mysqld")

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_ipv6_entry(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        ipv6_entry = entries[2]
        self.assertEqual(ipv6_entry.port, 80)
        self.assertEqual(ipv6_entry.pid, "9999")
        self.assertEqual(ipv6_entry.process, "nginx")
        # IPv6 bracket notation should be stripped
        self.assertNotIn("[", ipv6_entry.address)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_entry_without_process_info(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        no_proc = entries[4]  # last line has no users:(...) field
        self.assertEqual(no_proc.port, 8080)
        self.assertEqual(no_proc.pid, "-")
        self.assertEqual(no_proc.process, "-")

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_udp_output(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_UDP_OUTPUT, "udp")
        self.assertEqual(len(entries), 2)
        self.assertTrue(all(e.protocol == "UDP" for e in entries))

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_udp_state(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_UDP_OUTPUT, "udp")
        self.assertEqual(entries[0].state, "UNCONN")

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_udp_avahi(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_UDP_OUTPUT, "udp")
        avahi = entries[0]
        self.assertEqual(avahi.port, 5353)
        self.assertEqual(avahi.process, "avahi-daemon")
        self.assertEqual(avahi.pid, "400")

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_empty_output(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_EMPTY_OUTPUT, "tcp")
        self.assertEqual(len(entries), 0)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_malformed_skips_bad_lines(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_MALFORMED_OUTPUT, "tcp")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].port, 9090)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_protocol_is_uppercased(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        self.assertTrue(all(e.protocol == "TCP" for e in entries))

    @patch("port_monitor.collector._resolve_service", return_value="http")
    def test_service_name_resolved(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        # When resolver returns a name, it should be used
        self.assertEqual(entries[0].service, "http")

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_service_name_fallback(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        # When resolver returns empty, should fallback to port-N
        self.assertTrue(entries[0].service.startswith("port-"))

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_port_is_integer(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        for entry in entries:
            self.assertIsInstance(entry.port, int)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_entries_are_port_entry_instances(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        for entry in entries:
            self.assertIsInstance(entry, PortEntry)


# ===========================================================================
# Test Suite: Service Resolution (collector.py — _resolve_service)
# ===========================================================================


class TestResolveService(unittest.TestCase):
    """Tests for the service name resolver."""

    def test_resolve_ssh(self):
        result = _resolve_service(22, "tcp")
        self.assertEqual(result, "ssh")

    def test_resolve_http(self):
        result = _resolve_service(80, "tcp")
        self.assertEqual(result, "http")

    def test_resolve_https(self):
        result = _resolve_service(443, "tcp")
        self.assertEqual(result, "https")

    def test_resolve_dns_udp(self):
        result = _resolve_service(53, "udp")
        self.assertEqual(result, "domain")

    def test_resolve_unknown_port(self):
        result = _resolve_service(59999, "tcp")
        self.assertEqual(result, "")

    def test_resolve_zero_port(self):
        result = _resolve_service(0, "tcp")
        # Port 0 may or may not resolve; should not raise
        self.assertIsInstance(result, str)


# ===========================================================================
# Test Suite: collect_ports (collector.py — requires subprocess mock)
# ===========================================================================


class TestCollectPorts(unittest.TestCase):
    """Tests for the collect_ports orchestrator function.

    These require subprocess mocking, but NO Textual/UI mocking at all.
    This is a much lighter mock surface than the monolithic version.
    """

    def _mock_subprocess(self, tcp_stdout="", udp_stdout=""):
        mock_tcp = MagicMock()
        mock_tcp.stdout = tcp_stdout
        mock_udp = MagicMock()
        mock_udp.stdout = udp_stdout
        return [mock_tcp, mock_udp]

    @patch("port_monitor.collector.subprocess.run")
    def test_collect_tcp_and_udp(self, mock_run):
        mock_run.side_effect = self._mock_subprocess(
            tcp_stdout=SAMPLE_TCP_OUTPUT,
            udp_stdout=SAMPLE_UDP_OUTPUT,
        )
        entries = collect_ports(tcp=True, udp=True)
        self.assertEqual(mock_run.call_count, 2)
        # 5 TCP + 2 UDP = 7
        self.assertEqual(len(entries), 7)

    @patch("port_monitor.collector.subprocess.run")
    def test_collect_tcp_only(self, mock_run):
        mock_tcp = MagicMock()
        mock_tcp.stdout = SAMPLE_TCP_OUTPUT
        mock_run.return_value = mock_tcp
        entries = collect_ports(tcp=True, udp=False)
        self.assertEqual(mock_run.call_count, 1)
        args = mock_run.call_args[0][0]
        self.assertIn("-tlnp", args)

    @patch("port_monitor.collector.subprocess.run")
    def test_collect_udp_only(self, mock_run):
        mock_udp = MagicMock()
        mock_udp.stdout = SAMPLE_UDP_OUTPUT
        mock_run.return_value = mock_udp
        entries = collect_ports(tcp=False, udp=True)
        self.assertEqual(mock_run.call_count, 1)
        args = mock_run.call_args[0][0]
        self.assertIn("-ulnp", args)

    @patch("port_monitor.collector.subprocess.run")
    def test_collect_returns_sorted(self, mock_run):
        mock_run.side_effect = self._mock_subprocess(
            tcp_stdout=SAMPLE_TCP_OUTPUT,
            udp_stdout=SAMPLE_UDP_OUTPUT,
        )
        entries = collect_ports()
        ports = [e.port for e in entries]
        self.assertEqual(ports, sorted(ports))

    @patch("port_monitor.collector.subprocess.run")
    def test_collect_neither_tcp_nor_udp(self, mock_run):
        entries = collect_ports(tcp=False, udp=False)
        self.assertEqual(len(entries), 0)
        mock_run.assert_not_called()

    @patch("port_monitor.collector.subprocess.run", side_effect=FileNotFoundError)
    def test_collect_handles_missing_ss_command(self, mock_run):
        """Should return empty list when ss is not found."""
        entries = collect_ports()
        self.assertEqual(len(entries), 0)

    @patch("port_monitor.collector.subprocess.run")
    def test_collect_handles_timeout(self, mock_run):
        """Should return empty list on subprocess timeout."""
        import subprocess
        mock_run.side_effect = subprocess.TimeoutExpired(cmd="ss", timeout=5)
        entries = collect_ports()
        self.assertEqual(len(entries), 0)

    @patch("port_monitor.collector.subprocess.run")
    def test_collect_passes_timeout_to_subprocess(self, mock_run):
        mock_result = MagicMock()
        mock_result.stdout = SAMPLE_EMPTY_OUTPUT
        mock_run.return_value = mock_result
        collect_ports(tcp=True, udp=False)
        call_kwargs = mock_run.call_args[1]
        self.assertIn("timeout", call_kwargs)
        self.assertEqual(call_kwargs["timeout"], 5)


# ===========================================================================
# Test Suite: is_root helper (collector.py)
# ===========================================================================


class TestIsRoot(unittest.TestCase):

    @patch("os.geteuid", return_value=0)
    def test_is_root_true(self, mock_euid):
        self.assertTrue(is_root())

    @patch("os.geteuid", return_value=1000)
    def test_is_root_false(self, mock_euid):
        self.assertFalse(is_root())


# ===========================================================================
# Test Suite: Integration — full parsing pipeline
# ===========================================================================


class TestIntegrationParsing(unittest.TestCase):
    """End-to-end tests: raw ss output -> sorted PortEntry list.

    These test the full pipeline without subprocess or UI — just the
    parsing + model layer working together.
    """

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_full_pipeline_tcp(self, mock_resolve):
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        sorted_entries = sorted(entries, key=lambda e: e.sort_key)
        # Verify sorted by port number
        ports = [e.port for e in sorted_entries]
        self.assertEqual(ports, sorted(ports))
        # Verify all are TCP
        self.assertTrue(all(e.protocol == "TCP" for e in sorted_entries))

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_full_pipeline_mixed(self, mock_resolve):
        tcp_entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        udp_entries = _parse_ss_output(SAMPLE_UDP_OUTPUT, "udp")
        all_entries = sorted(tcp_entries + udp_entries, key=lambda e: e.sort_key)
        # Port 22 (TCP) should come before port 68 (UDP)
        self.assertEqual(all_entries[0].port, 22)
        self.assertEqual(all_entries[0].protocol, "TCP")

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_display_address_integration(self, mock_resolve):
        """Verify display_address works on parsed entries."""
        entries = _parse_ss_output(SAMPLE_TCP_OUTPUT, "tcp")
        wildcard_entries = [e for e in entries if e.display_address == "*"]
        specific_entries = [e for e in entries if e.display_address != "*"]
        # 0.0.0.0 and [::] addresses should display as *
        self.assertGreater(len(wildcard_entries), 0)
        self.assertGreater(len(specific_entries), 0)


# ===========================================================================
# Test Suite: Edge Cases
# ===========================================================================


class TestEdgeCases(unittest.TestCase):
    """Edge cases and boundary conditions."""

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_completely_empty_string(self, mock_resolve):
        entries = _parse_ss_output("", "tcp")
        self.assertEqual(len(entries), 0)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_header_only(self, mock_resolve):
        entries = _parse_ss_output("State Recv-Q Send-Q Local\n", "tcp")
        self.assertEqual(len(entries), 0)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_non_numeric_port(self, mock_resolve):
        """Non-numeric port should default to 0."""
        output = "State   Recv-Q  Send-Q  Local Address:Port  Peer\n"
        output += "LISTEN  0  128  0.0.0.0:abc  0.0.0.0:*\n"
        entries = _parse_ss_output(output, "tcp")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].port, 0)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_ipv6_loopback(self, mock_resolve):
        output = "State   Recv-Q  Send-Q  Local Address:Port  Peer\n"
        output += "LISTEN  0  128  [::1]:9090  [::]:*  users:((\"app\",pid=1,fd=1))\n"
        entries = _parse_ss_output(output, "tcp")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].address, "::1")
        self.assertEqual(entries[0].port, 9090)

    @patch("port_monitor.collector._resolve_service", return_value="")
    def test_parse_multiple_pids_takes_first(self, mock_resolve):
        """When multiple PIDs exist, regex finds the first one."""
        output = "State   Recv-Q  Send-Q  Local Address:Port  Peer\n"
        output += 'LISTEN  0  128  0.0.0.0:80  0.0.0.0:*  users:(("nginx",pid=100,fd=1),("nginx",pid=101,fd=2))\n'
        entries = _parse_ss_output(output, "tcp")
        self.assertEqual(entries[0].pid, "100")
        self.assertEqual(entries[0].process, "nginx")


if __name__ == "__main__":
    unittest.main()
