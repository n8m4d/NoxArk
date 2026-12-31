#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/home" NOXARK_HOME="$tmp" XDG_STATE_HOME="$tmp/state" PATH="$tmp:$PATH"
mkdir -p "$HOME"
cp -R config "$tmp/"
cp profiles/catalog.tsv "$tmp/config/"
for app in nx-profile nx-ui; do cp "config/$app" "$tmp/"; chmod 700 "$tmp/$app"; done
printf '#!/bin/bash\necho "$*" >> "$HOME/modes"\nexit "${FAIL:-0}"\n' > "$tmp/makoctl"
printf '#!/bin/bash\necho "$*"\n' > "$tmp/kitty"
chmod +x "$tmp/makoctl" "$tmp/kitty"
printf '#!/bin/bash\necho "$HOME/Documents"\n' > "$tmp/xdg-user-dir"; chmod +x "$tmp/xdg-user-dir"
[[ $(nx-profile get) == work ]]
for i in {1..3}; do
 for mode in audit defense teaching work; do
  nx-profile set "$mode" >/dev/null
  [[ $(nx-profile get) == "$mode" ]]
  case $mode in
    work) [[ $(nx-ui action) == *Notas.md ]];;
    audit) [[ $(nx-ui action) == *Evidencias && $(stat -c %a "$HOME/Documents/NoxArk/Evidencias") == 700 ]];;
    defense) [[ $(nx-ui action) == *btop ]];;
    teaching) [[ $(nx-ui action) == *font_size=18* ]];;
  esac
 done
done
if nx-profile set invalid 2>/dev/null || FAIL=1 nx-profile set teaching 2>/dev/null; then exit 1; fi
[[ $(nx-profile label) == Trabajo ]]
echo 'OK · 12 cambios de perfil, acciones, rechazo de valores inválidos y fallo simulado de Mako'
