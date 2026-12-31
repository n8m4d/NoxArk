#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d); trap 'rm -rf -- "$d"' EXIT
export HOME="$d" XDG_DATA_HOME="$d/data"
[[ $(bash noxark.sh desktop-plan | sed -n "1p") == *'Keyboard us-intl' ]]
for k in us-intl us latam es; do
 [[ $(bash noxark.sh desktop-plan --kb "$k" | sed -n "1p") == *"Keyboard $k" ]]
done
if bash noxark.sh desktop-plan --kb invalid >/dev/null 2>&1; then exit 1; fi
store="$XDG_DATA_HOME/noxark"; mkdir -p "$store/old"
echo 0.9.4 > "$store/old/VERSION"; touch "$store/old/managed.sha256"; echo latam > "$store/old/keyboard"; ln -s "$store/old" "$store/current"
[[ $(bash noxark.sh desktop-plan | sed -n "1p") == *'Keyboard latam' ]]
[[ $(bash noxark.sh desktop-plan --kb us-intl | sed -n "1p") == *'Keyboard us-intl' ]]
echo es > "$store/old/keyboard.override"
[[ $(bash noxark.sh desktop-plan | sed -n '1p') == *'Keyboard es' ]]
[[ $(bash noxark.sh desktop-plan --kb us-intl | sed -n '1p') == *'Keyboard us-intl' ]]
grep -Fq 'latam|es|us|us-intl' greeter/noxark-session
grep -Fxq 'Exec=nx-ui keyboard' config/share/applications/noxark-keyboard.desktop
grep -Fq 'A="menu"' config/hypr/hyprland.lua
grep -Fq 'app_menu.py' config/nx-ui
grep -Fq "'--show', 'dmenu', '--allow-images', '--prompt', 'Applications'" config/app_menu.py
echo 'OK · US International predeterminado, cuatro opciones, rechazo y preservación de la preferencia anterior'
