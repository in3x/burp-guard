# `burp-guard` — Interactive SSH Session Persistence & Protection

A standalone Python 3.9+ program and modular shell integration for automated `dtach` terminal session management. Protects interactive SSH sessions and long-running console tasks from network disconnects, WiFi dropouts, and sudden connection burps.

---

## Features

* **Zero Dotfile Pollution:** Replaces monolithic 260-line `.bashrc` blobs with a standalone Python binary and a clean, 10-line modular drop-in (`~/.bashrc.d/burp-guard.bash` or `/etc/profile.d/burp-guard.sh`).
* **Default to New Session:** Defaults to creating a fresh session on login while keeping all existing sessions browsable.
* **Human-Friendly Session Names:** Automatically assigns intuitive names (e.g., `swift-falcon`, `quiet-forest`) sourced from system dictionaries or built-in word pools.
* **Accurate Attachment Detection:** Uses kernel-level UNIX domain socket queries (`ss -xla`) to reliably distinguish between attached and detached sessions without `/proc` scanning overhead.
* **Process Replacement (`exec`):** Replaces the login shell with `dtach`, ensuring that detaching (`Ctrl+\`) cleanly disconnects the SSH session rather than leaving an orphaned idle shell.
* **Automatic Dead Socket Cleanup:** Auto-detects and removes stale socket files from previous reboots or terminated masters, logging removals to syslog.
* **Prompt (`PS1`) Integration:** Dynamically prepends the active session identifier to your shell prompt (e.g. `swift-falcon: user@host:~$`).
* **FHS & Standards Compliant:** Installs self-contained into `/opt/burp-guard/` with entrypoint symlinks in `/usr/local/bin/` (System Mode) or `~/.local/bin/` (User Mode) with automatic SELinux `restorecon` support.

---

## Architecture & Layout

```text
burp-guard/
├── deploy.sh                  # Installer for System Mode (/opt) or User Mode (~/.local)
├── runners/
│   └── build-zipapp.sh        # Packages src/burp_guard into executable burp-guard.pyz
├── src/
│   └── burp_guard/            # Python 3.9+ pure standard library package
│       ├── __init__.py        # Version declaration (1.0.0)
│       ├── cli.py             # CLI entrypoint (--list, --clean, --new, --attach)
│       ├── menu.py            # Terminal UI and session selector menu
│       ├── naming.py          # Friendly petname generator and input sanitizer
│       └── session.py         # Socket inspection, dead socket cleanup, exec launcher
├── conf/
│   ├── bashrc.d/
│   │   └── burp-guard.bash    # Modular shell drop-in hook
│   └── legacy/                # Preserved monolithic dotfiles for reference
├── tests/
│   └── test_burp_guard.py     # Automated unit test suite
└── guides/
    └── jj_workflow_guide.md   # Jujutsu version control reference
```

---

## Prerequisites

* **`python3`**: Python 3.9+ (uses Python standard library only; zero third-party `pip` dependencies).
* **`dtach`**: Lightweight terminal session emulator (`sudo apt install dtach` or `sudo dnf install dtach`).
* **`iproute2` (`ss`)**: Used for UNIX domain socket inspection.

---

## Installation

### System Mode (Root / Sudo — Recommended for Multi-User Servers)
Installs into `/opt/burp-guard/`, creates a global symlink in `/usr/local/bin/burp-guard`, and deploys `/etc/profile.d/burp-guard.sh`:

```bash
sudo ./deploy.sh
```

### User Mode (Single User Account)
Installs into `~/.local/bin/burp-guard` and configures modular `~/.bashrc.d/` drop-ins:

```bash
./deploy.sh
```

---

## CLI Usage

While `burp-guard` runs automatically upon SSH login, it can also be invoked directly from the command line:

```bash
# 1. Interactive session menu (standard login workflow)
burp-guard

# 2. List active sessions on this host
burp-guard --list

# 3. Create and attach to a new session immediately (friendly name)
burp-guard --new

# 4. Create a session with a custom name
burp-guard --new my-project

# 5. Attach directly to an existing session
burp-guard --attach swift-falcon

# 6. Purge dead/stale socket files
burp-guard --clean
```

---

## Daily SSH Workflow

When connecting to the server via SSH:

```text
=== dtach Available Sessions [Host: lake] ===
  1) [+] Create a new session
  2) swift-falcon (14:20 Aug 12)   [detached]
  3) quiet-forest (11:05 Aug 12) * [ATTACHED]

Select session [1-3] (default 1): 
```

1. Press **Enter** to accept Option 1 (Create a new session), or choose a number to attach to an existing session.
2. If creating a new session, press **Enter** to accept the auto-generated friendly name or type a custom name.
3. To detach from a running session without terminating your work, press **`Ctrl+\`**.
