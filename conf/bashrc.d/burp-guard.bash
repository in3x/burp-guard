# ==============================================================================
# burp-guard.bash - Modular Shell Drop-in for ~/.bashrc.d/ or /etc/bash.bashrc.d/
# ==============================================================================

# 1. Update Prompt (PS1) if inside an active dtach session
if [[ -n "${DTACH_SESSION_NAME:-}" ]] && [[ "${PS1:-}" != "${DTACH_SESSION_NAME}: "* ]]; then
    PS1="${DTACH_SESSION_NAME}: ${PS1}"
fi

# 2. SSH Login Auto-Attachment Hook
# Only triggers on interactive shells outside an existing dtach session over SSH
if [[ $- == *i* ]] && [[ -z "${BURP_GUARD_ACTIVE:-${DTACH_ACTIVE:-}}" ]]; then
    if [[ -n "${SSH_CONNECTION:-}" || -n "${SSH_CLIENT:-}" ]]; then
        if command -v burp-guard >/dev/null 2>&1; then
            exec burp-guard
        fi
    fi
fi
