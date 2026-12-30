#!/usr/bin/env bash
# Optional staging only; NEVER enables, starts, restarts or changes SDDM's active theme.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
(( EUID != 0 )) || { echo 'Ejecuta como usuario normal con sudo.' >&2; exit 1; }
cd "$root"
sha256sum -c --quiet --strict SHA256SUMS
command -v sddm-greeter-qt6 >/dev/null || { echo 'Primero instala el módulo greeter.' >&2; exit 1; }
base=/usr/share/sddm/themes/noxark
session=/usr/share/wayland-sessions/noxark.desktop
launcher=/usr/local/bin/noxark-session
for path in "$base" "$session" "$launcher"; do
  [[ ! -e $path && ! -L $path ]] || { echo "Ya existe $path; no se sobrescribirá." >&2; exit 1; }
done
printf 'Se instalarán archivos estáticos en:\n  %s\n  %s\n  %s\n' "$base" "$session" "$launcher"
echo 'No se activará SDDM ni se tocará PAM, usuarios o contraseña.'
read -r -p '¿Instalar los archivos del tema? [s/N] ' answer || exit 0
[[ $answer = s || $answer = S ]] || exit 0
sudo install -d -m 0755 -o root -g root "$base"
sudo install -m 0644 -o root -g root greeter/noxark/{Main.qml,metadata.desktop} "$base/"
sudo install -m 0644 -o root -g root assets/wallpaper-eclipse.png "$base/background.png"
sudo install -D -m 0755 -o root -g root greeter/noxark-session "$launcher"
sudo install -D -m 0644 -o root -g root greeter/noxark.desktop "$session"
echo 'Archivos instalados. Prueba el tema desde la sesión antes de activarlo. Consulta docs/greeter.md.'
