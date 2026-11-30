#!/usr/bin/env bash
# ==============================================================================
# deploy.sh - Installer for burp-guard
# Follows zed-standards for root (/opt + /usr/local/bin) and user (~/.local) modes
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
    PROFILE_D="/etc/profile.d/burp-guard.sh"

    echo ""
    echo " Target Hierarchy (System Mode):"
    echo "   Package Home:    ${OPT_HOME}"
    echo "   Executables:     ${OPT_BIN}"
    echo "   Zipapp Binary:   ${OPT_LIB}/burp-guard.pyz"
    echo "   Global Symlink:  ${GLOBAL_BIN} -> ${OPT_BIN}/burp-guard"
    echo "   Shell Drop-in:   ${PROFILE_D}"
    echo ""

    install -d -m 0755 "${OPT_BIN}"
    install -d -m 0755 "${OPT_LIB}"
    install -m 0755 "${REPO_DIR}/dist/burp-guard.pyz" "${OPT_LIB}/burp-guard.pyz"
    ln -sf "${OPT_LIB}/burp-guard.pyz" "${OPT_BIN}/burp-guard"

    install -d -m 0755 /usr/local/bin
    ln -sf "${OPT_BIN}/burp-guard" "${GLOBAL_BIN}"

    # Install system-wide shell profile drop-in
    install -m 0644 "${REPO_DIR}/conf/bashrc.d/burp-guard.bash" "${PROFILE_D}"

    # Restore SELinux contexts on RHEL/CentOS if active
    if command -v selinuxenabled >/dev/null 2>&1 && selinuxenabled; then
        if command -v restorecon >/dev/null 2>&1; then
            echo "-> Restoring SELinux security contexts on ${OPT_HOME}..."
            restorecon -Rv "${OPT_HOME}" >/dev/null 2>&1 || true
        fi
    fi

    echo "[OK] System installation complete."
    echo "     Command: ${GLOBAL_BIN}"
    echo "     Active for all SSH sessions on next login."

else
    # User Mode (Non-Root)
    USER_BIN="${HOME}/.local/bin"
    BASHRC_D="${HOME}/.bashrc.d"
    DROPIN="${BASHRC_D}/burp-guard.bash"

    echo ""
    echo " Target Hierarchy (User Mode):"
    echo "   Executable:     ${USER_BIN}/burp-guard"
    echo "   Shell Drop-in:  ${DROPIN}"
    echo ""

    install -d -m 0755 "${USER_BIN}"
    install -m 0755 "${REPO_DIR}/dist/burp-guard.pyz" "${USER_BIN}/burp-guard"

    mkdir -p "${BASHRC_D}"
    cp "${REPO_DIR}/conf/bashrc.d/burp-guard.bash" "${DROPIN}"
    chmod 0644 "${DROPIN}"

    # Check if ~/.bashrc loads ~/.bashrc.d
    if [[ -f "${HOME}/.bashrc" ]] && ! grep -q '\.bashrc\.d' "${HOME}/.bashrc"; then
        echo "===================================================================="
        echo " [NOTICE] Enable modular ~/.bashrc.d configuration directory?"
        echo "===================================================================="
        echo " Why:     burp-guard hooks into SSH logins via ~/.bashrc.d/."
        echo " Benefit: Keeps ~/.bashrc clean while loading modular environment drop-ins."
        echo " Proposed addition to ~/.bashrc:"
        echo ""
        echo '   # Source ~/.bashrc.d drop-ins'
        echo '   if [ -d ~/.bashrc.d ]; then'
        echo '       for rc in ~/.bashrc.d/*; do'
        echo '           [ -f "$rc" ] && . "$rc"'
        echo '       done'
        echo '       unset rc'
        echo '   fi'
        echo "===================================================================="
        read -rp "Append this loader block to ~/.bashrc now? [y/N]: " confirm_bashrc
        if [[ "$confirm_bashrc" =~ ^[Yy]$ ]]; then
            cat <<'EOF' >> "${HOME}/.bashrc"

# Source ~/.bashrc.d drop-ins
if [ -d ~/.bashrc.d ]; then
    for rc in ~/.bashrc.d/*; do
        [ -f "$rc" ] && . "$rc"
    done
    unset rc
fi
EOF
            echo "[+] Updated ~/.bashrc successfully."
        else
            echo "[-] Skipped updating ~/.bashrc. To enable manually, add to ~/.bashrc:"
            echo '    [ -d ~/.bashrc.d ] && for rc in ~/.bashrc.d/*; do [ -f "$rc" ] && . "$rc"; done'
        fi
    fi

    echo "[OK] User installation complete."
    echo "     Executable: ${USER_BIN}/burp-guard"
    echo "     Run 'source ~/.bashrc' or reconnect via SSH to activate."
fi
