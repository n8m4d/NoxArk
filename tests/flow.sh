#!/usr/bin/env bash
# Prueba integral sin red, sin equipo gráfico y sin privilegios.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export HOME="$d" PATH="$d/bin:$PATH" XDG_DATA_HOME="$d/data" XDG_STATE_HOME="$d/state" XDG_CONFIG_HOME="$d/config"
unset SSH_CONNECTION WAYLAND_DISPLAY DISPLAY
mkdir "$d/bin"
cat > "$d/bin/sim" <<'SIM'
#!/bin/bash
set -eu
case ${0##*/} in
 awk) if [[ ${!#} == /etc/os-release ]]; then echo arch; else exec /usr/bin/awk "$@"; fi ;;
 cat) if [[ ${1:-} == /proc/1/comm ]]; then echo systemd; else exec /usr/bin/cat "$@"; fi ;;
 pacman) case $1 in -Qq) [[ -e $HOME/packages ]];; -Q) echo mock;; -Si) [[ $2 != */"${MISS:-none}" ]];; esac ;;
 sudo) [[ $1 == pacman && $2 == -Syu && $3 == --needed ]]; [[ ${DENY:-0} == 0 ]] || exit 7; touch "$HOME/packages" ;;
 git) if [[ $1 == init ]]; then mkdir -p "$3"; elif [[ $3 == fetch ]]; then for n in compress mount vcs-files smart-filter chmod smart-paste diff; do mkdir -p "$2/$n.yazi"; touch "$2/$n.yazi/main.lua"; done; elif [[ $3 == rev-parse ]]; then echo 2e0d8cf9084bc007b835fcf7c492a32736aa2ff9; fi ;;
 hyprland) [[ $1 == --config && $3 == --verify-config && $NOXARK_KB == us-intl ]]; echo verified > "$HOME/verified";;
 start-hyprland) [[ $1 == -- && $2 == --config && -s $3 && -s $NOXARK_HOME/config/zsh/.zshrc && -x $NOXARK_HOME/config/nx-profile && -f $YAZI_CONFIG_HOME/plugins/diff.yazi/main.lua ]]; echo "$NOXARK_KB" > "$HOME/launched";;
esac
SIM
chmod +x "$d/bin/sim"
for n in awk cat pacman sudo systemctl git start-hyprland hyprland hyprctl kitty waybar swaybg fastfetch wofi yazi mako nvim firefox hyprlock hypridle code nm-connection-editor; do ln -s sim "$d/bin/$n"; done
if MISS=yazi bash noxark.sh plan >/dev/null; then exit 1; fi
bash noxark.sh install --kb es <<< n >/dev/null
[[ ! -e $HOME/packages && ! -e $XDG_DATA_HOME ]]
rc=0; DENY=1 bash noxark.sh install --kb us-intl <<< s >/dev/null 2>&1 || rc=$?
[[ $rc == 7 && ! -e $HOME/launched && ! -e $XDG_DATA_HOME ]]
bash noxark.sh install --kb us-intl <<< s >/dev/null
[[ -e $HOME/packages && $(cat "$HOME/launched") == us-intl ]]
bash noxark.sh desktop-verify >/dev/null
[[ -f "$HOME/verified" ]]
echo 'OK · Plan, paquete ausente, cancelación y recorrido completo simulado'
