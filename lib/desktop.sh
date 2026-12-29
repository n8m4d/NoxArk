store=${XDG_DATA_HOME:-$HOME/.local/share}/noxark
mapfile -t packages < "$root/packages/desktop.candidates"
desktop_install() {
  local dest tmp
  umask 077
  mkdir -p "$store"
  dest=$(mktemp -d "$store/$(cat "$root/VERSION").XXXXXX")
  cp -R "$root"/{assets,config,VERSION} "$dest/"
  chmod 700 "$dest/config/nx-ui"
  cp "$dest/config/zsh/zshrc" "$dest/config/zsh/.zshrc"
  install_yazi_plugins "$dest" || { echo "No se activó el perfil. Verifica la conexión a GitHub y reintenta." >&2; return 1; }
  tmp=$(mktemp -d "$store/.links.XXXXXX")
  if [[ -L $store/current ]]; then
    ln -s "$(readlink "$store/current")" "$tmp/previous"
    mv -Tf "$tmp/previous" "$store/previous"
  fi
  ln -s "$dest" "$tmp/current"
  mv -Tf "$tmp/current" "$store/current"
  rmdir "$tmp"
  echo "Perfil listo en $dest"
}
desktop_restore() {
  [[ -L $store/previous && -d $store/previous ]] || { echo 'No hay versión anterior.' >&2; return 1; }
  mv -Tf "$store/previous" "$store/current"
}
desktop_packages() {
  local p
  local -a targets=()
  for p in "${packages[@]}"; do
    if pacman -Si "extra/$p" >/dev/null 2>&1; then targets+=("extra/$p");
    elif pacman -Si "core/$p" >/dev/null 2>&1; then targets+=("core/$p");
    else echo "Paquete no disponible: $p" >&2; return 1; fi
  done
  sudo pacman -S --needed "${targets[@]}"
}
desktop_start() {
  [[ -z ${WAYLAND_DISPLAY:-} && -z ${DISPLAY:-} ]] || { echo 'Inicia desde una TTY libre.'; return 1; }
  local cmd
  for cmd in start-hyprland hyprctl kitty waybar swaybg fastfetch zsh python wofi yazi mako nvim firefox; do
    command -v "$cmd" >/dev/null || { echo "Falta $cmd. Comprueba desktop-deps." >&2; return 1; }
  done
  [[ -f "$store/current/config/hypr/hyprland.lua" ]] || { echo "Ejecuta desktop-install primero." >&2; return 1; }
  NOXARK_HOME=$(realpath -e "$store/current")
  export NOXARK_HOME
  export YAZI_CONFIG_HOME="$NOXARK_HOME/config/yazi"
  export XDG_DATA_DIRS="$NOXARK_HOME/config/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
  export XDG_CONFIG_DIRS="$NOXARK_HOME/config/xdg:${XDG_CONFIG_DIRS:-/etc/xdg}"
  export PATH="$NOXARK_HOME/config:$PATH"
  exec start-hyprland -- --config "$NOXARK_HOME/config/hypr/hyprland.lua"
}

install_yazi_plugins() {
  local dest=$1 src="$1/upstream" plugins="$1/config/yazi/plugins" path name
  git clone --depth 1 https://github.com/yazi-rs/plugins.git "$src" || return 1
  git -C "$src" rev-parse HEAD > "$dest/plugins.rev" || return 1
  mkdir -p "$plugins" || return 1
  for path in "$src"/*.yazi; do
    name=${path##*/}
    [[ -d $path && ! -L $path && $name != mactag.yazi ]] || continue
    ln -s "../../../upstream/$name" "$plugins/$name" || return 1
  done
  for name in compress mount vcs-files smart-filter chmod smart-paste diff; do
    [[ -f "$plugins/$name.yazi/main.lua" ]] || { echo "Falta $name.yazi" >&2; return 1; }
  done
}
