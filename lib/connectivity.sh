# Only explicit per-service activation; no pairing, account login, VPN connection or network-manager migration.
connectivity_setup() {
  local unit label enabled active answer status=0 state log
  umask 077
  for unit in bluetooth.service mullvad-daemon.service; do
    case "$unit" in
      bluetooth.service) label='Bluetooth (BlueZ)' ;;
      mullvad-daemon.service) label='Mullvad VPN (daemon; respeta ajustes previos)' ;;
    esac
    enabled=$(systemctl is-enabled "$unit" 2>/dev/null || :)
    active=$(systemctl is-active "$unit" 2>/dev/null || :)
    if [[ $enabled == masked || $enabled == masked-runtime || -z $enabled ]]; then
      echo "$label: no disponible o enmascarado; no se modifica."
      continue
    fi
    if [[ $enabled == enabled && $active == active ]]; then
      echo "$label: habilitado y activo."
      continue
    fi
    printf '%s: estado previo %s / %s.\n' "$label" "$enabled" "$active"
    if [[ $unit == mullvad-daemon.service ]]; then
      echo 'Si existía una cuenta/configuración de Mullvad, el daemon puede aplicar sus ajustes, incluido auto-connect o bloqueo. NoxArk no los cambia.'
    fi
    read -r -p "¿Habilitar e iniciar $label? [s/N] " answer || return "$status"
    [[ $answer == s || $answer == S ]] || continue
    state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/service-transactions
    mkdir -p "$state" || return 1
    log=$(mktemp "$state/connectivity.XXXXXX") || return 1
    printf 'unit=%s\nbefore_enabled=%s\nbefore_active=%s\n' "$unit" "$enabled" "$active" > "$log"
    if sudo systemctl enable --now "$unit"; then
      printf 'result=success\nafter_enabled=%s\nafter_active=%s\n' "$(systemctl is-enabled "$unit" || :)" "$(systemctl is-active "$unit" || :)" >> "$log"
    else
      printf 'result=failed\n' >> "$log"
      status=1
    fi
    printf 'Registro: %s\n' "$log"
  done
  return "$status"
}
