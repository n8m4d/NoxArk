#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 1000 && $(id -un) == noxark-live && -t 0 && $(tty) == /dev/tty1 && -z ${WAYLAND_DISPLAY:-} && -z ${DISPLAY:-} && -z ${SSH_CONNECTION:-} ]] || exit 1
# Archiso may copy the squashfs into RAM and unmount/remove bootmnt.
# Verify the actual live root and its ephemeral writable backing, not just a USB mount.
live_root_is_ephemeral() {
    local mounts cowspace copytoram bootmnt root_options ro_options
    grep -Eq '(^|[[:space:]])archisobasedir=noxark([[:space:]]|$)' /proc/cmdline || return 1
    # Read the kernel mount table without trying to stat root-only directories.
    mounts=$(findmnt -rn -o TARGET,FSTYPE,OPTIONS) || return 1
    root_options=$(awk '$1=="/" && $2=="overlay" {print $3}' <<<"$mounts")
    ro_options=$(awk '$1=="/run/archiso/airootfs" && $2=="squashfs" {print $3}' <<<"$mounts")
    cowspace=$(awk '$1=="/run/archiso/cowspace" {print $2}' <<<"$mounts")
    copytoram=$(awk '$1=="/run/archiso/copytoram" {print $2}' <<<"$mounts")
    bootmnt=$(awk '$1=="/run/archiso/bootmnt" {print $2}' <<<"$mounts")
    [[ ,$ro_options, == *,ro,* && $cowspace == tmpfs ]] || return 1
    [[ ,$root_options, == *,lowerdir=/run/archiso/airootfs,* ]] || return 1
    [[ ,$root_options, == *,upperdir=/run/archiso/cowspace/*,* ]] || return 1
    [[ -n $bootmnt || $copytoram == tmpfs ]]
}
live_root_is_ephemeral || { echo 'NoxArk Live root verification failed; no graphical session started.'; exit 1; }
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
# Package font caches in a rootless image can be stale for the live UID.
# Refresh the ordinary user's cache before Waybar/GTK/Kitty start.
if ! fc-match -f '%{family}\n' 'CaskaydiaMono Nerd Font' | grep -Fq 'CaskaydiaMono Nerd Font'; then
    fc-cache -f || echo 'Warning: could not refresh user font cache.'
fi

echo 'NoxArk Alpha live preview. No installer, kernel updates, snapshots or host disk changes are enabled. All live changes are ephemeral.'
# Explicit login only; no root desktop or installer. A stopped compositor returns to local tty.
exec start-hyprland -- --config "$profile/config/hypr/hyprland.lua"
