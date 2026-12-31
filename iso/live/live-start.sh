#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 1000 && $(id -un) == noxark-live && -t 0 && $(tty) == /dev/tty1 && -z ${WAYLAND_DISPLAY:-} && -z ${DISPLAY:-} && -z ${SSH_CONNECTION:-} ]] || exit 1
mountpoint -q /run/archiso/bootmnt || { echo 'Not booted from verified live media.'; exit 1; }
[[ $HOME == /home/noxark-live && -d $HOME && ! -L $HOME ]] || exit 1
umask 077
store="$HOME/.local/share/noxark"
profile="$store/live-profile"
source=/usr/share/noxark-live/profile
(cd "$source" && sha256sum --quiet -c PROFILE.sha256) || { echo 'Live profile integrity verification failed.'; exit 1; }
mkdir -p "$store"
[[ ! -L $store && ! -L $profile ]] || exit 1
if [[ ! -d $profile ]]; then
    stage=$(mktemp -d "$store/.live.XXXXXX")
    trap 'rm -rf -- "$stage"' EXIT
    cp -R -- "$source/." "$stage/"
    (cd "$stage" && sha256sum --quiet -c PROFILE.sha256)
    chmod u+x "$stage/config/"nx-*
    cp -- "$stage/config/zsh/zshrc" "$stage/config/zsh/.zshrc"
    mv -- "$stage" "$profile"; trap - EXIT
fi
export NOXARK_HOME="$profile" NOXARK_KB=us-intl NOXARK_LIVE=1
export XDG_DATA_DIRS="$profile/config/share:/usr/local/share:/usr/share"
export XDG_CONFIG_DIRS="$profile/config:$profile/config/xdg:/etc/xdg"
export YAZI_CONFIG_HOME="$profile/config/yazi"
export PATH="$profile/config:/usr/local/bin:/usr/bin"
source "$profile/config/session-theme.sh"
echo 'NoxArk Alpha live preview. No installer, kernel updates, snapshots or host disk changes are enabled. All live changes are ephemeral.'
# Explicit login only; no root desktop or installer. A stopped compositor returns to local tty.
exec start-hyprland -- --config "$profile/config/hypr/hyprland.lua"
