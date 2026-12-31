#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d)
cleanup(){ if [[ -f $d/pids ]]; then while read -r pid; do kill "$pid" 2>/dev/null || :; done < "$d/pids"; fi; rm -rf "$d"; }
trap cleanup EXIT
export PATH="$d:$PATH" NOXARK_HOME="$PWD" XDG_STATE_HOME="$d/state" XDG_RUNTIME_DIR="$d" WAYLAND_DISPLAY="test-noxark-$$"
cat >"$d/swaybg" <<'MOCK'
#!/usr/bin/env bash
[[ $1 == -i && -s $2 && $3 == -m && $4 == fill && ! -f "$XDG_RUNTIME_DIR/fail" ]] || exit 1
echo "$2" >> "$XDG_RUNTIME_DIR/log"
echo "$$" >> "$XDG_RUNTIME_DIR/pids"
for i in {1..100}; do sleep .2; done
MOCK
chmod +x "$d/swaybg"
state="$XDG_STATE_HOME/noxark/wallpaper"
bash config/nx-ui wall
[[ $(cat "$state") == obsidian ]]
bash config/nx-ui wall
[[ $(wc -l < "$d/log") == 1 ]]
bash config/nx-ui wallpaper-toggle
[[ $(cat "$state") == noxchan ]]
kill "$(tail -1 "$d/pids")"
export WAYLAND_DISPLAY=second-session
bash config/nx-ui wall
[[ $(tail -1 "$d/log") == */wallpaper-noxchan.png ]]
touch "$d/fail"
if bash config/nx-ui wallpaper-toggle 2>/dev/null; then exit 1; fi
[[ $(cat "$state") == noxchan ]]
rm "$d/fail"
for pass in 1 2; do
  for id in midnight skyline eclipse idle hugin pulse drift turn after-hours obsidian-edition obsidian noxchan; do
    bash config/nx-ui wallpaper-toggle
    [[ $(cat "$state") == "$id" ]]
    file=wallpaper-$id.png
    if [[ $id == obsidian ]]; then file=wallpaper.png; fi
    [[ $(tail -1 "$d/log") == "$PWD/assets/$file" ]]
    if [[ $id == skyline ]]; then
      kill "$(tail -1 "$d/pids")"
      export WAYLAND_DISPLAY="restart-$$-$pass"
      bash config/nx-ui wall
      [[ $(tail -1 "$d/log") == "$PWD/assets/$file" ]]
    fi
  done
done
python3 -c 'import subprocess; subprocess.run(["bash","config/nx-ui","wallpaper-select","skyline"], capture_output=True, timeout=4, check=True)'
[[ $(cat "$state") == skyline ]]
[[ $(tail -1 "$d/log") == "$PWD/assets/wallpaper-skyline.png" ]]
bash config/nx-ui wallpaper-toggle
[[ $(cat "$state") == eclipse ]]
if bash config/nx-ui wallpaper-select '../unsafe' 2>/dev/null; then exit 1; fi
echo 'OK · Doce fondos, dos ciclos, reinicios, conservación del estado y error simulado'
