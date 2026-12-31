# Only explicit per-service activation; no pairing, account login, VPN connection or network-manager migration.
connectivity_setup() {
  local unit label enabled active answer status=0 state log
  umask 077
  for unit in bluetooth.service mullvad-daemon.service; do
    case "$unit" in
      bluetooth.service) label='Bluetooth (BlueZ)' ;;
      mullvad-daemon.service) label='Mullvad VPN (daemon; respects existing settings)' ;;
    esac
    enabled=$(systemctl is-enabled "$unit" 2>/dev/null || :)
    active=$(systemctl is-active "$unit" 2>/dev/null || :)
    if [[ $enabled == masked || $enabled == masked-runtime || -z $enabled ]]; then
      echo "$label: unavailable or masked; unchanged."
      continue
    fi
    if [[ $enabled == enabled && $active == active ]]; then
      echo "$label: enabled and active."
      continue
    fi
    printf '%s: previous status %s / %s.\n' "$label" "$enabled" "$active"
    if [[ $unit == mullvad-daemon.service ]]; then
      echo 'If a Mullvad account/configuration exists, the daemon may apply its settings, including auto-connect or lockdown. NoxArk does not change them.'
    fi
    read -r -p "Enable and start $label? [y/N] " answer || return "$status"
    [[ $answer == y || $answer == Y || $answer == s || $answer == S ]] || continue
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
    printf 'Log: %s\n' "$log"
  done
  return "$status"
}

firewall_setup() {
  local unit answer state log enabled active
  command -v firewall-cmd >/dev/null || { echo 'Install NoxArk dependencies first.' >&2; return 1; }
  if systemctl is-active --quiet firewalld.service; then
    echo 'Firewalld is already active; existing rules are preserved.'; return 0
  fi
  for unit in ufw.service nftables.service iptables.service ip6tables.service; do
    if systemctl is-active --quiet "$unit" || systemctl is-enabled --quiet "$unit"; then
      echo "Another firewall is active or enabled: $unit. It will not be changed." >&2; return 1
    fi
  done
  enabled=$(systemctl is-enabled firewalld.service 2>/dev/null || :)
  active=$(systemctl is-active firewalld.service 2>/dev/null || :)
  [[ -n $enabled && $enabled != masked* ]] || { echo 'Firewalld unavailable or masked.' >&2; return 1; }
  echo 'Starting Firewalld may affect VPN, SSH and lab networks. Rules are not replaced and services are not disabled.'
  echo 'Use a local terminal with a network configuration backup and no dependency on remote access.'
  [[ -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} ]] || { echo 'Firewall activation is not allowed over SSH.' >&2; return 1; }
  read -r -p 'Enable and start firewalld? [y/N] ' answer || return 0
  [[ $answer == y || $answer == Y || $answer == s || $answer == S ]] || return 0
  umask 077
  state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/service-transactions
  mkdir -p "$state"; log=$(mktemp "$state/firewall.XXXXXX")
  printf 'unit=firewalld.service\nbefore_enabled=%s\nbefore_active=%s\n' "$enabled" "$active" > "$log"
  if sudo systemctl enable --now firewalld.service; then
    printf 'result=success\n' >> "$log"; echo 'Firewalld activated. Check zones and connectivity with firewall-config.'
  else printf 'result=failed\n' >> "$log"; return 1; fi
}
