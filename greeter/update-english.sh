#!/usr/bin/env bash
# Translate recognized display labels only; preserve the installed theme and authentication logic.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
sha256sum -c --quiet --strict SHA256SUMS
((EUID != 0)) || { echo 'Run as a regular user, without sudo.' >&2; exit 1; }
[[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} ]] || { echo 'Use a local interactive terminal.' >&2; exit 1; }
case "${1:-}" in
 '') action=apply ;;
 --restore) action=restore ;;
 *) echo 'Usage: bash greeter/update-english.sh [--restore]' >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || exit 2
sudo python3 "$root/greeter/translate-installed.py" "$action"
