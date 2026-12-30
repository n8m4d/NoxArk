#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash -n greeter/install-theme.sh greeter/noxark-session
[[ -x greeter/install-theme.sh && -x greeter/noxark-session && -s assets/wallpaper-eclipse.png ]]
grep -Fxq 'QtVersion=6' greeter/noxark/metadata.desktop
grep -Fxq 'Exec=/usr/local/bin/noxark-session' greeter/noxark.desktop
grep -Fq 'sddm.login(username.text.trim(), secret, session.currentIndex)' greeter/noxark/Main.qml
grep -Fq 'echoMode: TextInput.Password' greeter/noxark/Main.qml
grep -Fq 'password.clear()' greeter/noxark/Main.qml
! grep -Eq 'console\.|XMLHttpRequest|Qt.openUrlExternally|http://' greeter/noxark/Main.qml
grep -Fxq '    path = $NOXARK_HOME/assets/wallpaper-eclipse.png' config/hypr/hyprlock.conf
! grep -Eq '^\s*path\s*=\s*screenshot' config/hypr/hyprlock.conf
grep -Fxq '    inhibit_sleep = 3' config/hypr/hypridle.conf
! grep -Eq 'systemctl\s+(enable|start|restart)|/etc/pam.d|AutoLogin' greeter/install-theme.sh
[[ $(grep -c '^greeter' packages/modules.tsv) == 1 ]]
echo 'OK · Tema, autenticación delegada, sesión, fondo estático y activación optativa (comprobaciones estáticas)'
