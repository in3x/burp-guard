# `burp-guard` — Interactive SSH Session Persistence & Protection

A standalone Python 3.9+ program for automated `dtach` terminal session management. Protects interactive SSH sessions and long-running console tasks from network disconnects, WiFi dropouts, and sudden connection burps.

---

## Features

* **Zero Dotfile Pollution & IDE Safe:** Completely avoids modifying remote `~/.bashrc` or `/etc/profile.d/`. This guarantees **100% compatibility with remote IDE proxies (Zed, VS Code Remote-SSH, JetBrains Gateway)** and automated file transfers (`scp`, `rsync`) which fail when remote dotfiles produce interactive terminal output.
* **Client-Side SSH Activation:** Seamlessly triggered from your local `~/.ssh/config` using `RemoteCommand burp-guard` and `RequestTTY force`.
* **Graceful Exit to Shell:** Choose `0) Exit to standard login shell` (or press `Ctrl+C`/`Ctrl+D`) to drop cleanly into your standard `$SHELL` without dropping the SSH connection.
* **Default to New Session:** Defaults to creating a fresh session on login while keeping all existing sessions browsable.
* **Human-Friendly Session Names:** Automatically assigns intuitive names (e.g., `swift-falcon`, `quiet-forest`) sourced from system dictionaries or built-in word pools.
* **Accurate Attachment Detection:** Uses kernel-level UNIX domain socket queries (`ss -xla`) to reliably distinguish between attached and detached sessions without `/proc` scanning overhead.
* **Process Replacement (`exec`):** Replaces the shell with `dtach`, ensuring that detaching (`Ctrl+\`) cleanly terminates the interactive SSH connection rather than leaving an orphaned idle process.
* **Automatic Dead Socket Cleanup:** Auto-detects and removes stale socket files from previous reboots or terminated masters, logging removals to syslog.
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
│   ├── ssh_config.example     # Client-side ~/.ssh/config templates
│   └── legacy/                # Preserved monolithic dotfiles for reference
├── tests/
│   └── test_burp_guard.py     # Automated unit test suite
└── guides/
    └── jj_workflow_guide.md   # Jujutsu version control reference
```

---

## Prerequisites

* **`python3`**: Python 3.9+ (standard library only; zero third-party `pip` dependencies).
* **`dtach`**: Lightweight terminal session emulator (`sudo apt install dtach` or `sudo dnf install dtach`).
* **`iproute2` (`ss`)**: Used for UNIX domain socket inspection.

---

## Installation

### System Mode (Root / Sudo — Recommended for Multi-User Servers)
Installs into `/opt/burp-guard/`, creates a global symlink in `/usr/local/bin/burp-guard`, and restores SELinux contexts on RHEL/CentOS:

```bash
sudo ./deploy.sh
```

### User Mode (Single User Account)
Installs into `~/.local/bin/burp-guard`:

```bash
./deploy.sh
```

*Note: Neither mode modifies any remote shell dotfiles (`~/.bashrc`, `/etc/profile.d/`).*

---

## Client-Side SSH Configuration (`~/.ssh/config`)

To automatically trigger `burp-guard` when you log in via SSH without breaking IDEs, add one of the following patterns to your **local machine's** `~/.ssh/config`:

### Approach 1: Transparent `RemoteCommand` (Recommended)

When you run `ssh lake` from your terminal, OpenSSH forces a TTY and runs `burp-guard`. When an IDE (like Zed) connects, it passes an explicit command string, which overrides `RemoteCommand` per OpenSSH specification:

```ssh
Host lake
    HostName lake.dc.paradigm-works.com
    User eric
    IdentityFile ~/.ssh/pw-dc
    RequestTTY force
    RemoteCommand burp-guard
```

### Approach 2: Dedicated Host Alias (100% Isolated)

If you prefer complete separation:
- Point Zed, VS Code, and scp to the base host: `ssh lake`
- Connect to interactive protected terminal sessions using: `ssh lake-guard` or `ssh g-lake`

```ssh
Host lake
    HostName lake.dc.paradigm-works.com
    User eric
    IdentityFile ~/.ssh/pw-dc

Host lake-guard g-lake
    HostName lake.dc.paradigm-works.com
    User eric
    IdentityFile ~/.ssh/pw-dc
    RequestTTY force
    RemoteCommand burp-guard
```

---

## CLI Usage

`burp-guard` can be run manually at any time:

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

When connecting to the server:

```text
=== dtach Available Sessions [Host: lake] ===
  1) [+] Create a new session
  2) swift-falcon (14:20 Aug 12)   [detached]
  3) quiet-forest (11:05 Aug 12) * [ATTACHED]
  0) Exit to standard login shell

Select session [0-3] (default 1): 
```

1. Press **Enter** to accept Option 1 (Create a new session), choose a number to attach to an existing session, or enter `0` to drop into a standard login shell.
2. If creating a new session, press **Enter** to accept the auto-generated friendly name or enter a custom name.
3. To detach from a running session without terminating your work, press **`Ctrl+\`**.
