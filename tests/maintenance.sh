#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
bash -n lib/maintenance.sh config/nx-maintenance config/nx-maintenance-terminal
grep -Fq 'M="maintenance"' config/hypr/hyprland.lua
grep -Fq 'SUPER + SHIFT + M",hl.dsp.exec_cmd("nx-ui profile")' config/hypr/hyprland.lua
grep -Fxq 'Exec=nx-ui maintenance' config/share/applications/noxark-maintenance.desktop
if command -v desktop-file-validate >/dev/null; then desktop-file-validate config/share/applications/noxark-maintenance.desktop; fi
python3 - <<'PY'
import json, ast
from pathlib import Path
j=json.loads(Path("config/waybar/config.jsonc").read_text())
assert "custom/maintenance" in j["modules-right"]
assert j["custom/maintenance"]["on-click"]=="nx-ui maintenance"
for p in ("maintenance_core.py","maintenance_gui.py"):
    ast.parse(Path("config",p).read_text())
PY
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
export HOME="$t/home" XDG_STATE_HOME="$t/state" XDG_DATA_HOME="$t/data" NOXARK_HOME="$root"
mkdir -p "$HOME" "$t/bin"
export PATH="$t/bin:$PATH"
for n in sudo kitty python3; do
  # Use a real Python for this shell test's package parsing above, only mock UI launch below.
  printf '#!/bin/bash\nprintf "%%s\\n" "$*"; echo "%s" >> "$HOME/calls"\n' "$n" > "$t/bin/$n"
  chmod +x "$t/bin/$n"
done
source lib/maintenance.sh
# No root command if launched from a pipe or SSH.
if maintenance_update <<< s >/dev/null 2>&1; then exit 1; fi
[[ ! -e $HOME/calls ]]
[[ $(bash config/nx-ui maintenance) == *maintenance_gui.py* ]]
[[ $(bash config/nx-ui maintenance-update) == *nx-maintenance-terminal*update ]]
echo 'OK · Entradas de usuario, Wofi, Waybar, atajos, actualización no interactiva rechazada'
