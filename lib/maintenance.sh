# User-local maintenance transaction. No automatic privileged operation or partial upgrade.
maintenance_update() (
  local state log answer fs boot path avail pre='' post='' rc=0 config subvol
  [[ -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} && -t 0 && -t 1 ]] || {
    echo 'Usa una terminal interactiva local. No se actualiza desde SSH o en segundo plano.' >&2; return 1; }
  umask 077
  desktop_preflight || return 1
  if declare -F virt_no_guests >/dev/null; then virt_no_guests || return 1; fi
  state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/maintenance
  [[ ! -L $state && ! -L ${state%/*} ]] || return 1
  mkdir -p "$state/transactions" || return 1
  [[ ! -L $state/transactions && ! -L $state/update.lock && ! -L $state/.lock ]] || return 1
  exec 8>"$state/update.lock" || return 1
  flock -n 8 || { echo 'Ya se está ejecutando NoxArk Maintenance.' >&2; return 1; }
  exec 9>"$state/.lock" || return 1
  flock -n 9 || { echo "Consulta de mantenimiento en curso. Espera y vuelve a intentarlo." >&2; return 1; }
  [[ ! -e /var/lib/pacman/db.lck ]] || { echo 'Pacman tiene otra transacción en curso.' >&2; return 1; }
  fs=$(findmnt -n -o FSTYPE /) || return 1
  boot=$(findmnt -n -o TARGET --target /boot) || return 1
  avail=$(df -Pk / | awk 'NR==2{print $4}')
  [[ $avail =~ ^[0-9]+$ && $avail -ge 3145728 ]] || {
    echo 'Revisión necesaria: menos de 3 GiB libres en raíz o dato no disponible.' >&2; return 1; }
  for path in /boot /efi /boot/efi; do
    if mountpoint -q "$path"; then
      avail=$(df -Pk "$path" | awk 'NR==2{print $4}')
      [[ $avail =~ ^[0-9]+$ && $avail -ge 131072 ]] || {
        echo "Revisión necesaria: menos de 128 MiB libres en $path o dato no disponible." >&2; return 1; }
      echo "Montaje independiente $path: el snapshot de raíz puede no cubrirlo."
    fi
  done
  echo "Raíz: $fs · montaje /boot: $boot."
  echo 'Lee los avisos de https://archlinux.org/news/ antes de continuar.'
  echo 'Confirma copia externa y método de recuperación, incluidos /boot/EFI cuando sean independientes.'
  echo 'Cierra tareas importantes, conecta alimentación. Se ejecutará una actualización completa (pacman -Syu), nunca parcial.'
  read -r -p '¿Realizaste estas comprobaciones y quieres preparar la actualización? [s/N] ' answer || return 0
  [[ $answer == s || $answer == S ]] || return 0
  log=$(mktemp -d "$state/transactions/update.XXXXXX") || return 1
  printf 'phase=preflight\nroot_fstype=%s\nboot_mount=%s\n' "$fs" "$boot" > "$log/status"
  pacman -Q > "$log/before" || return 1
  if [[ $fs == btrfs ]] && command -v snapper >/dev/null; then
    config=$(sudo snapper -c root get-config 2>/dev/null || :)
    subvol=$(printf '%s\n' "$config" | awk -F'|' '$1 ~ /^[[:space:]]*SUBVOLUME[[:space:]]*$/ {gsub(/^[[:space:]]+|[[:space:]]+$/, "", $2); print $2; exit}')
    if [[ $subvol == / ]]; then
      if pacman -Qq snap-pac >/dev/null 2>&1; then
        echo 'snap-pac instalado: no se duplicará su hook. Verifica antes una instantánea de raíz recuperable.'
      else
        echo 'Snapper root configurado. Creando snapshot previo tras tu confirmación.'
        pre=$(sudo snapper -c root create --type pre --print-number --description 'NoxArk pre-update') || {
          echo 'Snapshot previo falló. No se actualizará.' >&2; return 1; }
        [[ $pre =~ ^[0-9]+$ ]] || { echo 'No se pudo verificar el ID del snapshot.' >&2; return 1; }
        printf 'snapshot_pre=%s\n' "$pre" >> "$log/status"
      fi
    fi
  fi
  if [[ -z $pre ]]; then
    echo 'NoxArk no creó una instantánea automática. Usa Btrfs Assistant/Timeshift o tu mecanismo ya configurado.'
    read -r -p '¿Confirmas que tienes una recuperación comprobada por otro método y deseas continuar? [s/N] ' answer || return 0
    [[ $answer == s || $answer == S ]] || { printf 'phase=cancelled\n' >> "$log/status"; return 0; }
    printf 'snapshot_pre=manual_or_external\n' >> "$log/status"
  fi
  printf 'phase=package_transaction\n' >> "$log/status"
  # Native pacman preserves its interactive confirmation.
  sudo pacman -Syu || rc=$?
  printf 'pacman_exit=%s\n' "$rc" >> "$log/status"
  # Inventory changed (or might have changed); do not show the prior online check as current.
  if [[ -f $state/results.json && ! -L $state/results.json ]]; then mv -- "$state/results.json" "$log/online-before.json"; fi
  pacman -Q > "$log/after" || true
  if [[ -n $pre ]]; then
    post=$(sudo snapper -c root create --type post --pre-number "$pre" --print-number --description 'NoxArk post-update') || post=''
    if [[ $post =~ ^[0-9]+$ ]]; then printf 'snapshot_post=%s\n' "$post" >> "$log/status"; else
      printf 'snapshot_post=failed\n' >> "$log/status"; echo 'Snapshot posterior falló; conserva el previo y revisa Snapper.' >&2
    fi
  fi
  if ((rc==0)); then
    echo 'Revisa los archivos .pacnew/.pacsave (solo lista, no se fusionan):'
    if command -v pacdiff >/dev/null; then sudo pacdiff -o | tee "$log/pacnew" || echo 'Consulta incompleta'; fi
    systemctl --failed --no-pager | tee "$log/failed-services" || true
    desktop_verify_config && printf 'hyprland_config=ok\n' >> "$log/status" || {
      printf 'hyprland_config=review\n' >> "$log/status"; echo 'Revisa la configuración de Hyprland antes de reiniciar.'; }
    if command -v VirtualBox >/dev/null; then echo 'Después de reiniciar, verifica vboxdrv y DKMS en NoxArk Virtualization.'; fi
    echo 'Revisa cambios de kernel, red y servicios. Reinicia voluntariamente cuando hayas guardado tu trabajo; no se reinicia automáticamente.'
  else
    echo 'Pacman no completó la operación. Lee los errores y no reinicies o fuerces otra actualización sin evaluar la recuperación.'
  fi
  printf 'Registro: %s\n' "$log"
  return "$rc"
)
maintenance_health() {
  local selection
  [[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} ]] || return 1
  echo 'Discos locales (sin números de serie):'
  lsblk -dnpo NAME,SIZE,TYPE,ROTA || return 1
  echo 'SMART: solo consulta de salud, sin iniciar pruebas.'
  read -r -p 'Dispositivo de disco completo (Enter para omitir): ' selection || return 0
  if [[ -n $selection ]]; then
    [[ $selection =~ ^/dev/[A-Za-z0-9._/-]+$ ]] && lsblk -dnpo NAME,TYPE | awk '$2=="disk"{print $1}' | grep -Fxq -- "$selection" || {
      echo 'Dispositivo no reconocido; no se ejecutará SMART.' >&2; return 1; }
    sudo smartctl -H "$selection" || echo 'SMART requiere revisión; no se interpreta como prueba completa.'
  fi
  echo 'Firmware: consulta de actualizaciones disponibles; no instala firmware.'
  read -r -p '¿Consultar firmware con fwupdmgr? [s/N] ' selection || return 0
  if [[ $selection == s || $selection == S ]]; then fwupdmgr get-updates || echo 'Firmware: sin actualizaciones o consulta no disponible; revisa el mensaje.'; fi
}
