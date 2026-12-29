# El sistema se consulta sin cargar archivos de configuración como código.
compatible() {
  [[ $1 == arch && $2 == x86_64 && $3 == systemd && $4 != 0 && $5 == yes ]]
}
baseline() {
  local os cpu init pm=no cfg path
  os=$(awk -F= '$1=="ID"{gsub(/"/,"",$2); print $2; exit}' /etc/os-release)
  cpu=$(uname -m)
  init=$(cat /proc/1/comm)
  command -v pacman >/dev/null && pm=yes
  printf 'os=%s\narch=%s\ninit=%s\npacman=%s\n' "$os" "$cpu" "$init" "$pm"
  if ! compatible "$os" "$cpu" "$init" "$EUID" "$pm"; then
    echo 'Se necesita Arch x86_64 con systemd y pacman, como usuario sin privilegios.' >&2
    return 3
  fi
  printf 'kernel=%s\n' "$(uname -r)"
  df -Pk / | awk 'NR==2{print "root_free_KiB=" $4}'
  cfg=${XDG_CONFIG_HOME:-"$HOME/.config"}
  for path in hypr waybar kitty noxark; do
    if [[ -e "$cfg/$path" || -L "$cfg/$path" ]]; then echo "revisar=$path"; else echo "ausente=$path"; fi
  done
  echo '[paquetes explícitos]'
  pacman -Qe
  echo '[servicios habilitados]'
  systemctl list-unit-files --type=service --state=enabled --no-legend --no-pager
}
