#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
export NOXARK_HOME="$root"
temp=$(mktemp -d); trap 'rm -rf "$temp"' EXIT
export HOME="$temp/home" XDG_DATA_HOME="$temp/data" XDG_STATE_HOME="$temp/state" PATH="$temp/bin:$PATH"
mkdir -p "$HOME" "$temp/bin"
cat > "$temp/bin/code" <<'MOCK'
#!/usr/bin/env bash
[[ $1 == --user-data-dir && -f $2/User/settings.json && $3 == --extensions-dir && -d $4 ]]
printf '%s\n' "$@" > "$HOME/code-run"
MOCK
chmod +x "$temp/bin/code"
bash config/nx-code
settings="$XDG_DATA_HOME/noxark-code/user-data/User/settings.json"
[[ -f $settings && $(stat -c %a "$settings") == 600 ]]
python3 - "$settings" <<'PY'
import json,sys
v=json.load(open(sys.argv[1]));assert v['editor.fontSize']==16 and v['editor.fontWeight']=='600' and v['telemetry.telemetryLevel']=='off' and v['security.workspace.trust.enabled'];assert v['workbench.colorCustomizations']['editor.background']=='#090C14'
PY
printf '{"personal":true}\n' > "$settings"
bash config/nx-code
[[ $(cat "$settings") == '{"personal":true}' ]]
grep -Fq 'font_family family="CaskaydiaMono Nerd Font Mono" style=SemiBold' config/kitty/noxark.conf
grep -Fxq 'font_size 16.0' config/kitty/noxark.conf
grep -Fxq 'ttf-cascadia-mono-nerd' packages/desktop.candidates
! grep -Fxq foot packages/desktop.candidates
[[ ! -e config/foot/foot.ini ]]
# Guard wrapper calls fixed sandbox, returns exact code and never spawns a shell on error.
mkdir -p "$temp/fixture/config"
cat > "$temp/fixture/config/nx-sandbox" <<'MOCK'
#!/bin/bash
[[ $1 == run && $2 == test && $3 == --write ]]
exit 42
MOCK
chmod +x "$temp/fixture/config/nx-sandbox"
rc=0; NOXARK_HOME="$temp/fixture" bash config/nx-guard-run test --write </dev/null 2> "$temp/notice" || rc=$?
[[ $rc == 42 && $(cat "$temp/notice") == *'No shell will open outside isolation'* ]]
! grep -q '"--hold"' config/nx-guard
grep -Fq 'kitty' config/nx-guard
# Firewall setup tests: no changes if cancelled or conflicting/remote, explicit local confirmation only.
source lib/connectivity.sh
unset SSH_CONNECTION SSH_TTY
printf '#!/bin/bash\nexit 0\n' > "$temp/bin/firewall-cmd";chmod +x "$temp/bin/firewall-cmd"
systemctl(){
 if [[ $1 == is-active || $1 == is-enabled ]]; then
   if [[ ${CONFLICT:-0} == 1 && ${!#} == ufw.service ]]; then return 0; fi
   if [[ ${2:-} == --quiet ]]; then return 1; fi
   if [[ $1 == is-enabled ]]; then echo disabled; return 1; fi
   echo inactive;return 3
 fi
}
sudo(){ printf '%s\n' "$*" >> "$temp/firewall-calls"; }
firewall_setup <<< n >/dev/null
[[ ! -e $temp/firewall-calls ]]
if CONFLICT=1 firewall_setup <<< s >/dev/null 2>&1; then exit 1;fi
if SSH_CONNECTION='test' firewall_setup <<< s >/dev/null 2>&1; then exit 1;fi
[[ ! -e $temp/firewall-calls ]]
firewall_setup <<< s >/dev/null
grep -Fxq 'systemctl enable --now firewalld.service' "$temp/firewall-calls"
# Snapshot launcher selects Btrfs Assistant or Timeshift without creating/restoring anything.
for executable in btrfs-assistant timeshift-launcher nm-connection-editor; do
  printf '#!/bin/bash\necho "${0##*/}"\n' > "$temp/bin/$executable"; chmod +x "$temp/bin/$executable"
done
printf '#!/bin/bash\necho "${MOCK_FSTYPE:-ext4}"\n' > "$temp/bin/findmnt"; chmod +x "$temp/bin/findmnt"
[[ $(MOCK_FSTYPE=btrfs bash config/nx-ui snapshots) == btrfs-assistant ]]
[[ $(MOCK_FSTYPE=ext4 bash config/nx-ui snapshots) == timeshift-launcher ]]
[[ $(bash config/nx-ui network) == nm-connection-editor ]]
grep -Fxq 'Exec=nx-ui snapshots' config/share/applications/noxark-snapshots.desktop
echo 'OK · Code aislado en perfil propio, preferencias conservadas, fuente 16, Guard sin fallback, firewall opt-in'
