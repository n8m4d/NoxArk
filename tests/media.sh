#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export PATH="$temp:$PATH" NOXARK_HOME="$PWD" MEDIA_LOG="$temp/log" WIFI_STATE="$temp/wifi" BT_STATE="$temp/bt"
printf 'enabled\n' > "$WIFI_STATE"
printf 'no\n' > "$BT_STATE"
for program in wpctl brightnessctl playerctl notify-send nmcli bluetoothctl wofi; do
 cat > "$temp/$program" <<'STUB'
#!/usr/bin/env bash
name="${0##*/}"
printf '%s %s\n' "$name" "$*" >> "$MEDIA_LOG"
case "$name" in
 nmcli)
  [[ $* != *'radio wifi off' ]] || { printf 'disabled\n' > "$WIFI_STATE"; exit 0; }
  [[ $* != *'radio wifi on' ]] || { printf 'enabled\n' > "$WIFI_STATE"; exit 0; }
  cat "$WIFI_STATE" ;;
 bluetoothctl)
  case "${*: -1}" in
   on) printf 'yes\n' > "$BT_STATE" ;;
   off) printf 'no\n' > "$BT_STATE" ;;
   show) printf 'Powered: %s\n' "$(cat "$BT_STATE")" ;;
  esac ;;
 wofi) printf 'Bluetooth off\n' ;;
esac
STUB
 chmod +x "$temp/$program"
done
# Any privilege bypass is a test failure; real system binaries are not called.
for program in sudo pkexec rfkill; do
 printf '#!/bin/bash\nexit 99\n' > "$temp/$program"
 chmod +x "$temp/$program"
done
ui(){ bash config/nx-ui media "$@"; }
ui volume-up
ui volume-down
ui volume-mute
ui mic-mute
ui brightness-up
ui brightness-down
ui kbd-up
ui kbd-down
for mode in play pause stop next previous; do ui "$mode"; done
ui wifi-toggle
[[ $(cat "$WIFI_STATE") == disabled ]]
ui wifi-toggle
[[ $(cat "$WIFI_STATE") == enabled ]]
ui bluetooth-toggle
[[ $(cat "$BT_STATE") == yes ]]
ui radio-menu
[[ $(cat "$BT_STATE") == no ]]
grep -Fx 'wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+' "$MEDIA_LOG"
grep -Fx 'wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle' "$MEDIA_LOG"
grep -Fx 'brightnessctl --class=backlight --min-value=1 set 5%-' "$MEDIA_LOG"
grep -Fx 'brightnessctl --class=leds --device=*::kbd_backlight --min-value=0 set +1' "$MEDIA_LOG"
grep -Fx 'playerctl play-pause' "$MEDIA_LOG"
if ui invalid; then exit 1; fi
printf 'unknown\n' > "$WIFI_STATE"
if ui wifi-toggle; then exit 1; fi
printf 'unknown\n' > "$BT_STATE"
if ui bluetooth-toggle; then exit 1; fi
# Command failure is not treated as successful adjustment.
printf '#!/bin/bash\nexit 1\n' > "$temp/brightnessctl"
if ui brightness-up; then exit 1; fi
echo 'OK · Native multimedia dispatcher, verified radio states, no escalation'
