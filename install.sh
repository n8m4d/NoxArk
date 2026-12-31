#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if (( EUID == 0 )); then
  echo 'Log in as your normal user and run bash install.sh without sudo.' >&2
  exit 3
fi
if [[ -n ${WAYLAND_DISPLAY:-} || -n ${DISPLAY:-} || -n ${SSH_CONNECTION:-} ]]; then
  echo 'Use a free local console (TTY) to start Hyprland.' >&2
  exit 3
fi
command -v sudo >/dev/null || { echo 'sudo is missing.' >&2; exit 3; }
echo '1/4 · Project and system verification'
sha256sum --check --quiet SHA256SUMS
bash noxark.sh baseline >/dev/null
bash noxark.sh desktop-preflight
bash tests/check.sh
bash tests/dispatch.sh
echo '2/4 · Dependencies from official repositories'
bash noxark.sh plan "$@"
read -r -p "Fully update Arch, install these packages and activate the profile? [y/N] " answer
[[ $answer == y || $answer == Y || $answer == s || $answer == S ]] || exit 0
bash noxark.sh desktop-deps
echo '3/4 · Profile testing and activation'
bash tests/desktop.sh
bash tests/shortcuts.sh
bash tests/connectivity.sh
bash tests/obsidian.sh
bash tests/standalone.sh
bash tests/maintenance.sh
bash tests/auth.sh
bash tests/creative-tools.sh
bash tests/virtualization.sh
PYTHONDONTWRITEBYTECODE=1 python tests/branding.py
PYTHONDONTWRITEBYTECODE=1 python tests/welcome.py
PYTHONDONTWRITEBYTECODE=1 python tests/welcome-state.py
PYTHONDONTWRITEBYTECODE=1 python tests/greeter-translate.py
PYTHONDONTWRITEBYTECODE=1 python tests/grub-theme.py
PYTHONDONTWRITEBYTECODE=1 python tests/systemd-boot-identity.py
PYTHONDONTWRITEBYTECODE=1 python tests/wallpaper-manager.py
PYTHONDONTWRITEBYTECODE=1 python tests/greeter-wallpaper-graphical.py
PYTHONDONTWRITEBYTECODE=1 python tests/menu.py
PYTHONDONTWRITEBYTECODE=1 python tests/maintenance-core.py
bash tests/keyboard.sh
PYTHONDONTWRITEBYTECODE=1 python tests/keyboard-manager.py
PYTHONDONTWRITEBYTECODE=1 python tests/network-status.py
PYTHONDONTWRITEBYTECODE=1 python tests/sandbox.py
bash noxark.sh desktop-install "$@"
echo "Optional connectivity services; no automatic sign-in or VPN connection."
bash noxark.sh connectivity-setup || echo "Review optional services with connectivity-setup."
echo '4/4 · Starting Hyprland. To start again use ~/.local/bin/noxarkctl desktop-start (without the project directory).'
exec bash noxark.sh desktop-start
