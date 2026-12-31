#!/usr/bin/env bash
# Optional staging only; NEVER enables, starts, restarts or changes SDDM's active theme.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
(( EUID != 0 )) || { echo 'Run as a normal user with sudo available.' >&2; exit 1; }
cd "$root"
sha256sum -c --quiet --strict SHA256SUMS
command -v sddm-greeter-qt6 >/dev/null || { echo 'Install the greeter module first.' >&2; exit 1; }
base=/usr/share/sddm/themes/noxark
session=/usr/share/wayland-sessions/noxark.desktop
launcher=/usr/local/bin/noxark-session
for path in "$base" "$session" "$launcher"; do
  [[ ! -e $path && ! -L $path ]] || { echo "$path already exists; it will not be overwritten." >&2; exit 1; }
done
printf 'Static files will be installed in:\n  %s\n  %s\n  %s\n' "$base" "$session" "$launcher"
echo 'SDDM will not be enabled, and PAM, users and passwords will not be changed.'
read -r -p 'Install the theme files? [y/N] ' answer || exit 0
[[ $answer == y || $answer == Y || $answer == s || $answer == S ]] || exit 0
sudo install -d -m 0755 -o root -g root "$base"
sudo install -m 0644 -o root -g root greeter/noxark/{Main.qml,metadata.desktop} "$base/"
sudo install -m 0644 -o root -g root assets/wallpaper-eclipse.png "$base/background.png"
sudo install -D -m 0755 -o root -g root greeter/noxark-session "$launcher"
sudo install -D -m 0644 -o root -g root greeter/noxark.desktop "$session"
echo 'Files installed. Test the theme from the session before enabling it. See docs/greeter.md.'
