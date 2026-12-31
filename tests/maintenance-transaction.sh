#!/usr/bin/env bash
# Runs the interactive updater in a mock PTY. Never touches system pacman or sudo.
set -euo pipefail
cd "$(dirname "$0")/.."
export SOURCE=$PWD
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
export HOME="$t/home" XDG_STATE_HOME="$t/state" TESTDIR="$t"
mkdir -p "$HOME" "$t/mock"
export PATH="$t/mock:$PATH"
cat > "$t/mock/cmd" <<'MOCK'
#!/bin/bash
set -eu
case ${0##*/} in
 findmnt) if [[ "$*" == *FSTYPE* ]]; then echo "${FS_TYPE:-btrfs}"; else echo /; fi ;;
 df) printf 'Filesystem 1024-blocks Used Available Capacity Mounted\nmock 40000000 10000000 %s 25%% /\n' "${ROOT_SPACE:-30000000}" ;;
 mountpoint) exit 1 ;;
 pacman) if [[ $1 == -Q ]]; then echo 'mock 1'; elif [[ $1 == -Qq && $2 == snap-pac ]]; then exit 1; else exit 2; fi ;;
 snapper|pacdiff) exit 0 ;;
 systemctl) [[ $1 == --failed ]] ;;
 sudo)
   printf '%s\n' "$*" >> "$TESTDIR/calls"
   case "$*" in
     'snapper -c root get-config') printf 'Key | Value\nSUBVOLUME | /\n' ;;
     'snapper -c root create --type pre --print-number --description NoxArk pre-update') [[ ${PRE_FAIL:-0} != 1 ]] || exit 9; echo 123 ;;
     'snapper -c root create --type post --pre-number 123 --print-number --description NoxArk post-update') echo 124 ;;
     'pacman -Syu') exit "${PAC_FAIL:-0}" ;;
     'pacdiff -o') echo /etc/example.pacnew ;;
     *) exit 99 ;;
   esac ;;
 *) exit 99 ;;
esac
MOCK
chmod +x "$t/mock/cmd"
for n in findmnt df mountpoint pacman snapper pacdiff systemctl sudo; do ln -s cmd "$t/mock/$n"; done
cat > "$t/run" <<'RUN'
#!/bin/bash
set -euo pipefail
source "$SOURCE/lib/maintenance.sh"
desktop_preflight(){ return 0; }
desktop_verify_config(){ return 0; }
maintenance_update
RUN
chmod +x "$t/run"
# If the testing sandbox has no PTY, report that limitation rather than bypassing it.
printf 'n\n' | script -qefc "$t/run" /dev/null > "$t/cancel" 2>&1 || { cat "$t/cancel"; exit 1; }
[[ ! -e $t/calls ]]
printf 's\n' | script -qefc "$t/run" /dev/null > "$t/success" 2>&1 || { cat "$t/success"; exit 1; }
grep -Fxq 'pacman -Syu' "$t/calls"
grep -Fxq 'snapper -c root create --type post --pre-number 123 --print-number --description NoxArk post-update' "$t/calls"
grep -RhFxq 'snapshot_pre=123' "$XDG_STATE_HOME/noxark/maintenance/transactions"
grep -RhFxq 'snapshot_post=124' "$XDG_STATE_HOME/noxark/maintenance/transactions"
rm "$t/calls"
if printf 's\n' | PRE_FAIL=1 script -qefc "$t/run" /dev/null > "$t/fail" 2>&1; then exit 1; fi
! grep -Fxq 'pacman -Syu' "$t/calls"
rm "$t/calls"
printf 's\nn\n' | FS_TYPE=ext4 script -qefc "$t/run" /dev/null > "$t/manual-cancel" 2>&1
[[ ! -e $t/calls ]]
if printf 's\n' | ROOT_SPACE=100 script -qefc "$t/run" /dev/null > "$t/space" 2>&1; then exit 1; fi
[[ ! -e $t/calls ]]
if printf 's\n' | PAC_FAIL=7 script -qefc "$t/run" /dev/null > "$t/pkg-fail" 2>&1; then exit 1; fi
grep -Fxq 'pacman -Syu' "$t/calls"
! grep -Fxq 'pacdiff -o' "$t/calls"
grep -RhFxq 'pacman_exit=7' "$XDG_STATE_HOME/noxark/maintenance/transactions"
echo 'OK · PTY simulada: cancelación, mínimo de espacio, snapshot pre/post, fallo snapshot y fallo pacman'
