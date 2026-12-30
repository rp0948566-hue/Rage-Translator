#!/usr/bin/env bash
# Explicit, user-run laptop toolchain provisioning. Default is diagnostic only.
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
  "") exec python3 release/preflight.py ;;
  --install) ;;
  *) echo 'Usage: bash setup-ubuntu.sh [--install]' >&2; exit 2 ;;
esac
. /etc/os-release
if [[ "${ID:-}" != ubuntu ]]; then echo 'This installation path is for Ubuntu only.' >&2; exit 2; fi
command -v sudo >/dev/null || { echo 'An authorized Ubuntu administrator is required.' >&2; exit 1; }
echo 'Installing Ubuntu-distributed build dependencies using the configured signed repositories.'
sudo apt-get update
sudo apt-get install -y rustc cargo build-essential python3 nodejs openssl coreutils
python3 release/preflight.py
