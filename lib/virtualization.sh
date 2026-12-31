# Integration uses only official Arch VirtualBox packages.
# No AUR, kernel blacklists, boot edits, firmware toggles or networking changes by default.
virt_headers() {
  local kernel repo headers found=0 running
  running=$(cat "/usr/lib/modules/$(uname -r)/pkgbase" 2>/dev/null || :)
  if [[ -n $running && ! $running =~ ^(linux|linux-lts|linux-zen|linux-hardened)$ ]]; then
    printf 'Kernel activo no contemplado: %s. Verifica sus headers antes de instalar.\n' "$running" >&2
    return 1
  fi
  while IFS=$'\t' read -r kernel repo headers; do
    [[ -n $kernel && $kernel != \#* ]] || continue
    [[ $kernel =~ ^(linux|linux-lts|linux-zen|linux-hardened)$ &&
       $repo =~ ^(core|extra)$ && $headers == "$kernel-headers" ]] || return 1
    if pacman -Qq "$kernel" >/dev/null 2>&1; then
      printf '%s/%s\n' "$repo" "$headers"; found=1
    fi
  done < "$root/packages/virtualization-kernels.tsv"
  ((found)) || { echo 'No se identificó un kernel oficial instalado compatible con el manifiesto.' >&2; return 1; }
}
virt_running_headers() { [[ -r /usr/lib/modules/$(uname -r)/build/Makefile ]]; }
virt_cpu() { grep -Eq '(^|[[:space:]])(vmx|svm)([[:space:]]|$)' /proc/cpuinfo; }
virt_no_guests() {
  local proc
  for proc in VirtualBoxVM VBoxHeadless vmware-vmx qemu-system-x86; do
    if pgrep -x "$proc" >/dev/null 2>&1; then
      printf 'Hay una posible máquina virtual en ejecución (%s). Ciérrala primero.\n' "$proc" >&2
      return 1
    fi
  done
}
virt_local() {
  [[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} ]] || {
    echo 'Usa una terminal interactiva local.' >&2; return 1; }
}
virt_preflight() {
  local avail
  virt_local || return 1
  virt_no_guests || return 1
  virt_cpu || { echo 'No se detectó AMD-V/Intel VT-x. Revisa UEFI antes de continuar.' >&2; return 1; }
  avail=$(df -Pk / | awk 'NR==2{print $4}')
  [[ $avail =~ ^[0-9]+$ && $avail -ge 4194304 ]] || {
    echo 'Se requieren al menos 4 GiB libres para preparar el host; las VM necesitan espacio adicional.' >&2; return 1; }
  if [[ -e /sys/module/kvm ]]; then
    echo 'KVM está cargado. No inicies hipervisores distintos simultáneamente. No se descargará ni bloqueará KVM.'
  fi
  echo 'Confirma respaldo y recuperación de arranque; Secure Boot puede requerir módulos firmados.'
}
virt_status() {
  local m k
  printf 'Kernel en ejecución: %s\n' "$(uname -r)"
  if virt_cpu; then echo 'AMD-V / Intel VT-x: visible'; else echo 'AMD-V / Intel VT-x: no visible; revisar UEFI'; fi
  if virt_running_headers; then echo 'Headers del kernel actual: presentes'; else echo 'Headers del kernel actual: faltan o reinicio pendiente'; fi
  echo 'Paquetes de VirtualBox:'
  pacman -Q virtualbox virtualbox-host-dkms virtualbox-guest-iso 2>/dev/null || :
  for m in vboxdrv vboxnetflt vboxnetadp; do
    printf '%s: ' "$m"
    if modinfo -k "$(uname -r)" "$m" >/dev/null 2>&1; then
      if [[ -d /sys/module/$m ]]; then echo 'módulo presente y cargado'; else echo 'módulo presente, no cargado'; fi
    else echo 'módulo no disponible para el kernel actual'; fi
  done
  if [[ -d /sys/module/kvm ]]; then echo 'KVM cargado; no ejecutar hipervisores simultáneamente.'; fi
  printf 'Grupo vboxusers (USB opcional): '; if id -nG | tr ' ' '\n' | grep -Fxq vboxusers; then echo 'sesión miembro'; else echo 'sesión no miembro'; fi
  echo 'Solo diagnóstico; no se crean, arrancan ni modifican VM.'
}
virt_confirm() {
  local answer
  read -r -p "$1 [s/N] " answer || return 1
  [[ $answer == s || $answer == S ]]
}
virt_usb() {
  virt_local || return 1
  getent group vboxusers >/dev/null || { echo 'Instala VirtualBox primero.'; return 1; }
  if id -nG | tr ' ' '\n' | grep -Fxq vboxusers; then echo 'La sesión ya pertenece a vboxusers.'; return 0; fi
  local name
  name=$(id -un) || return 1
  echo 'El grupo vboxusers permite acceso a dispositivos USB para invitados. No es necesario para una VM básica.'
  virt_confirm "¿Agregar únicamente $name a vboxusers?" || return 0
  sudo usermod -aG vboxusers "$name" || return 1
  echo 'Cierra sesión y vuelve a entrar para aplicar la pertenencia. No se cambia ningún otro grupo.'
}
