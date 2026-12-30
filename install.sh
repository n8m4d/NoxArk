#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if (( EUID == 0 )); then
  echo 'Entra con tu usuario normal y ejecuta bash install.sh sin sudo.' >&2
  exit 3
fi
if [[ -n ${WAYLAND_DISPLAY:-} || -n ${DISPLAY:-} || -n ${SSH_CONNECTION:-} ]]; then
  echo 'Usa una consola local libre (TTY) para iniciar Hyprland.' >&2
  exit 3
fi
command -v sudo >/dev/null || { echo 'Falta sudo.' >&2; exit 3; }
echo '1/4 · Verificación del proyecto y del sistema'
sha256sum --check --quiet SHA256SUMS
bash noxark.sh baseline >/dev/null
bash tests/check.sh
bash tests/dispatch.sh
echo '2/4 · Dependencias de los repositorios oficiales'
bash noxark.sh desktop-plan
bash noxark.sh desktop-deps
echo '3/4 · Prueba y activación del perfil'
bash tests/desktop.sh
bash tests/shortcuts.sh
bash noxark.sh desktop-install
echo '4/4 · Iniciando Hyprland. Para volver a iniciar usa bash noxark.sh desktop-start desde esta carpeta.'
exec bash noxark.sh desktop-start
