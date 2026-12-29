#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for s in noxark.sh lib/base.sh bin/noxarkctl tests/check.sh; do bash -n "$s"; done
source lib/base.sh
compatible arch x86_64 systemd 1000 yes
for input in 'debian x86_64 systemd 1000 yes' 'arch aarch64 systemd 1000 yes' 'arch x86_64 runit 1000 yes' 'arch x86_64 systemd 0 yes' 'arch x86_64 systemd 1000 no'; do
  read -ra args <<< "$input"
  if compatible "${args[@]}"; then exit 1; fi
done
[[ $(bash bin/noxarkctl --version) == "NoxArk $(cat VERSION)" ]]
for cmd in install uninstall rollback update plan; do
  rc=0
  bash noxark.sh "$cmd" 2>/dev/null || rc=$?
  [[ $rc == 2 ]]
done
[[ $(tail -n+2 profiles/catalog.tsv | cut -f1 |sort -u|wc -l) == 4 ]]
[[ -s assets/NoxArk.png ]]
awk '!/^[a-z0-9-]+$/ || seen[$0]++ {exit 1}' packages/desktop.candidates
echo 'OK · Sintaxis, compatibilidad simulada, versión, comandos bloqueados, perfiles, logo y lista de escritorio'
