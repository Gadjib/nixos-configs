"""Restrict the listening socket of the current happd without connecting to it."""

import grp
import os
import stat
import time
from pathlib import Path


def listening(pid, path):
    # /proc/net/unix lists kernel socket inodes, distinct from filesystem inodes.
    with open("/proc/net/unix", "rb") as sockets:
        listeners = set()
        for line in sockets:
            fields = line.rstrip(b"\n").split(maxsplit=7)
            if len(fields) != 8 or fields[7] != os.fsencode(path):
                continue
            # SO_ACCEPTCON, SOCK_STREAM. Ignore previously connected clients.
            if int(fields[3], 16) & 0x10000 and fields[4] == b"0001":
                listeners.add(b"socket:[" + fields[6] + b"]")
    if not listeners:
        return False
    for fd in Path(f"/proc/{pid}/fd").iterdir():
        try:
            if os.readlink(bytes(fd)) in listeners:
                return True
        except FileNotFoundError:
            continue  # An unrelated descriptor was closed.
    return False


def secure_socket(pid, path, gid, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if listening(pid, path):
                # Pin the object across chown/chmod, even if the path is replaced.
                fd = os.open(path, os.O_PATH | os.O_NOFOLLOW)
                try:
                    info = os.fstat(fd)
                    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.geteuid():
                        raise PermissionError(f"Unexpected socket type or owner: {path}")
                    pinned = f"/proc/self/fd/{fd}"
                    os.chown(pinned, -1, gid)
                    os.chmod(pinned, 0o660)
                    # Allow for a final chmod or recreation during daemon startup.
                    time.sleep(0.05)
                    current = os.lstat(path)
                    if (os.path.samestat(info, current) and current.st_gid == gid
                            and stat.S_IMODE(current.st_mode) == 0o660
                            and listening(pid, path)):
                        return
                finally:
                    os.close(fd)
        except FileNotFoundError:
            pass  # The path can disappear while happd replaces a stale socket.
        time.sleep(0.01)
    raise TimeoutError(f"happd PID {pid} did not provide a stable listener at {path}")


if __name__ == "__main__":
    secure_socket(int(os.environ["MAINPID"]), "/tmp/happd.sock", grp.getgrnam("users").gr_gid)
