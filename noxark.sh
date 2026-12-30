#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$root/lib/base.sh"
source "$root/lib/desktop.sh"
(( $# <= 1 )) || { echo 'Usa un solo comando.' >&2; exit 2; }
case ${1:---help} in
  --version) printf 'NoxArk %s\n' "$(<"$root/VERSION")" ;;
  --help|-h) echo 'NoxArk · 0.2.2 · desktop-plan | desktop-deps | desktop-install | desktop-start | desktop-restore | --version | baseline (solo lectura) | --help' ;;
  desktop-plan) echo "Plugins de Yazi: https://github.com/yazi-rs/plugins"; echo "Destino $store" ; printf "%s\n" "${packages[@]}" ;;
  desktop-deps) baseline >/dev/null; desktop_packages ;;
  desktop-install|desktop-start|desktop-restore)
    baseline >/dev/null
    "desktop_${1#desktop-}" ;;
  baseline) baseline ;;
  *) echo "Comando no disponible en esta versión. Sin cambios." >&2; exit 2 ;;
esac
