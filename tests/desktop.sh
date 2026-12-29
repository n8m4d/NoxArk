#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
for f in lib/*.sh tests/*.sh config/nx-ui noxark.sh; do bash -n "$f"; done
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/mi usuario" XDG_DATA_HOME="$temp/datos locales"
mkdir -p "$HOME/.config/hypr"
echo original > "$HOME/.config/hypr/hyprland.lua"
source lib/desktop.sh
# Simula el repositorio externo sin usar la red ni ejecutar plugins.
git() {
  if [[ $1 == clone ]]; then
    local plugin
    for plugin in compress mount vcs-files smart-filter chmod smart-paste diff mactag; do
      mkdir -p "$5/$plugin.yazi"
      touch "$5/$plugin.yazi/main.lua"
    done
  else
    echo fixture
  fi
}
bash noxark.sh desktop-plan >/dev/null
[[ ! -e $store ]]
desktop_install
first=$(readlink "$store/current")
[[ -x "$first/config/nx-ui" && -s "$first/config/zsh/.zshrc" ]]
[[ -f "$first/config/yazi/plugins/diff.yazi/main.lua" && ! -e "$first/config/yazi/plugins/mactag.yazi" ]]
if ( git(){ return 1; }; desktop_install ) 2>/dev/null; then exit 1; fi
[[ $(readlink "$store/current") == "$first" ]]
cmp "$first/assets/wallpaper.png" assets/wallpaper.png
echo '-- local' > "$store/local.lua"
desktop_install
second=$(readlink "$store/current")
[[ $first != "$second" ]]
desktop_restore
[[ $(readlink "$store/current") == "$first" && -d "$second" ]]
[[ $(cat "$HOME/.config/hypr/hyprland.lua") == original && -f "$store/local.lua" ]]
if desktop_restore 2>/dev/null; then exit 1; fi
pacman(){ [[ $2 != */waybar ]]; }
sudo(){ touch "$temp/unexpected"; }
if desktop_packages 2>/dev/null; then exit 1; fi
[[ ! -e $temp/unexpected ]]
python3 - <<'PY'
import tomllib,json,ast,xml.etree.ElementTree as ET
from pathlib import Path
for f in Path("config").rglob("*.jsonc"): json.loads(f.read_text())
for f in Path("config/yazi").glob("*.toml"): tomllib.loads(f.read_text())
ast.parse(Path('config/dock/dock.py').read_text())
icons=list(Path("assets/icons").glob("*.svg"))
assert len(icons)==7
for f in icons: ET.parse(f)
PY
if command -v zsh >/dev/null; then zsh -n config/zsh/zshrc; fi
echo 'OK · Plan, activación doble, restauración, archivos previos, dependencia ausente, JSON, Python y SVG'
