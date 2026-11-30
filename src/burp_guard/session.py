"""Socket inspection, dead socket purging, and dtach session process execution."""

import datetime
import os
import shutil
import socket
import subprocess
import sys
import syslog
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set, Tuple


@dataclass
class SessionInfo:
    name: str
    socket_path: Path
    mtime: float
    is_attached: bool

    @property
    def formatted_time(self) -> str:
        dt = datetime.datetime.fromtimestamp(self.mtime)
        return dt.strftime("%H:%M %b %d")


def get_default_socket_dir() -> Path:
    env_dir = os.environ.get("DTACH_DIR")
    if env_dir:
        return Path(env_dir)
    return Path.home() / ".dtach"


def get_local_host() -> str:
    try:
        return socket.gethostname().split(".")[0]
    except Exception:
        return "host"


def query_active_unix_sockets() -> Tuple[Set[str], Set[str]]:
    """Query kernel UNIX domain sockets using ss (or /proc/net/unix).

    Returns:
        (listening_sockets, attached_sockets)
    """
    listening: Set[str] = set()
    attached: Set[str] = set()

    if shutil.which("ss"):
        try:
            res = subprocess.run(
                ["ss", "-xla"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if res.returncode == 0:
                counts: dict = {}
                for line in res.stdout.splitlines():
                    for token in line.split():
                        if token.endswith(".sock"):
                            counts[token] = counts.get(token, 0) + 1
                for path_str, count in counts.items():
                    listening.add(path_str)
                    if count >= 2:
                        attached.add(path_str)
                return listening, attached
        except Exception:
            pass

    # Fallback to /proc/net/unix if ss is unavailable
    proc_unix = Path("/proc/net/unix")
    if proc_unix.is_file():
        try:
            counts = {}
            with open(proc_unix, "r") as f:
                next(f, None)  # Skip header
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 8:
                        sock_path = parts[-1]
                        if sock_path.endswith(".sock"):
                            counts[sock_path] = counts.get(sock_path, 0) + 1
            for path_str, count in counts.items():
                listening.add(path_str)
                if count >= 2:
                    attached.add(path_str)
        except OSError:
            pass

    return listening, attached


def cleanup_dead_sockets(
    socket_dir: Path,
    host: str,
    listening_sockets: Optional[Set[str]] = None,
) -> List[Tuple[str, str]]:
    """Remove orphaned socket files that are no longer bound by an active dtach master.

    Returns:
        List of (session_name, formatted_time) for removed dead sessions.
    """
    if listening_sockets is None:
        listening_sockets, _ = query_active_unix_sockets()

    removed: List[Tuple[str, str]] = []
    if not socket_dir.is_dir():
        return removed

    prefix = f"{host}__"
    for sock in socket_dir.glob(f"{prefix}*.sock"):
        sock_str = str(sock.resolve())
        # Check against both resolved path and literal string
        if sock_str not in listening_sockets and str(sock) not in listening_sockets:
            raw_name = sock.stem
            sess_name = raw_name[len(prefix):] if raw_name.startswith(prefix) else raw_name
            try:
                mtime = sock.stat().st_mtime
                mod_time = datetime.datetime.fromtimestamp(mtime).strftime("%H:%M %b %d")
            except OSError:
                mod_time = "unknown"

            try:
                sock.unlink()
                try:
                    syslog.openlog("burp-guard", syslog.LOG_PID, syslog.LOG_USER)
                    syslog.syslog(syslog.LOG_INFO, f"Removed dead socket: {sock.name}")
                except Exception:
                    pass
                removed.append((sess_name, mod_time))
            except OSError:
                pass

    return removed


def list_active_sessions(
    socket_dir: Path,
    host: str,
) -> List[SessionInfo]:
    """Inspect socket directory and return active sessions sorted by newest mtime first."""
    if not socket_dir.is_dir():
        return []

    listening, attached = query_active_unix_sockets()
    cleanup_dead_sockets(socket_dir, host, listening_sockets=listening)

    prefix = f"{host}__"
    sessions: List[SessionInfo] = []

    for sock in socket_dir.glob(f"{prefix}*.sock"):
        sock_str = str(sock.resolve())
        is_lit = sock_str in listening or str(sock) in listening
        if not is_lit:
            continue

        raw_name = sock.stem
        sess_name = raw_name[len(prefix):] if raw_name.startswith(prefix) else raw_name
        is_att = sock_str in attached or str(sock) in attached
        try:
            mtime = sock.stat().st_mtime
        except OSError:
            mtime = 0.0

        sessions.append(
            SessionInfo(
                name=sess_name,
                socket_path=sock,
                mtime=mtime,
                is_attached=is_att,
            )
        )

    sessions.sort(key=lambda s: s.mtime, reverse=True)
    return sessions


def launch_session(
    target_socket: Path,
    session_name: str,
    is_new: bool,
    shell: Optional[str] = None,
) -> None:
    """Replace current process with dtach master (new) or client (attach)."""
    if not shutil.which("dtach"):
        raise RuntimeError("dtach binary not found in PATH.")

    os.environ["DTACH_SESSION_NAME"] = session_name
    os.environ["DTACH_ACTIVE"] = "1"
    os.environ["BURP_GUARD_ACTIVE"] = "1"

    if is_new:
        user_shell = shell or os.environ.get("SHELL") or "/bin/bash"
        args = ["dtach", "-c", str(target_socket), "-Ez", user_shell]
    else:
        args = ["dtach", "-a", str(target_socket), "-Ez"]

    os.execvp("dtach", args)
