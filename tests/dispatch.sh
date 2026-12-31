#!/usr/bin/env bash
# Prueba el comando público sin invocar el gestor de paquetes del equipo.
set -euo pipefail
cd "$(dirname "$0")/.."
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
mkdir -p "$fixture/lib" "$fixture/packages" "$fixture/bin"
cp noxark.sh "$fixture/"
cp lib/inspect.sh lib/desktop.sh lib/modules.sh lib/connectivity.sh lib/maintenance.sh lib/virtualization.sh "$fixture/lib/"
printf 'baseline() { return 0; }\n' > "$fixture/lib/base.sh"
printf 'kitty\nyazi\n' > "$fixture/packages/desktop.candidates"
printf '#!/bin/bash\ncase "$1" in -Si) [[ $2 == extra/* ]];; -Q|-Qq) echo mock;; *) exit 1;; esac\n' > "$fixture/bin/pacman"
printf '#!/bin/bash\necho "$*"\n' > "$fixture/bin/sudo"
chmod +x "$fixture/bin/"*
unset -f desktop_deps sudo pacman || true
result=$(HOME="$fixture" XDG_STATE_HOME="$fixture/state" XDG_DATA_HOME="$fixture/data" PATH="$fixture/bin:$PATH" bash "$fixture/noxark.sh" desktop-deps)
[[ $result == 'pacman -Syu --needed extra/kitty extra/yazi' ]]
echo 'OK · desktop-deps → pacman simulado'
