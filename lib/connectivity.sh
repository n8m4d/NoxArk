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

firewall_setup() {
  local unit answer state log enabled active
  command -v firewall-cmd >/dev/null || { echo 'Instala las dependencias de NoxArk primero.' >&2; return 1; }
  if systemctl is-active --quiet firewalld.service; then
    echo 'Firewalld ya está activo; conserva sus reglas actuales.'; return 0
  fi
  for unit in ufw.service nftables.service iptables.service ip6tables.service; do
    if systemctl is-active --quiet "$unit" || systemctl is-enabled --quiet "$unit"; then
      echo "Hay otro firewall activo o habilitado: $unit. No se cambiará." >&2; return 1
    fi
  done
  enabled=$(systemctl is-enabled firewalld.service 2>/dev/null || :)
  active=$(systemctl is-active firewalld.service 2>/dev/null || :)
  [[ -n $enabled && $enabled != masked* ]] || { echo 'Firewalld no disponible o enmascarado.' >&2; return 1; }
  echo 'Iniciar Firewalld puede afectar VPN, SSH y redes de laboratorio. No se reemplazan reglas ni se deshabilitan servicios.'
  echo 'Hazlo desde una terminal local, con respaldo de la configuración de red y sin depender de conexión remota.'
  [[ -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} ]] || { echo 'No se activa el firewall desde SSH.' >&2; return 1; }
  read -r -p '¿Habilitar e iniciar firewalld? [s/N] ' answer || return 0
  [[ $answer == s || $answer == S ]] || return 0
  umask 077
  state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/service-transactions
  mkdir -p "$state"; log=$(mktemp "$state/firewall.XXXXXX")
  printf 'unit=firewalld.service\nbefore_enabled=%s\nbefore_active=%s\n' "$enabled" "$active" > "$log"
  if sudo systemctl enable --now firewalld.service; then
    printf 'result=success\n' >> "$log"; echo 'Firewalld activado. Revisa las zonas y la conectividad con firewall-config.'
  else printf 'result=failed\n' >> "$log"; return 1; fi
}
