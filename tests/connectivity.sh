#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source lib/connectivity.sh
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
export HOME="$t" XDG_STATE_HOME="$t/state"
systemctl(){ case "$1" in is-enabled) echo disabled;return 1;;is-active) echo inactive;return 3;;esac; }
sudo(){ printf '%s\n' "$*" >> "$t/calls"; }
connectivity_setup <<< $'n\nn' >/dev/null
[[ ! -e $t/calls && ! -e $t/state ]]
connectivity_setup <<< $'s\nn' >/dev/null
[[ $(cat "$t/calls") == 'systemctl enable --now bluetooth.service' ]]
grep -Rq 'before_enabled=disabled' "$t/state"
echo 'OK · Activación Bluetooth explícita; Mullvad rechazado sin cambios'
