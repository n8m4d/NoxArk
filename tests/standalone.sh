#!/usr/bin/env bash
# Real copies/symlinks and installed CLI; mock package manager, services and graphical entry points.
set -euo pipefail
cd "$(dirname "$0")/.."
source_root=$PWD
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
export HOME="$t/user home" XDG_DATA_HOME="$t/local data" XDG_STATE_HOME="$t/state" XDG_CONFIG_HOME="$t/config"
export PATH="$t/mock:$PATH"
unset DISPLAY WAYLAND_DISPLAY SSH_CONNECTION SSH_TTY NOXARK_HOME NOXARK_KB
mkdir -p "$HOME/NoxArk" "$t/mock"
cp -R "$source_root"/. "$HOME/NoxArk/"
echo personal > "$HOME/NoxArk/Notas.md"
cat > "$t/mock/sim" <<'MOCK'
#!/bin/bash
set -eu
case ${0##*/} in
 awk) if [[ ${!#} == /etc/os-release ]]; then echo arch; else exec /usr/bin/awk "$@"; fi ;;
 cat) if [[ ${1:-} == /proc/1/comm ]]; then echo systemd; else exec /usr/bin/cat "$@"; fi ;;
 pacman) case $1 in -Si|-Qq) exit 0;; -Q|-Qe) echo mock;; esac ;;
 git) if [[ $1 == init ]]; then mkdir -p "$3"; elif [[ $3 == fetch ]]; then for n in compress mount vcs-files smart-filter chmod smart-paste diff; do mkdir -p "$2/$n.yazi"; touch "$2/$n.yazi/main.lua"; done; elif [[ $3 == rev-parse ]]; then echo 2e0d8cf9084bc007b835fcf7c492a32736aa2ff9; fi ;;
 hyprland) [[ $1 == --config && -s $2 && $3 == --verify-config ]]; echo verified ;;
 start-hyprland) [[ $1 == -- && $2 == --config && -s $3 && -x $NOXARK_HOME/config/nx-ui && -f $YAZI_CONFIG_HOME/plugins/diff.yazi/main.lua ]]; echo "$NOXARK_KB" > "$HOME/launched";;
 systemctl)
  case $1 in
   is-active) if [[ ${!#} == firewalld.service && -e $HOME/firewall-on ]]; then exit 0; fi; [[ ${2:-} == --quiet ]] || echo inactive; exit 1 ;;
   is-enabled) [[ ${2:-} == --quiet ]] || echo disabled; exit 1 ;;
   list-unit-files) exit 0 ;;
   *) exit 1 ;;
  esac ;;
 sudo) [[ "$*" == 'systemctl enable --now firewalld.service' ]]; touch "$HOME/firewall-on" ;;
 firewall-config) echo gui ;;
 wofi) [[ $XDG_DATA_DIRS == "$NOXARK_HOME/config/share:"* && -f $NOXARK_HOME/config/share/applications/noxark-firewall.desktop ]]; echo menu ;;
 kitty) printf '%s\n' "$@" ;;
 xdg-user-dir) echo "$HOME/Documents" ;;
 *) exit 0 ;;
esac
MOCK
chmod +x "$t/mock/sim"
for n in awk cat pacman git sudo systemctl start-hyprland hyprland hyprctl kitty waybar swaybg fastfetch zsh python wofi yazi mako nvim firefox hyprlock hypridle code nm-connection-editor firewall-cmd firewall-config xdg-user-dir; do ln -s sim "$t/mock/$n"; done
cd "$HOME/NoxArk"
if [[ -n ${NOXARK_LEGACY_SOURCE:-} ]]; then
  bash "$NOXARK_LEGACY_SOURCE/noxark.sh" desktop-install --kb us-intl
else
  bash noxark.sh desktop-install --kb us-intl
fi
store="$XDG_DATA_HOME/noxark"
first=$(realpath "$store/current")
ctl="$HOME/.local/bin/noxarkctl"
if [[ -d $first/control ]]; then
  [[ -x $ctl && ! -e $first/control/.git && ! -e $first/control/Notas.md ]]
else
  [[ -n ${NOXARK_LEGACY_SOURCE:-} ]]
fi
bash noxark.sh desktop-update --kb es
second=$(realpath "$store/current")
[[ $first != "$second" && $(readlink "$store/controller") == "$second" ]]
# Reproduce rollback to a release whose source controller did not exist.
[[ ! -d $first/control ]] || mv "$first/control" "$t/legacy-control"
cd "$HOME"
mv "$HOME/NoxArk" "$t/original-checkout"
[[ ! -e $HOME/NoxArk ]]
[[ $("$ctl" --version) == "NoxArk $(<"$second/VERSION")" ]]
"$ctl" desktop-verify
"$ctl" desktop-start
[[ $(cat "$HOME/launched") == es ]]
"$ctl" modules | grep -F 'defense' > /dev/null
"$ctl" module-plan defense >/dev/null
"$ctl" desktop-deactivate
[[ ! -L $store/current && -L $store/disabled ]]
"$ctl" --version
"$ctl" desktop-reactivate
"$ctl" rollback
[[ $(realpath "$store/current") == "$first" && $(realpath "$store/controller") == "$second" ]]
"$ctl" desktop-start
[[ $(cat "$HOME/launched") == us-intl ]]
# Start all new UI checks directly from the newer installed release.
export NOXARK_HOME="$second"
export PATH="$second/config:$PATH"
unset XDG_DATA_DIRS
printf '#!/bin/bash\n[[ $XDG_DATA_DIRS == "$NOXARK_HOME/config/share:"* && -f $NOXARK_HOME/config/share/applications/noxark-firewall.desktop ]] && echo "$*"\n' > "$t/mock/python3"; chmod +x "$t/mock/python3"
[[ $(nx-ui menu) == *"$second/config/app_menu.py"* ]]
rm "$t/mock/python3"
grep -Fxq 'Exec=nx-ui firewall' "$second/config/share/applications/noxark-firewall.desktop"
if command -v desktop-file-validate >/dev/null; then desktop-file-validate "$second/config/share/applications/noxark-firewall.desktop"; fi
[[ $(nx-ui firewall) == *"$second/config/nx-firewall-setup"* ]]
[[ ! -e $HOME/firewall-on ]]
nx-firewall-setup <<< n >/dev/null
[[ ! -e $HOME/firewall-on ]]
[[ $(nx-firewall-setup <<< s | tail -n1) == gui && -e $HOME/firewall-on ]]
[[ $(nx-ui firewall) == gui ]]
[[ $(nx-ui notes) == *"$HOME/Documents/NoxArk/Notes.md"* && ! -e $HOME/NoxArk ]]
mkdir -p "$HOME/Documents/NoxArk"; echo earlier > "$HOME/Documents/NoxArk/Notas.md"
[[ $(nx-ui notes) == *"$HOME/Documents/NoxArk/Notas.md"* && $(cat "$HOME/Documents/NoxArk/Notas.md") == earlier ]]
[[ $(cat "$t/original-checkout/Notas.md") == personal ]]
# Reinstall same controller release from the installed source, not from the old checkout.
"$ctl" desktop-update --kb latam
"$ctl" desktop-start
[[ $(cat "$HOME/launched") == latam && ! -e $HOME/NoxArk ]]
echo 'OK · Instalación separada, carpeta original retirada, Wofi/firewall opt-in, rollback legado y mantenimiento independiente'
