# Integration uses only official Arch VirtualBox packages.
# No AUR, kernel blacklists, boot edits, firmware toggles or networking changes by default.
virt_headers() {
  local kernel repo headers found=0 running
  running=$(cat "/usr/lib/modules/$(uname -r)/pkgbase" 2>/dev/null || :)
  if [[ -n $running && ! $running =~ ^(linux|linux-lts|linux-zen|linux-hardened)$ ]]; then
    printf 'Unsupported running kernel: %s. Verify its headers before installing.\n' "$running" >&2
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
  ((found)) || { echo 'No installed official kernel compatible with the manifest was found.' >&2; return 1; }
}
virt_running_headers() { [[ -r /usr/lib/modules/$(uname -r)/build/Makefile ]]; }
virt_cpu() { grep -Eq '(^|[[:space:]])(vmx|svm)([[:space:]]|$)' /proc/cpuinfo; }
virt_no_guests() {
  local proc
  for proc in VirtualBoxVM VBoxHeadless vmware-vmx qemu-system-x86; do
    if pgrep -x "$proc" >/dev/null 2>&1; then
      printf 'A virtual machine may be running (%s). Shut it down first.\n' "$proc" >&2
      return 1
    fi
  done
}
virt_local() {
  [[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} ]] || {
    echo 'Use a local interactive terminal.' >&2; return 1; }
}
virt_preflight() {
  local avail
  virt_local || return 1
  virt_no_guests || return 1
  virt_cpu || { echo 'AMD-V/Intel VT-x not detected. Check UEFI before continuing.' >&2; return 1; }
  avail=$(df -Pk / | awk 'NR==2{print $4}')
  [[ $avail =~ ^[0-9]+$ && $avail -ge 4194304 ]] || {
    echo 'At least 4 GiB must be free to prepare the host; VMs need additional space.' >&2; return 1; }
  if [[ -e /sys/module/kvm ]]; then
    echo 'KVM is loaded. Do not run different hypervisors concurrently. KVM will not be unloaded or blocked.'
  fi
  echo 'Confirm backup and boot recovery; Secure Boot may require signed modules.'
}
virt_status() {
  local m k
  printf 'Running kernel: %s\n' "$(uname -r)"
  if virt_cpu; then echo 'AMD-V / Intel VT-x: visible'; else echo 'AMD-V / Intel VT-x: not visible; check UEFI'; fi
  if virt_running_headers; then echo 'Running kernel headers: present'; else echo 'Running kernel headers: missing or reboot pending'; fi
  echo 'VirtualBox packages:'
  pacman -Q virtualbox virtualbox-host-dkms virtualbox-guest-iso 2>/dev/null || :
  for m in vboxdrv vboxnetflt vboxnetadp; do
    printf '%s: ' "$m"
    if modinfo -k "$(uname -r)" "$m" >/dev/null 2>&1; then
      if [[ -d /sys/module/$m ]]; then echo 'module available and loaded'; else echo 'module available, not loaded'; fi
    else echo 'module unavailable for the running kernel'; fi
  done
  if [[ -d /sys/module/kvm ]]; then echo 'KVM loaded; do not run hypervisors concurrently.'; fi
  printf 'vboxusers group (optional USB): '; if id -nG | tr ' ' '\n' | grep -Fxq vboxusers; then echo 'session is a member'; else echo 'session is not a member'; fi
  echo 'Diagnostics only; no VMs created, started or modified.'
}
virt_confirm() {
  local answer
  read -r -p "$1 [y/N] " answer || return 1
  [[ $answer == y || $answer == Y || $answer == s || $answer == S ]]
}
virt_usb() {
  virt_local || return 1
  getent group vboxusers >/dev/null || { echo 'Install VirtualBox first.'; return 1; }
  if id -nG | tr ' ' '\n' | grep -Fxq vboxusers; then echo 'The session is already a member of vboxusers.'; return 0; fi
  local name
  name=$(id -un) || return 1
  echo 'The vboxusers group allows guest USB device access. It is not required for a basic VM.'
  virt_confirm "Add only $name to vboxusers?" || return 0
  sudo usermod -aG vboxusers "$name" || return 1
  echo 'Log out and back in to apply membership. No other groups are changed.'
}
