#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
sha256sum -c --quiet --strict SHA256SUMS
((EUID != 0)) || { echo 'Run as a regular user.' >&2; exit 1; }
[[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} ]] || { echo 'Use a local interactive terminal.' >&2; exit 1; }
# Only replace known unmodified NoxArk files, never a foreign greeter or modified theme.
base=/usr/share/sddm/themes/noxark
manifest=greeter/english-predecessor.sha256
while read -r hash path; do
  [[ -n $hash && $path =~ ^(Main\.qml|metadata\.desktop)$ ]] || exit 1
  [[ -f $base/$path && ! -L $base/$path ]] || { echo "Missing or unexpected file: $base/$path"; exit 1; }
  old=$(sha256sum "$base/$path"); new=$(sha256sum "greeter/noxark/$path")
  [[ ${old%% *} == "$hash" || ${old%% *} == "${new%% *}" ]] || { echo "Custom theme file: $path; refusing to overwrite."; exit 1; }
done < "$manifest"
echo 'Only the two NoxArk theme text files will be replaced. SDDM is not restarted.'
read -r -p 'Update the installed NoxArk greeter to English? [y/N] ' answer
[[ $answer =~ ^[yY]$ ]] || exit 0
sudo install -m 0644 -o root -g root greeter/noxark/{Main.qml,metadata.desktop} "$base/"
echo 'English theme installed. Test it at the next login.'
