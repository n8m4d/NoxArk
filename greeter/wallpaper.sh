#!/usr/bin/env bash
# No privileged GUI. Verify installed/source release and ask through a local terminal.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
(( EUID != 0 )) || { echo 'Run as a normal user, without sudo.' >&2; exit 1; }
[[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} ]] || { echo 'Use a local interactive terminal.' >&2; exit 1; }
[[ $# == 1 && $1 =~ ^(obsidian|noxchan|midnight|skyline|eclipse|restore)$ ]] || { echo 'Usage: bash greeter/wallpaper.sh WALLPAPER_ID|restore' >&2; exit 2; }
cd "$root"
sha256sum -c --quiet --strict SHA256SUMS
echo 'Only /usr/share/sddm/themes/noxark/background.png will change.'
echo 'No change to active theme, credentials, authentication or SDDM service.'
read -r -p "Continue with administrator authentication? [y/N] " answer || exit 0
[[ $answer == y || $answer == Y ]] || exit 0
sudo -- python3 -I "$root/greeter/wallpaper.py" "$1"
