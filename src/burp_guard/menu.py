"""Interactive terminal UI and menu renderer for dtach session selection."""

import os
import shutil
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from burp_guard.naming import generate_friendly_name, sanitize_session_name
from burp_guard.session import SessionInfo


def render_menu(host: str, sessions: List[SessionInfo]) -> None:
    """Display active sessions menu matching the classic dtach-auto interface."""
    print(f"=== dtach Available Sessions [Host: {host}] ===")
    print("  1) [+] Create a new session")

    for i, sess in enumerate(sessions, start=2):
        status_tag = " * [ATTACHED]" if sess.is_attached else "   [detached]"
        print(f"  {i}) {sess.name} ({sess.formatted_time}){status_tag}")
    print("  0) Exit to standard login shell")
    print()


def interactive_select_session(
    host: str,
    socket_dir: Path,
    sessions: List[SessionInfo],
) -> Optional[Tuple[bool, str, Path]]:
    """Prompt operator to select an existing session or configure a new friendly session.

    Returns:
        (is_new, session_name, target_socket) or None if cancelled/invalid (drops to shell).
    """
    total_options = len(sessions) + 1
    default_option = 1

    prompt = f"Select session [0-{total_options}] (default {default_option}): "
    try:
        raw_choice = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return None

    if not raw_choice:
        choice = default_option
    else:
        try:
            choice = int(raw_choice)
        except ValueError:
            print("[-] Invalid numeric selection. Dropping to standard shell.", file=sys.stderr)
            return None

    if choice == 0:
        return None

    if choice < 1 or choice > total_options:
        print(f"[-] Selection '{choice}' out of range [0-{total_options}].", file=sys.stderr)
        return None

    if choice == 1:
        default_name = generate_friendly_name()
        try:
            raw_name = input(f"Session name [default: {default_name}]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None

        final_name = sanitize_session_name(raw_name) if raw_name else default_name
        target_socket = socket_dir / f"{host}__{final_name}.sock"

        # If socket exists and has an active master, attach instead of creating
        existing_matches = [s for s in sessions if s.name == final_name]
        is_new = len(existing_matches) == 0

        return is_new, final_name, target_socket
    else:
        selected_session = sessions[choice - 2]
        return False, selected_session.name, selected_session.socket_path
