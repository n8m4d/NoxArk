#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export NOXARK_HOME="$PWD" PATH="$temp:$PATH"
export XDG_STATE_HOME="$temp/state"
for launcher in kitty firefox wofi; do
  printf '#!/bin/bash\necho "${0##*/} $*"\n' > "$temp/$launcher"
  chmod +x "$temp/$launcher"
done
ui(){ bash config/nx-ui "$@"; }
[[ $(ui term) == *"NX_FETCH=1"*"zsh -i" ]]
[[ $(ui files "/tmp/a b") == *"yazi /tmp/a b" ]]
[[ $(ui files) != *NX_FETCH* && $(ui edit) != *NX_FETCH* ]]
[[ $(ui web) == firefox* ]]
printf '#!/bin/bash\necho "$*"\n' > "$temp/python3"; chmod +x "$temp/python3"
[[ $(ui menu) == *"app_menu.py"* ]]
rm "$temp/python3"
printf '#!/bin/bash\necho FETCHED\n' > "$temp/fastfetch"
printf '#!/bin/bash\nexit 0\n' > "$temp/zoxide"
chmod +x "$temp/fastfetch" "$temp/zoxide"
[[ $(NX_FETCH=1 zsh -f -c 'source config/zsh/zshrc; source config/zsh/zshrc' | grep -cx FETCHED) == 1 ]]
echo 'OK · Kitty, Fastfetch una vez, Yazi, Firefox, Wofi y Neovim'
