hardware() {
  printf 'Kernel %s · %s\n' "$(uname -r)" "$(uname -m)"
  if command -v lspci >/dev/null; then
    lspci -k | grep -EA3 'VGA|3D controller|Display controller' || echo 'Sin GPU PCI identificada'
  fi
  local card
  for card in /sys/class/drm/card*/device/driver; do
    [[ -L $card ]] && printf 'DRM · %s\n' "$(basename "$(readlink "$card")")"
  done
  df -h / "$HOME" | awk 'NR==1 || !seen[$1]++'
}
plan() {
  local p db count=0 missing=0
  baseline >/dev/null || return 3
  hardware
  echo "Teclado: $keyboard · Perfil: $store · Plugins: github.com/yazi-rs/plugins"
  for p in hypr waybar kitty yazi mako; do
    if [[ -e ${XDG_CONFIG_HOME:-$HOME/.config}/$p ]]; then echo "Conservar configuración existente de $p"; fi
  done
  for db in /var/lib/pacman/sync/{core,extra}.db; do
    if [[ ! -f $db ]] || (( $(date +%s) - $(stat -Lc %Y "$db") > 604800 )); then
      echo "Aviso: revisa $db y actualiza Arch antes de continuar."
    fi
  done
  for p in "${packages[@]}"; do
    if pacman -Qq "$p" >/dev/null 2>&1; then continue; fi
    if pacman -Si "extra/$p" >/dev/null 2>&1 || pacman -Si "core/$p" >/dev/null 2>&1; then
      echo "+ $p"; ((count+=1))
    else
      echo "Sin resolver: $p"; ((missing+=1))
    fi
  done
  printf '%s paquetes directos por instalar · %s sin resolver (bases locales)\n' "$count" "$missing"
  if pacman -Qq pulseaudio >/dev/null 2>&1; then echo 'Atención: PipeWire Pulse puede sustituir PulseAudio. Revisa el diálogo de pacman.'; fi
  ((missing==0)) || return 4
}
doctor() {
  local cmd unit failures=0
  hardware
  if [[ -r $store/current/VERSION ]]; then
    echo "Perfil instalado: $(cat "$store/current/VERSION")"
    if [[ -e $store/current/managed.sha256 ]]; then
      (cd "$store/current" && sha256sum --quiet -c managed.sha256) || { echo 'Hay cambios locales en el perfil'; ((failures+=1)); }
    fi
  else echo 'Sin perfil activo'; ((failures+=1)); fi
  for cmd in start-hyprland hyprctl kitty zsh fastfetch yazi wofi waybar hyprlock hypridle makoctl wpctl firefox btop code obsidian cherrytree obs grim slurp swappy nm-connection-editor firewall-config fwupdmgr smartctl checkupdates arch-audit pacdiff swaybg bluetoothctl mullvad bwrap timeshift btrfs-assistant; do
    if ! command -v "$cmd" >/dev/null; then echo "Falta: $cmd"; ((failures+=1)); fi
  done
  if [[ -n ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]; then
    for cmd in configerrors monitors; do hyprctl "$cmd" || ((failures+=1)); done
    for unit in pipewire wireplumber xdg-desktop-portal xdg-desktop-portal-hyprland hyprpolkitagent; do
      printf '%s · ' "$unit"; systemctl --user is-active "$unit" || echo 'Revisar (puede activarse bajo demanda)'
    done
    wpctl status || echo 'Revisar audio'
  else echo 'Fuera de Hyprland. Repite doctor dentro de la sesión para revisar monitores, portales y audio.'; fi
  echo "Incidencias de archivos, comandos o consultas: $failures"
  ((failures==0))
}
