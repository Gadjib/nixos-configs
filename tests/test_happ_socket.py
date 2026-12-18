"""Exercise the production guard with real, unprivileged temporary Unix sockets."""

import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from modules.nixos import secure_happ_socket as guard


class HappSocketTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "happd.sock"

    def bind(self):
        server = socket.socket(socket.AF_UNIX)
        self.addCleanup(server.close)
        server.bind(str(self.path))
        self.path.chmod(0o666)
        return server

    def secure(self, pid=None):
        guard.secure_socket(pid or os.getpid(), self.path, os.getgid(), timeout=1)

    def test_stale_socket_then_recreation_and_client_access(self):
        self.bind().close()
        stale = os.open(self.path, os.O_PATH)
        self.addCleanup(os.close, stale)
        servers = []

        def startup(delay):
            # Advance the daemon at each polling boundary.
            if not servers:
                self.assertEqual(stat.S_IMODE(os.fstat(stale).st_mode), 0o666)
            if len(servers) < 2:
                self.path.unlink()
                servers.append(self.bind())
                servers[-1].listen()

        with patch.object(guard.time, "sleep", startup):
            self.secure()
        self.assertEqual(len(servers), 2)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o660)
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(1)
            client.connect(str(self.path))
            servers[-1].settimeout(1)
            conn, _ = servers[-1].accept()
            with conn:
                conn.settimeout(1)
                client.sendall(b"ok")
                self.assertEqual(conn.recv(2), b"ok")

    def test_ignores_non_listener_and_other_pid(self):
        server = self.bind()
        self.assertFalse(guard.listening(os.getpid(), self.path))
        server.listen()
        with subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"],
                              stdin=subprocess.PIPE) as other:
            try:
                with self.assertRaises(TimeoutError):
                    guard.secure_socket(other.pid, self.path, os.getgid(), timeout=0.1)
            finally:
                other.stdin.close()
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o666)

    def test_does_not_follow_replacement_symlink(self):
        self.bind().listen()
        self.path.unlink()
        target = self.path.with_name("untouched")
        target.touch(mode=0o600)
        self.path.symlink_to(target)
        with self.assertRaises(PermissionError):
            self.secure()
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
