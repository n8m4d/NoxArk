#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
source lib/modules.sh
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home" XDG_STATE_HOME="$temp/state"
mkdir -p "$HOME"
pacman() {
 case $1 in
  -Si) [[ $2 != */"${MISS:-none}" ]];;
  -Qq) [[ -f $temp/installed ]];;
  -Q) if [[ -f $temp/installed ]]; then echo 'age 1'; else echo 'bash 1'; fi;;
 esac
}
sudo() {
 [[ $1 == pacman && $2 == -Syu && $3 == --needed ]]
 printf '%s\n' "$*" > "$temp/call"
 [[ ${FAIL:-0} == 0 ]] || return 8
 touch "$temp/installed"
}
awk -F '\t' '!/^#/ {if (NF!=4 || seen[$1 SUBSEP $3]++) exit 1; n[$1]++} END {if(length(n)!=9)exit 1}' packages/modules.tsv
[[ $(module_catalog | wc -l) == 125 ]]
[[ $(module_targets audit30 | wc -l) == 30 ]]
[[ $(module_targets audit70 | wc -l) == 70 ]]
[[ $(module_targets darkarc-network | wc -l) == 35 ]]
[[ $(module_targets darkarc-audit | wc -l) == 30 ]]
[[ $(module_targets darkarc-wireless | wc -l) == 14 ]]
[[ $(module_targets darkarc-forensics | wc -l) == 21 ]]
[[ $( (module_targets audit30; module_targets audit70) | sort -u | wc -l ) == 100 ]]
[[ $(module_targets defense | wc -l) == 5 ]]
[[ $(module_targets greeter) == extra/sddm ]]
[[ $(module_targets backup) == extra/restic ]]
if module_targets 'defense;evil' >/dev/null 2>&1; then exit 1; fi
if MISS=yara module_plan defense >/dev/null; then exit 1; fi
if MISS=yara module_install defense <<< s >/dev/null; then exit 1; fi
[[ ! -e $temp/call && ! -e $XDG_STATE_HOME ]]
module_install defense <<< n >/dev/null
module_install audit30 <<< n >/dev/null
[[ ! -e $temp/call && ! -e $XDG_STATE_HOME ]]
rc=0; FAIL=1 module_install privacy <<< s >/dev/null 2>&1 || rc=$?
[[ $rc -eq 8 && ! -e $temp/installed ]]
module_install privacy <<< s >/dev/null
grep -Fxq 'pacman -Syu --needed extra/keepassxc extra/age core/gnupg' "$temp/call"
grep -Rq 'pacman_exit=8' "$XDG_STATE_HOME"
grep -Rq 'verified=1' "$XDG_STATE_HOME"
echo 'OK · Catálogo, rechazo de módulo/paquete, cancelación, fallo pacman, inventario y validación'
