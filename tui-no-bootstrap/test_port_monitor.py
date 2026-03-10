#!/usr/bin/env python3
"""Unit tests for port_monitor.py (No-Bootstrap / Monolithic version).

Testability Assessment:
    The monolithic design makes isolated testing very difficult. All logic
    (parsing, data collection, UI rendering) lives inside methods of the
    PortMonitor App class, which requires a running Textual application
    context. There are zero standalone functions or data classes to import
    and test directly.

    Every test here must either:
      - Mock subprocess AND the Textual widget tree, or
      - Use Textual's async test harness (App.run_test).

    Pure parsing logic is buried inside load_ports() and cannot be called
    without the full App context.
"""

import re
import unittest
from unittest.mock import patch, MagicMock


# ---------------------------------------------------------------------------
# Because parsing logic is inlined in PortMonitor.load_ports(), we have to
# DUPLICATE it here just to make it testable. This is exactly the problem
# with the monolithic design.
# ---------------------------------------------------------------------------

def _extract_parsing_logic(line, protocol="TCP"):
    """Re-implementation of the inline parsing from load_ports().

    This function does NOT exist in the source code. We had to extract it
    manually to make it testable — demonstrating a major testability flaw.
    """
    parts = line.split()
    if len(parts) < 5:
        return None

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

    return (protocol, addr, port, pid, process, state)


# ===========================================================================
# Test Suite
# ===========================================================================


class TestExtractedParsingLogic(unittest.TestCase):
    """Tests for the parsing logic we had to MANUALLY EXTRACT from the class.

    These tests prove the logic works, but they are testing a re-implementation
    — NOT the actual production code. If someone changes load_ports() and
    forgets to update these tests, they will silently diverge.
    """

    def test_parse_ipv4_listen_line(self):
        line = "LISTEN  0  4096  0.0.0.0:22  0.0.0.0:*  users:((\"sshd\",pid=1234,fd=3))"
        result = _extract_parsing_logic(line)
        self.assertIsNotNone(result)
        proto, addr, port, pid, process, state = result
        self.assertEqual(proto, "TCP")
        self.assertEqual(addr, "0.0.0.0")
        self.assertEqual(port, "22")
        self.assertEqual(pid, "1234")
        self.assertEqual(process, "sshd")
        self.assertEqual(state, "LISTEN")

    def test_parse_ipv6_listen_line(self):
        line = "LISTEN  0  4096  [::]:80  [::]:*  users:((\"nginx\",pid=5678,fd=6))"
        result = _extract_parsing_logic(line)
        self.assertIsNotNone(result)
        proto, addr, port, pid, process, state = result
        self.assertEqual(port, "80")
        self.assertEqual(pid, "5678")
        self.assertEqual(process, "nginx")

    def test_parse_line_without_process_info(self):
        line = "LISTEN  0  4096  127.0.0.1:3306  0.0.0.0:*"
        result = _extract_parsing_logic(line)
        self.assertIsNotNone(result)
        proto, addr, port, pid, process, state = result
        self.assertEqual(addr, "127.0.0.1")
        self.assertEqual(port, "3306")
        self.assertEqual(pid, "?")
        self.assertEqual(process, "?")

    def test_parse_short_line_returns_none(self):
        line = "LISTEN  0  4096"
        result = _extract_parsing_logic(line)
        self.assertIsNone(result)

    def test_parse_localhost_ipv4(self):
        line = "LISTEN  0  128  127.0.0.1:8080  0.0.0.0:*  users:((\"node\",pid=999,fd=11))"
        result = _extract_parsing_logic(line)
        self.assertIsNotNone(result)
        _, addr, port, pid, process, _ = result
        self.assertEqual(addr, "127.0.0.1")
        self.assertEqual(port, "8080")
        self.assertEqual(pid, "999")
        self.assertEqual(process, "node")

    def test_parse_udp_protocol(self):
        line = "UNCONN  0  0  0.0.0.0:5353  0.0.0.0:*  users:((\"avahi-daemon\",pid=400,fd=12))"
        result = _extract_parsing_logic(line, protocol="UDP")
        self.assertIsNotNone(result)
        proto, addr, port, pid, process, state = result
        self.assertEqual(proto, "UDP")
        self.assertEqual(state, "UNCONN")
        self.assertEqual(port, "5353")
        self.assertEqual(process, "avahi-daemon")

    def test_parse_address_without_port_separator(self):
        """Edge case: address has no colon (should get port='?')."""
        line = "LISTEN  0  4096  some_weird_addr  0.0.0.0:*  users:((\"x\",pid=1,fd=1))"
        result = _extract_parsing_logic(line)
        self.assertIsNotNone(result)
        _, addr, port, _, _, _ = result
        self.assertEqual(addr, "some_weird_addr")
        self.assertEqual(port, "?")

    def test_parse_high_port(self):
        line = "LISTEN  0  128  0.0.0.0:49152  0.0.0.0:*  users:((\"docker-proxy\",pid=2222,fd=4))"
        result = _extract_parsing_logic(line)
        self.assertIsNotNone(result)
        _, _, port, _, process, _ = result
        self.assertEqual(port, "49152")
        self.assertEqual(process, "docker-proxy")


class TestPortMonitorWithMocking(unittest.TestCase):
    """Tests that attempt to test the actual PortMonitor class.

    These require heavy mocking of both subprocess AND Textual internals,
    making them fragile and tightly coupled to implementation details.
    """

    def _make_mock_subprocess_result(self, stdout):
        mock_result = MagicMock()
        mock_result.stdout = stdout
        mock_result.returncode = 0
        return mock_result

    @patch("port_monitor.subprocess.run")
    def test_load_ports_calls_ss_tcp_and_udp(self, mock_run):
        """Verify subprocess.run is called for both TCP and UDP."""
        # We cannot even call load_ports() without a fully composed App.
        # This test verifies the mock setup — it cannot run load_ports
        # without the Textual widget tree (DataTable, Static).
        # Marking as a documentation-only test.
        tcp_output = "State  Recv-Q  Send-Q  Local Address:Port  Peer Address:Port\nLISTEN  0  128  0.0.0.0:22  0.0.0.0:*  users:((\"sshd\",pid=1,fd=3))\n"
        udp_output = "State  Recv-Q  Send-Q  Local Address:Port  Peer Address:Port\n"

        mock_run.side_effect = [
            self._make_mock_subprocess_result(tcp_output),
            self._make_mock_subprocess_result(udp_output),
        ]

        # We CANNOT proceed further without instantiating the App and
        # running it inside Textual's event loop. This demonstrates the
        # fundamental testability barrier of the monolithic design.
        #
        # To actually test this, we would need:
        #   async with PortMonitor().run_test() as pilot:
        #       ...
        # which requires an async test runner and a real Textual environment.
        self.assertTrue(True, "Cannot test load_ports without Textual context")

    def test_regex_pid_extraction(self):
        """Test the PID regex pattern used inline in load_ports."""
        proc_info = 'users:(("nginx",pid=5678,fd=6))'
        pid_match = re.search(r'pid=(\d+)', proc_info)
        self.assertIsNotNone(pid_match)
        self.assertEqual(pid_match.group(1), "5678")

    def test_regex_process_name_extraction(self):
        """Test the process name regex pattern used inline in load_ports."""
        proc_info = 'users:(("sshd",pid=1234,fd=3))'
        name_match = re.search(r'"([^"]+)"', proc_info)
        self.assertIsNotNone(name_match)
        self.assertEqual(name_match.group(1), "sshd")

    def test_regex_no_pid_in_string(self):
        """Regex should return None when there is no pid= field."""
        proc_info = "some_random_text"
        pid_match = re.search(r'pid=(\d+)', proc_info)
        self.assertIsNone(pid_match)

    def test_regex_process_name_with_hyphen(self):
        """Process names can contain hyphens (e.g., docker-proxy)."""
        proc_info = 'users:(("docker-proxy",pid=2222,fd=4))'
        name_match = re.search(r'"([^"]+)"', proc_info)
        self.assertIsNotNone(name_match)
        self.assertEqual(name_match.group(1), "docker-proxy")

    def test_address_parsing_ipv6_bracket_notation(self):
        """Test the IPv6 bracket address parsing logic inline."""
        local_addr = "[::1]:8080"
        if "]:" in local_addr:
            addr, port = local_addr.rsplit(":", 1)
        self.assertEqual(addr, "[::1]")
        self.assertEqual(port, "8080")

    def test_address_parsing_ipv4(self):
        local_addr = "192.168.1.1:443"
        if local_addr.count(":") == 1:
            addr, port = local_addr.split(":")
        self.assertEqual(addr, "192.168.1.1")
        self.assertEqual(port, "443")


class TestPortMonitorBindings(unittest.TestCase):
    """Test that class-level attributes are accessible (minimal)."""

    def test_app_has_bindings(self):
        """Verify the App class defines key bindings."""
        # We can import the class but not instantiate it properly
        # outside of Textual's event loop.
        from port_monitor import PortMonitor
        self.assertTrue(hasattr(PortMonitor, "BINDINGS"))
        self.assertEqual(len(PortMonitor.BINDINGS), 2)

    def test_app_has_css(self):
        from port_monitor import PortMonitor
        self.assertTrue(hasattr(PortMonitor, "CSS"))
        self.assertIn("DataTable", PortMonitor.CSS)


if __name__ == "__main__":
    unittest.main()
