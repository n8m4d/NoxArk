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
bash noxark.sh desktop-preflight
bash tests/check.sh
bash tests/dispatch.sh
echo '2/4 · Dependencias de los repositorios oficiales'
bash noxark.sh plan "$@"
read -r -p "¿Actualizar Arch por completo, instalar estos paquetes y activar el perfil? [s/N] " answer
[[ $answer == s || $answer == S ]] || exit 0
bash noxark.sh desktop-deps
echo '3/4 · Prueba y activación del perfil'
bash tests/desktop.sh
bash tests/shortcuts.sh
bash tests/connectivity.sh
bash tests/obsidian.sh
bash tests/standalone.sh
bash tests/maintenance.sh
bash tests/auth.sh
bash tests/creative-tools.sh
bash tests/virtualization.sh
PYTHONDONTWRITEBYTECODE=1 python tests/maintenance-core.py
bash tests/keyboard.sh
PYTHONDONTWRITEBYTECODE=1 python tests/keyboard-manager.py
PYTHONDONTWRITEBYTECODE=1 python tests/network-status.py
PYTHONDONTWRITEBYTECODE=1 python tests/sandbox.py
bash noxark.sh desktop-install "$@"
echo "Servicios opcionales de conectividad; no se inicia sesión ni se conecta una VPN automáticamente."
bash noxark.sh connectivity-setup || echo "Revisa los servicios opcionales con connectivity-setup."
echo '4/4 · Iniciando Hyprland. Para volver a iniciar usa ~/.local/bin/noxarkctl desktop-start (sin la carpeta del proyecto).'
exec bash noxark.sh desktop-start
