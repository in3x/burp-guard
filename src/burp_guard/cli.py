"""Unified CLI entrypoint for burp-guard."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from burp_guard import __version__
from burp_guard.menu import interactive_select_session, render_menu
from burp_guard.naming import generate_friendly_name, sanitize_session_name
from burp_guard.session import (
    cleanup_dead_sockets,
    get_default_socket_dir,
    get_local_host,
    launch_session,
    list_active_sessions,
)


def run_auto(socket_dir: Path, host: str, shell: str | None = None) -> int:
    """Standard interactive login orchestrator (replaces dtach_auto in ~/.bashrc)."""
    if not shutil.which("dtach"):
        print("[-] Notice: dtach binary not found in PATH. Dropping to standard shell.", file=sys.stderr)
        return 1

    socket_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(socket_dir, 0o700)
    except OSError:
        pass

    # 1. Clean dead sockets and display notice if any were removed
    removed = cleanup_dead_sockets(socket_dir, host)
    if removed:
        print(f"=== dtach Dead Sessions Removed [Host: {host}] ===")
        for s_name, s_time in removed:
            print(f"  • {s_name} ({s_time})")
        print()

    # 2. Collect active sessions
    sessions = list_active_sessions(socket_dir, host)

    # 3. Render Menu
    render_menu(host, sessions)

    # 4. Prompt for selection
    selection = interactive_select_session(host, socket_dir, sessions)
    if not selection:
        # User canceled (choice 0, Ctrl+C, Ctrl+D, or invalid selection)
        # Drop gracefully to standard login shell so the operator is NEVER locked out
        user_shell = shell or os.environ.get("SHELL") or "/bin/bash"
        try:
            os.execvp(user_shell, [user_shell])
        except OSError as e:
            print(f"[-] Error dropping to shell {user_shell}: {e}", file=sys.stderr)
            return 1
        return 0

    is_new, sess_name, target_socket = selection

    # 5. Launch / Exec dtach
    try:
        launch_session(target_socket, sess_name, is_new=is_new, shell=shell)
    except (RuntimeError, OSError) as e:
        print(f"[-] Error launching dtach session: {e}", file=sys.stderr)
        return 1

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="burp-guard",
        description="Interactive SSH session persistence and dtach terminal manager",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--dir",
        "-d",
        default=None,
        help="Custom dtach socket directory (defaults to ~/.dtach or $DTACH_DIR)",
    )
    parser.add_argument(
        "--host",
        "-H",
        default=None,
        help="Host identifier prefix (defaults to short hostname)",
    )
    parser.add_argument(
        "--list",
        "-l",
        action="store_true",
        help="List active sessions on this host and exit",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Purge dead/stale socket files and exit",
    )
    parser.add_argument(
        "--new",
        "-n",
        nargs="?",
        const="",
        default=None,
        metavar="NAME",
        help="Create and attach to a new session immediately",
    )
    parser.add_argument(
        "--attach",
        "-a",
        metavar="NAME",
        help="Attach to an existing named session immediately",
    )

    args = parser.parse_args(argv)

    socket_dir = Path(args.dir) if args.dir else get_default_socket_dir()
    host = args.host if args.host else get_local_host()

    if args.clean:
        removed = cleanup_dead_sockets(socket_dir, host)
        if removed:
            print(f"Purged {len(removed)} dead session(s) on host {host}:")
            for name, mtime in removed:
                print(f"  - {name} ({mtime})")
        else:
            print(f"No dead sessions found in {socket_dir}.")
        return 0

    if args.list:
        sessions = list_active_sessions(socket_dir, host)
        render_menu(host, sessions)
        return 0

    if args.new is not None:
        raw_name = args.new.strip()
        name = sanitize_session_name(raw_name) if raw_name else generate_friendly_name()
        socket_dir.mkdir(parents=True, exist_ok=True)
        target = socket_dir / f"{host}__{name}.sock"
        launch_session(target, name, is_new=True)
        return 0

    if args.attach:
        name = sanitize_session_name(args.attach)
        target = socket_dir / f"{host}__{name}.sock"
        if not target.is_socket() and not target.is_file():
            print(f"[-] Error: Session socket not found: {target}", file=sys.stderr)
            return 1
        launch_session(target, name, is_new=False)
        return 0

    return run_auto(socket_dir, host)


if __name__ == "__main__":
    sys.exit(main())
