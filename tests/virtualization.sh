#!/usr/bin/env bash
# No vendor software, real sudo, package installation, kernel load or VM run.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
source lib/modules.sh
source lib/virtualization.sh
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
export HOME="$t/home" XDG_STATE_HOME="$t/state" XDG_CACHE_HOME="$t/home/.cache" TESTDIR="$t" TEST_SOURCE="$root"
mkdir -p "$HOME" "$t/mock"
cat(){ if [[ ${1:-} == */pkgbase ]]; then echo linux; else command cat "$@"; fi; }
pacman(){
 case $1 in
  -Qq) [[ $2 == linux || $2 == linux-lts || -e $TESTDIR/installed ]];;
  -Si) [[ $2 == extra/* || $2 == core/* ]];;
  -Q) echo 'mock 1';;
  *) return 9;;
 esac
}
sudo(){ printf '%s\n' "$*" >> "$t/sudo"; touch "$t/installed"; }
virt_preflight(){ return 0; }
[[ $(virt_headers | paste -sd ,) == 'core/linux-headers,core/linux-lts-headers' ]]
v=$(module_targets virtualization-vbox)
grep -Fxq extra/virtualbox <<< "$v"
grep -Fxq extra/virtualbox-host-dkms <<< "$v"
grep -Fxq extra/virtualbox-guest-iso <<< "$v"
grep -Fxq core/linux-lts-headers <<< "$v"
! grep -q linux-zen-headers <<< "$v"
if module_targets virtualization-vmware >/dev/null 2>&1; then exit 1; fi
module_install virtualization-vbox <<< n >/dev/null
[[ ! -e $t/sudo ]]
module_install virtualization-vbox <<< s >/dev/null
grep -Fxq 'pacman -Syu --needed extra/virtualbox extra/virtualbox-host-dkms extra/virtualbox-guest-iso extra/dkms core/base-devel core/linux-headers core/linux-lts-headers' "$t/sudo"
# Guard against accidental reintroduction of unsupported vendor installers.
[[ ! -e config/share/applications/noxark-vmware.desktop ]]
! grep -q '^vmware_install_bundle' lib/virtualization.sh
for app in virtualization virtualbox; do
 if command -v desktop-file-validate >/dev/null; then desktop-file-validate "config/share/applications/noxark-$app.desktop"; fi
done
echo 'OK · Headers dinámicos, confirmaciones, exclusión de VMware y paquetes simulados sin privilegios'
