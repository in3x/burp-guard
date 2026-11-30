"""Unit test suite for burp-guard."""

import os
import shutil
import socket
import sys
import tempfile
import time
import unittest
from pathlib import Path

# Ensure src/ is on sys.path
src_dir = Path(__file__).resolve().parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from burp_guard import __version__
from burp_guard.cli import main
from burp_guard.menu import render_menu
from burp_guard.naming import generate_friendly_name, sanitize_session_name
from burp_guard.session import (
    SessionInfo,
    cleanup_dead_sockets,
    get_local_host,
    list_active_sessions,
)


class TestNaming(unittest.TestCase):
    def test_generate_friendly_name(self):
        name = generate_friendly_name()
        self.assertIsInstance(name, str)
        self.assertIn("-", name)
        parts = name.split("-")
        self.assertEqual(len(parts), 2)
        self.assertTrue(parts[0].isalpha())
        self.assertTrue(parts[1].isalpha())

    def test_sanitize_session_name(self):
        # Valid name preserved
        self.assertEqual(sanitize_session_name("my-session_1"), "my-session_1")

        # Dangerous metacharacters stripped
        self.assertEqual(sanitize_session_name("session/../escape;rm -rf"), "sessionescaperm-rf")

        # Empty fallback generates fresh name
        fallback = sanitize_session_name("   !@#$%^&*()   ")
        self.assertIn("-", fallback)


class TestSession(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.socket_dir = Path(self.test_dir)
        self.host = get_local_host()

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_cleanup_dead_sockets(self):
        active_sock = self.socket_dir / f"{self.host}__active.sock"
        dead_sock = self.socket_dir / f"{self.host}__dead.sock"

        active_sock.touch()
        dead_sock.touch()

        # Mock listening set to only include active_sock
        listening = {str(active_sock.resolve())}

        removed = cleanup_dead_sockets(
            self.socket_dir, self.host, listening_sockets=listening
        )

        self.assertEqual(len(removed), 1)
        self.assertEqual(removed[0][0], "dead")

        self.assertTrue(active_sock.exists(), "Active socket must be preserved!")
        self.assertFalse(dead_sock.exists(), "Dead socket must be pruned!")


class TestMenuAndCLI(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.socket_dir = Path(self.test_dir)
        self.host = get_local_host()

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_render_menu(self):
        sessions = [
            SessionInfo(
                name="alpha-one",
                socket_path=self.socket_dir / f"{self.host}__alpha-one.sock",
                mtime=time.time(),
                is_attached=False,
            ),
            SessionInfo(
                name="beta-two",
                socket_path=self.socket_dir / f"{self.host}__beta-two.sock",
                mtime=time.time(),
                is_attached=True,
            ),
        ]
        # Should execute without exceptions
        render_menu(self.host, sessions)

    def test_cli_clean(self):
        dead_sock = self.socket_dir / f"{self.host}__orphaned.sock"
        dead_sock.touch()

        # CLI --clean should remove orphaned socket
        exit_code = main(["--clean", "--dir", str(self.socket_dir), "--host", self.host])
        self.assertEqual(exit_code, 0)
        self.assertFalse(dead_sock.exists())

    def test_cli_list(self):
        exit_code = main(["--list", "--dir", str(self.socket_dir), "--host", self.host])
        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
