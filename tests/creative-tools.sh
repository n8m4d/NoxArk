#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
bash -n config/nx-capture config/nx-toolkit-terminal config/session-theme.sh config/nx-ui
python3 - <<'PY'
import ast, configparser
from pathlib import Path
for name in ('toolkit_gui.py',):
    ast.parse(Path('config',name).read_text())
p=configparser.ConfigParser(interpolation=None)
p.read('config/qt-theme/NoxArk.conf')
for name in ('active_colors','inactive_colors','disabled_colors'):
    values=p['ColorScheme'][name].split(',')
    assert len(values)==21 and all(v.strip().startswith('#ff') and len(v.strip())==9 for v in values)
for name in ('qt5ct','qt6ct'):
    p=configparser.ConfigParser(interpolation=None)
    p.read(f'config/{name}/{name}.conf')
    assert p['Appearance']['style']=='Fusion' and p['Appearance']['custom_palette']=='true'
    assert p['Appearance']['color_scheme_path']=='$NOXARK_HOME/config/qt-theme/NoxArk.conf'
manifest=Path('packages/darkarc.tsv').read_text().splitlines()[1:]
assert len(manifest)==100
assert len(set(r.split('\t')[3] for r in manifest))==100
PY
for p in obsidian cherrytree obs-studio grim slurp swappy qt5ct qt6ct qt5-wayland qt6-wayland; do grep -Fxq "$p" packages/desktop.candidates; done
for name in obsidian cherrytree screenshot screenshot-full recording toolkits; do
  if command -v desktop-file-validate >/dev/null; then desktop-file-validate "config/share/applications/noxark-$name.desktop"; fi
done
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
export HOME="$t/home" XDG_STATE_HOME="$t/state" XDG_RUNTIME_DIR="$t/runtime" NOXARK_HOME="$root" WAYLAND_DISPLAY=test
mkdir -p "$HOME" "$t/mock" "$XDG_RUNTIME_DIR"
export PATH="$t/mock:$PATH"
unset SSH_CONNECTION
cat > "$t/mock/app" <<'MOCK'
#!/bin/bash
set -eu
case ${0##*/} in
 xdg-user-dir) [[ $1 == PICTURES ]] && echo "$HOME/Pictures" || echo "$HOME/Documents";;
 slurp) [[ ${CANCEL:-0} != 1 ]]||exit 1;echo '-100,20 500x300';;
 grim) printf '%s\n' "$*" >> "$HOME/grim"; echo simulated > "${!#}";;
 swappy)
   [[ $1 == -f && -s $2 && $(stat -c %a "$2") == 600 ]]
   [[ -f $XDG_CONFIG_HOME/swappy/config && -d "$NOXARK_CAPTURE_DIR" ]]
   [[ $NOXARK_CAPTURE_DIR == "$HOME/Pictures/NoxArk/${EXPECTED_CAPTURE:-Screenshots}" ]]
   [[ $(stat -c %a "$(dirname "$2")") == 700 ]]
   echo editor >> "$HOME/editor";;
 obsidian|cherrytree|obs|kitty) echo "${0##*/} $*";;
 *) exit 99;;
esac
MOCK
chmod +x "$t/mock/app"
for n in xdg-user-dir slurp grim swappy obsidian cherrytree obs kitty; do ln -s app "$t/mock/$n";done
CANCEL=1 bash config/nx-capture region
[[ ! -e $HOME/grim && ! -e $HOME/editor ]]
bash config/nx-capture region
grep -Fq -- '-g -100,20 500x300' "$HOME/grim"
bash config/nx-capture full
[[ $(wc -l < "$HOME/editor") == 2 && -z $(ls -A "$XDG_RUNTIME_DIR") ]]
mkdir -p "$HOME/Pictures/NoxArk/Capturas"
EXPECTED_CAPTURE=Capturas bash config/nx-capture full
[[ $(wc -l < "$HOME/editor") == 3 ]]
[[ $(bash config/nx-ui obsidian) == obsidian* ]]
[[ $(bash config/nx-ui cherrytree) == cherrytree* ]]
[[ $(bash config/nx-ui recording) == obs* ]]
[[ $(bash config/nx-ui toolkit-install audit30) == *nx-toolkit-terminal*install*audit30* ]]
if bash config/nx-ui toolkit-install invalid 2>/dev/null; then exit 1; fi
grep -Fq 'QT_QPA_PLATFORMTHEME=qt5ct:qt6ct' config/session-theme.sh
grep -Fq 'GTK_THEME=NoxArk-Obsidian:dark' config/session-theme.sh
echo 'OK · Tema Qt/GTK, catálogo, accesos, cancelación de captura y limpieza temporal'
