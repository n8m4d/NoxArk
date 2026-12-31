#!/usr/bin/env bash
# Mock loginctl and the user service manager; never start a real service or grant access.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
export HOME="$t/home" XDG_STATE_HOME="$t/state" XDG_DATA_HOME="$t/data" NOXARK_HOME="$root" AUTH_MOCK="$t"
mkdir -p "$HOME" "$t/bin"
export PATH="$t/bin:$PATH" WAYLAND_DISPLAY=wayland-test XDG_SESSION_ID=old XDG_CURRENT_DESKTOP=Hyprland HYPRLAND_INSTANCE_SIGNATURE=test
unset SSH_CONNECTION SSH_TTY
cat > "$t/bin/mock" <<'MOCK'
#!/bin/bash
set -eu
case ${0##*/} in
 loginctl)
   if [[ $1 == show-user ]]; then echo cur; exit 0; fi
   [[ $1 == show-session ]]
   session=$2; prop=${3#--property=}
   if [[ $session == self ]]; then [[ ${NO_SELF:-0} == 0 ]] || exit 1; session=cur; fi
   case $prop in
    Id) echo "$session";;
    User) echo "$UID";;
    Active) if [[ $session == old ]]; then echo "${OLD_ACTIVE:-no}"; else echo yes; fi;;
    Remote) echo "${REMOTE:-no}";;
    *) exit 1;;
   esac ;;
 systemctl)
   if [[ $1 == --user ]]; then
      shift
      case $1 in
       show-environment) printf 'XDG_SESSION_ID=%s\n' "${MANAGER_SID:-old}";;
       import-environment)
        [[ $XDG_SESSION_ID == cur ]]
        [[ "$*" == *XDG_SESSION_ID* && "$*" == *WAYLAND_DISPLAY* && "$*" != *SECRET* ]]
        echo "import:$XDG_SESSION_ID" >> "$AUTH_MOCK/calls";;
       is-active)
        state=$(cat "$AUTH_MOCK/agent" 2>/dev/null || echo failed)
        if [[ $2 != --quiet ]]; then echo "$state"; fi
        [[ $state == active ]];;
       reset-failed|start|restart)
        [[ $2 == hyprpolkitagent.service ]]
        printf '%s\n' "$1" >> "$AUTH_MOCK/calls"
        if [[ $1 != reset-failed ]]; then echo active > "$AUTH_MOCK/agent"; fi;;
       *) exit 99;;
      esac
   else
      [[ $1 == is-active ]] || exit 99
      echo inactive; exit 3
   fi ;;
 dbus-update-activation-environment)
   [[ "$*" == *XDG_SESSION_ID* && $XDG_SESSION_ID == cur && "$*" != *SECRET* ]];echo dbus >> "$AUTH_MOCK/calls";;
 btrfs-assistant|timeshift-launcher|firewall-config|nm-connection-editor|blueman-manager)
   [[ $EUID != 0 ]]; echo "rootless ${0##*/}";;
 notify-send) exit 0;;
 pkaction) [[ $1 == --action-id ]];;
 sudo|pkexec) echo "forbidden" >> "$AUTH_MOCK/calls";exit 99;;
 *) exit 99;;
esac
MOCK
chmod +x "$t/bin/mock"
for n in loginctl systemctl dbus-update-activation-environment btrfs-assistant timeshift-launcher firewall-config nm-connection-editor blueman-manager notify-send pkaction sudo pkexec; do ln -s mock "$t/bin/$n"; done
export SECRET=DO_NOT_IMPORT
auth(){ bash config/nx-auth "$@"; }
auth ensure
grep -Fxq import:cur "$t/calls"
grep -Fxq reset-failed "$t/calls"
grep -Fxq start "$t/calls"
grep -Fxq dbus "$t/calls"
: > "$t/calls"
[[ $(MANAGER_SID=cur auth launch btrfs-assistant) == 'rootless btrfs-assistant' ]]
! grep -Exq 'start|restart|forbidden' "$t/calls"
: > "$t/calls"
auth ensure
grep -Fxq restart "$t/calls" # previous inactive session
: > "$t/calls"
if OLD_ACTIVE=yes auth ensure >/dev/null 2>&1; then exit 1; fi
[[ ! -s $t/calls ]]
[[ $(OLD_ACTIVE=yes auth launch btrfs-assistant) == 'rootless btrfs-assistant' ]]
[[ ! -s $t/calls ]]
if REMOTE=yes auth ensure >/dev/null 2>&1; then exit 1; fi
if SSH_CONNECTION=remote auth ensure >/dev/null 2>&1; then exit 1; fi
[[ ! -s $t/calls ]]
NO_SELF=1 XDG_SESSION_ID='' MANAGER_SID=cur auth ensure
grep -Fxq import:cur "$t/calls"
[[ $(auth status) == *'org.btrfsassistant.manage: registrada'* ]]
if auth launch /bin/sh 2>/dev/null; then exit 1; fi
! grep -Fxq forbidden "$t/calls"
# Entrypoints use the helper without privilege and expose the diagnostic.
grep -Fq 'nx-auth" launch btrfs-assistant' config/nx-ui
grep -Fq 'nx-auth"),"launch",app' config/nx-guard
grep -Fq 'Diagnóstico de autenticación' config/maintenance_gui.py
echo 'OK · Sesión local validada, XDG_SESSION_ID importado, recuperación del agente, sesión ajena intacta y GUI sin privilegios.'
