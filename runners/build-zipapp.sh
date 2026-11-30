#!/usr/bin/env bash
# ==============================================================================
# build-zipapp.sh
# Builds the standalone burp-guard.pyz executable zipapp
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

OUTPUT_FILE="${1:-${REPO_DIR}/dist/burp-guard.pyz}"

mkdir -p "$(dirname "${OUTPUT_FILE}")"

STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "${STAGE_DIR}"' EXIT

cp -r "${REPO_DIR}/src/burp_guard" "${STAGE_DIR}/"

echo "==> Building standalone zipapp: ${OUTPUT_FILE}"
python3 -m zipapp \
    "${STAGE_DIR}" \
    -o "${OUTPUT_FILE}" \
    --python "/usr/bin/env python3" \
    --main "burp_guard.cli:main"

chmod 0755 "${OUTPUT_FILE}"
echo "[OK] Built executable zipapp: ${OUTPUT_FILE}"
"${OUTPUT_FILE}" --version
