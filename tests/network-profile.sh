#!/usr/bin/env bash
# Opt-in: pinned upstream fetch + real user-local deployment. No sudo, no GUI.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
testhome=$(mktemp -d)
trap 'rm -rf -- "$testhome"' EXIT
export HOME="$testhome/home" XDG_DATA_HOME="$testhome/data"
mkdir "$HOME"
source lib/desktop.sh
keyboard=latam
desktop_install
first=$(desktop_pointer current)
[[ $(cat "$first/plugins.rev") == $(cat packages/yazi-plugins.rev) ]]
desktop_verify_release "$first"
desktop_install
[[ $(desktop_pointer current) == "$first" ]]
desktop_deactivate
desktop_reactivate
desktop_verify_release "$(desktop_pointer current)"
echo 'OK · Descarga real de revisión exacta, instalación local, verificación y recuperación'
