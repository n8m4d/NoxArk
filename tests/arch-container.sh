#!/usr/bin/env bash
# Actual package and user-profile integration. Only run in disposable Arch container.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ ${NOXARK_CI_CONTAINER:-} == 1 && $EUID == 0 && ( -f /.dockerenv || -f /run/.containerenv ) ]] || {
  echo 'Refusing to run outside an explicitly designated disposable container.' >&2; exit 2; }
grep -Fxq 'ID=arch' /etc/os-release
sha256sum -c --quiet --strict SHA256SUMS
mapfile -t desktop < packages/desktop.candidates
mapfile -t optional < <(awk -F '\t' 'NR==FNR {seen[$1]=1; next} !/^#/ && $1 !~ /^virtualization-/ && !seen[$3]++ {print $2"/"$3}' packages/desktop.candidates packages/modules.tsv)
pacman -Syu --noconfirm --needed "${desktop[@]}" "${optional[@]}" lua sudo pyside6 xorg-server-xvfb xorg-xauth
# Confirm that both legacy suites resolve together without installing them by default.
mapfile -t legacy < <(awk -F '\t' '!/^#/{print $3"/"$4}' packages/darkarc.tsv)
pacman -Sup --needed --noconfirm --print-format '%n %v' "${legacy[@]}" > /tmp/noxark-darkarc-resolve.txt
# Resolve host virtualization packages but do not install DKMS drivers or headers in this container.
mapfile -t virt < <(awk -F '\t' '$1 ~ /^virtualization-/ && !seen[$3]++ {print $2"/"$3}' packages/modules.tsv)
mapfile -t headers < <(awk -F '\t' '!/^#/{print $2"/"$3}' packages/virtualization-kernels.tsv)
pacman -Sup --needed --noconfirm --print-format '%n %v' "${virt[@]}" "${headers[@]}" > /tmp/noxark-virtualization-resolve.txt
pacman -Q > /tmp/noxark-packages-installed.txt
for pkg in "${desktop[@]}" "${optional[@]}"; do pacman -Qq "${pkg#*/}" >/dev/null; done
useradd -m -s /bin/bash noxark-ci
sandbox=$(mktemp -d /tmp/noxark-ci.XXXXXX)
chmod 755 "$sandbox"
mkdir "$sandbox/project"
tar --exclude=.git -cf - . | tar -xf - -C "$sandbox/project"
chown -R noxark-ci:noxark-ci "$sandbox/project"
runuser -u noxark-ci -- env HOME=/home/noxark-ci XDG_DATA_HOME=/home/noxark-ci/.local/share XDG_STATE_HOME=/home/noxark-ci/.local/state bash -euc '
  cd "$1"
  for t in check dispatch desktop shortcuts wallpaper greeter keyboard flow modules connectivity obsidian standalone maintenance auth creative-tools virtualization; do bash "tests/$t.sh"; done
  PYTHONDONTWRITEBYTECODE=1 python tests/systemd-boot-identity.py
  PYTHONDONTWRITEBYTECODE=1 python tests/iso-alpha.py
  PYTHONDONTWRITEBYTECODE=1 python tests/wallpaper-manager.py
  PYTHONDONTWRITEBYTECODE=1 python tests/greeter-wallpaper-graphical.py
  PYTHONDONTWRITEBYTECODE=1 python tests/wallpaper-custom.py
  GDK_BACKEND=x11 PYTHONDONTWRITEBYTECODE=1 xvfb-run -s "-screen 0 1280x800x24 -nolisten tcp" python tests/wallpaper-gtk.py
  PYTHONDONTWRITEBYTECODE=1 python tests/menu-live.py
  PYTHONDONTWRITEBYTECODE=1 python tests/menu-gtk.py
  PYTHONDONTWRITEBYTECODE=1 python tests/network-status.py
  PYTHONDONTWRITEBYTECODE=1 python tests/maintenance-core.py
  bash tests/maintenance-transaction.sh
  PYTHONDONTWRITEBYTECODE=1 python tests/sandbox.py
  lua tests/syntax.lua
  PYTHONDONTWRITEBYTECODE=1 python tests/keyboard-xkb.py
  PYTHONDONTWRITEBYTECODE=1 python tests/keyboard-manager.py
  GDK_BACKEND=x11 PYTHONDONTWRITEBYTECODE=1 xvfb-run -s "-screen 0 1280x800x24 -nolisten tcp" python tests/keyboard-gtk.py "$HOME/keyboard-preview.png"
  PYTHONDONTWRITEBYTECODE=1 python tests/greeter-qt.py "$HOME/greeter-previews"
  bash tests/network-profile.sh
  root=$PWD
  source lib/desktop.sh
  keyboard=us-intl
  desktop_install
  desktop_install
  desktop_verify_release "$(desktop_pointer current)"
  export NOXARK_HOME="$(desktop_pointer current)"
  export NOXARK_KB=us-intl
  export XDG_RUNTIME_DIR="$HOME/runtime"
  mkdir -m 700 -p "$XDG_RUNTIME_DIR"
  kitty --version
  yazi --version
  code --version
  mullvad --version
  bluetoothctl --version
  hyprland --version
  # Validation mode only; no claim of a real display or bare-metal session.
  desktop_verify_config
  desktop_deactivate
  desktop_reactivate
  desktop_verify_release "$(desktop_pointer current)"
' bash "$sandbox/project"
echo "Arch container checks complete; no physical desktop boot or systemd acceptance tested."
