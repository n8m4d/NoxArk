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
  if [[ $1 == init ]]; then mkdir -p "$3"
  elif [[ $3 == fetch ]]; then
    local plugin
    for plugin in compress mount vcs-files smart-filter chmod smart-paste diff mactag; do
      mkdir -p "$2/$plugin.yazi"
      touch "$2/$plugin.yazi/main.lua"
    done
  elif [[ $3 == rev-parse ]]; then cat "$root/packages/yazi-plugins.rev"
  fi
}
bash noxark.sh desktop-plan >/dev/null
[[ ! -e $store ]]
desktop_install
first=$(readlink "$store/current")
[[ -x "$first/config/nx-ui" && -s "$first/config/zsh/.zshrc" && -x "$first/config/nx-media" && -x "$first/config/nx-keyboard" && -f "$first/config/share/applications/noxark-keyboard.desktop" ]]
[[ -f "$first/config/yazi/plugins/diff.yazi/main.lua" && ! -e "$first/config/yazi/plugins/mactag.yazi" ]]
desktop_install
[[ $(readlink "$store/current") == "$first" && ! -L $store/previous ]]
keyboard=us
if ( git(){ return 1; }; desktop_install ) 2>/dev/null; then exit 1; fi
[[ $(readlink "$store/current") == "$first" ]]
cmp "$first/assets/wallpaper.png" assets/wallpaper.png
for f in assets/wallpaper-*.png; do cmp "$first/$f" "$f"; done
cmp "$first/config/wallpaper.py" config/wallpaper.py
echo '-- local' > "$store/local.lua"
desktop_install
second=$(readlink "$store/current")
[[ $first != "$second" ]]
desktop_restore
[[ $(readlink "$store/current") == "$first" && -d "$second" ]]
[[ $(cat "$HOME/.config/hypr/hyprland.lua") == original && -f "$store/local.lua" ]]
if desktop_restore 2>/dev/null; then exit 1; fi
# Update refuses modified managed files, preserves local overrides and old versions.
echo '# user modification' >> "$first/config/nx-ui"
if desktop_install >/dev/null 2>&1; then exit 1; fi
[[ $(readlink "$store/current") == "$first" ]]
sed -i '$d' "$first/config/nx-ui"
desktop_verify_release "$first"
touch "$first/config/unexpected"
if desktop_install >/dev/null 2>&1; then exit 1; fi
unlink "$first/config/unexpected"
link="$first/config/yazi/plugins/diff.yazi"
original=$(readlink "$link")
unlink "$link"; ln -s "$HOME" "$link"
if desktop_install >/dev/null 2>&1; then exit 1; fi
unlink "$link"; ln -s "$original" "$link"
desktop_verify_release "$first"
# Deactivate/reactivate are reversible and leave files/packages alone.
desktop_deactivate
[[ ! -L $store/current && $(readlink "$store/disabled") == "$first" ]]
[[ -f "$store/local.lua" && -d "$second" ]]
if desktop_install >/dev/null 2>&1; then exit 1; fi
desktop_reactivate
[[ $(readlink "$store/current") == "$first" && ! -L $store/disabled ]]
# Refuse arbitrary link targets and concurrent writers.
ln -s "$HOME/.config" "$store/previous"
if desktop_restore >/dev/null 2>&1; then exit 1; fi
unlink "$store/previous"
( exec 8>"$store/.lock"; flock -n 8; if desktop_install >/dev/null 2>&1; then exit 1; fi )
# Pin mismatch must not activate a new release.
keyboard=es
if ( git(){ if [[ $1 == init ]]; then mkdir -p "$3"; elif [[ $3 == rev-parse ]]; then echo invalid; fi; }; desktop_install ) >/dev/null 2>&1; then exit 1; fi
[[ $(readlink "$store/current") == "$first" ]]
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
# A GUI override is outside the managed checksum and follows its release through rollback.
keyboard=$(cat "$first/keyboard")
printf 'es\n' > "$first/keyboard.override"
chmod 600 "$first/keyboard.override"
desktop_verify_release "$first"
[[ $(desktop_selected_keyboard) == es ]]
# Reinstall explicitly with the base identifier: even if source.id matches, do not retain a conflicting GUI selection.
# Restore mock git implementation after the prior negative test.
git() {
  if [[ $1 == init ]]; then mkdir -p "$3"
  elif [[ $3 == fetch ]]; then
    local plugin; for plugin in compress mount vcs-files smart-filter chmod smart-paste diff; do mkdir -p "$2/$plugin.yazi"; touch "$2/$plugin.yazi/main.lua"; done
  elif [[ $3 == rev-parse ]]; then cat "$root/packages/yazi-plugins.rev"; fi
}
desktop_install
changed=$(desktop_pointer current)
[[ $changed != "$first" && $(desktop_selected_keyboard) == "$keyboard" ]]
desktop_restore
[[ $(desktop_pointer current) == "$first" && $(desktop_selected_keyboard) == es ]]
echo 'OK · Plan, activación doble, restauración, archivos previos, dependencia ausente, JSON, Python y SVG'
