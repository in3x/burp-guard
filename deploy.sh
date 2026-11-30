#!/usr/bin/env bash
# ==============================================================================
# deploy.sh - Installer for burp-guard
# Follows zed-standards for root (/opt + /usr/local/bin) and user (~/.local) modes
#
# IMPORTANT:
#   This installer NEVER modifies remote shell startup files (~/.bashrc or /etc/profile.d).
#   This guarantees zero interference with remote IDE proxies (Zed, VS Code Remote-SSH).
#   Invocation is triggered on the client side via ~/.ssh/config RemoteCommand.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${SCRIPT_DIR}"

echo "===================================================================="
echo " burp-guard Deployment"
echo "===================================================================="

# 1. Dependency Check
if ! command -v dtach >/dev/null 2>&1; then
    echo "[-] Notice: 'dtach' is not installed."
    if [[ $EUID -eq 0 ]]; then
        if command -v apt-get >/dev/null 2>&1; then
            echo "    Installing dtach via apt-get..."
            apt-get update -qq && apt-get install -y dtach
        elif command -v dnf >/dev/null 2>&1; then
            echo "    Installing dtach via dnf..."
            dnf install -y dtach
        fi
    else
        echo "    Please install dtach via your package manager:"
        echo "      Ubuntu/Debian: sudo apt-get install -y dtach"
        echo "      RHEL/CentOS:   sudo dnf install -y dtach"
    fi
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "[-] Error: python3 (>= 3.9) is required." >&2
    exit 1
fi

# 2. Build standalone zipapp
echo "-> Building standalone executable zipapp..."
"${REPO_DIR}/runners/build-zipapp.sh" "${REPO_DIR}/dist/burp-guard.pyz"

# 3. Installation Execution
if [[ $EUID -eq 0 ]]; then
    # System Mode (Root / Sudo)
    OPT_HOME="/opt/burp-guard"
    OPT_BIN="${OPT_HOME}/bin"
    OPT_LIB="${OPT_HOME}/libexec"
    GLOBAL_BIN="/usr/local/bin/burp-guard"

    echo ""
    echo " Target Hierarchy (System Mode):"
    echo "   Package Home:    ${OPT_HOME}"
    echo "   Executables:     ${OPT_BIN}"
    echo "   Zipapp Binary:   ${OPT_LIB}/burp-guard.pyz"
    echo "   Global Symlink:  ${GLOBAL_BIN} -> ${OPT_BIN}/burp-guard"
    echo ""

    install -d -m 0755 "${OPT_BIN}"
    install -d -m 0755 "${OPT_LIB}"
    install -m 0755 "${REPO_DIR}/dist/burp-guard.pyz" "${OPT_LIB}/burp-guard.pyz"
    ln -sf "${OPT_LIB}/burp-guard.pyz" "${OPT_BIN}/burp-guard"

    install -d -m 0755 /usr/local/bin
    ln -sf "${OPT_BIN}/burp-guard" "${GLOBAL_BIN}"

    # Restore SELinux contexts on RHEL/CentOS if active
    if command -v selinuxenabled >/dev/null 2>&1 && selinuxenabled; then
        if command -v restorecon >/dev/null 2>&1; then
            echo "-> Restoring SELinux security contexts on ${OPT_HOME}..."
            restorecon -Rv "${OPT_HOME}" >/dev/null 2>&1 || true
        fi
    fi

    echo "[OK] System installation complete."
    echo "     Installed binary: ${GLOBAL_BIN}"

else
    # User Mode (Non-Root)
    USER_BIN="${HOME}/.local/bin"

    echo ""
    echo " Target Hierarchy (User Mode):"
    echo "   Executable:     ${USER_BIN}/burp-guard"
    echo ""

    install -d -m 0755 "${USER_BIN}"
    install -m 0755 "${REPO_DIR}/dist/burp-guard.pyz" "${USER_BIN}/burp-guard"

    echo "[OK] User installation complete."
    echo "     Installed binary: ${USER_BIN}/burp-guard"
fi

echo ""
echo "===================================================================="
echo " Client-Side Activation Instructions (~/.ssh/config)"
echo "===================================================================="
echo " To automatically trigger burp-guard on login WITHOUT breaking"
echo " remote IDE proxies (like Zed), add this to your local ~/.ssh/config:"
echo ""
echo "   Host $(hostname -s)"
echo "       RequestTTY force"
echo "       RemoteCommand burp-guard"
echo ""
echo " See conf/ssh-config.example for more details."
echo "===================================================================="
