# User-local maintenance transaction. No automatic privileged operation or partial upgrade.
maintenance_update() (
  local state log answer fs boot path avail pre='' post='' rc=0 config subvol
  [[ -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} && -t 0 && -t 1 ]] || {
    echo 'Use a local interactive terminal. No updates over SSH or in the background.' >&2; return 1; }
  umask 077
  desktop_preflight || return 1
  if declare -F virt_no_guests >/dev/null; then virt_no_guests || return 1; fi
  state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/maintenance
  [[ ! -L $state && ! -L ${state%/*} ]] || return 1
  mkdir -p "$state/transactions" || return 1
  [[ ! -L $state/transactions && ! -L $state/update.lock && ! -L $state/.lock ]] || return 1
  exec 8>"$state/update.lock" || return 1
  flock -n 8 || { echo 'NoxArk Maintenance is already running.' >&2; return 1; }
  exec 9>"$state/.lock" || return 1
  flock -n 9 || { echo "A maintenance check is running. Wait and retry." >&2; return 1; }
  [[ ! -e /var/lib/pacman/db.lck ]] || { echo 'Pacman has another transaction in progress.' >&2; return 1; }
  fs=$(findmnt -n -o FSTYPE /) || return 1
  boot=$(findmnt -n -o TARGET --target /boot) || return 1
  avail=$(df -Pk / | awk 'NR==2{print $4}')
  [[ $avail =~ ^[0-9]+$ && $avail -ge 3145728 ]] || {
    echo 'Review required: less than 3 GiB free on root or unavailable data.' >&2; return 1; }
  for path in /boot /efi /boot/efi; do
    if mountpoint -q "$path"; then
      avail=$(df -Pk "$path" | awk 'NR==2{print $4}')
      [[ $avail =~ ^[0-9]+$ && $avail -ge 131072 ]] || {
        echo "Review required: less than 128 MiB free on $path or unavailable data." >&2; return 1; }
      echo "Separate mount $path: the root snapshot may not cover it."
    fi
  done
  echo "Root: $fs · /boot mount: $boot."
  echo 'Read https://archlinux.org/news/ before continuing.'
  echo 'Confirm an external backup and recovery method, including separate /boot/EFI mounts.'
  echo 'Close important tasks and connect power. A full update (pacman -Syu) will run, never a partial update.'
  read -r -p 'Have you completed these checks and want to prepare the update? [y/N] ' answer || return 0
  [[ $answer == y || $answer == Y || $answer == s || $answer == S ]] || return 0
  log=$(mktemp -d "$state/transactions/update.XXXXXX") || return 1
  printf 'phase=preflight\nroot_fstype=%s\nboot_mount=%s\n' "$fs" "$boot" > "$log/status"
  pacman -Q > "$log/before" || return 1
  if [[ $fs == btrfs ]] && command -v snapper >/dev/null; then
    config=$(sudo snapper -c root get-config 2>/dev/null || :)
    subvol=$(printf '%s\n' "$config" | awk -F'|' '$1 ~ /^[[:space:]]*SUBVOLUME[[:space:]]*$/ {gsub(/^[[:space:]]+|[[:space:]]+$/, "", $2); print $2; exit}')
    if [[ $subvol == / ]]; then
      if pacman -Qq snap-pac >/dev/null 2>&1; then
        echo 'snap-pac installed: its hook will not be duplicated. Verify a recoverable root snapshot first.'
      else
        echo 'Snapper root configured. Creating a pre-update snapshot after your confirmation.'
        pre=$(sudo snapper -c root create --type pre --print-number --description 'NoxArk pre-update') || {
          echo 'Pre-update snapshot failed. The update will not proceed.' >&2; return 1; }
        [[ $pre =~ ^[0-9]+$ ]] || { echo 'Could not verify the snapshot ID.' >&2; return 1; }
        printf 'snapshot_pre=%s\n' "$pre" >> "$log/status"
      fi
    fi
  fi
  if [[ -z $pre ]]; then
    echo 'NoxArk did not create an automatic snapshot. Use Btrfs Assistant/Timeshift or your configured recovery method.'
    read -r -p 'Do you confirm that another tested recovery method is available and want to continue? [y/N] ' answer || return 0
    [[ $answer == y || $answer == Y || $answer == s || $answer == S ]] || { printf 'phase=cancelled\n' >> "$log/status"; return 0; }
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
      printf 'snapshot_post=failed\n' >> "$log/status"; echo 'Post-update snapshot failed; keep the pre-update snapshot and review Snapper.' >&2
    fi
  fi
  if ((rc==0)); then
    echo 'Review .pacnew/.pacsave files (list only; no merging):'
    if command -v pacdiff >/dev/null; then sudo pacdiff -o | tee "$log/pacnew" || echo 'Incomplete check'; fi
    systemctl --failed --no-pager | tee "$log/failed-services" || true
    desktop_verify_config && printf 'hyprland_config=ok\n' >> "$log/status" || {
      printf 'hyprland_config=review\n' >> "$log/status"; echo 'Review the Hyprland configuration before rebooting.'; }
    if command -v VirtualBox >/dev/null; then echo 'After rebooting, verify vboxdrv and DKMS in NoxArk Virtualization.'; fi
    echo 'Review kernel, network and service changes. Reboot after saving your work; no automatic reboot.'
  else
    echo 'Pacman did not complete the operation. Read the errors; do not reboot or force another update before assessing recovery.'
  fi
  printf 'Log: %s\n' "$log"
  return "$rc"
)
maintenance_health() {
  local selection
  [[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} ]] || return 1
  echo 'Local disks (no serial numbers):'
  lsblk -dnpo NAME,SIZE,TYPE,ROTA || return 1
  echo 'SMART: health check only, no tests started.'
  read -r -p 'Whole disk device (Enter to skip): ' selection || return 0
  if [[ -n $selection ]]; then
    [[ $selection =~ ^/dev/[A-Za-z0-9._/-]+$ ]] && lsblk -dnpo NAME,TYPE | awk '$2=="disk"{print $1}' | grep -Fxq -- "$selection" || {
      echo 'Unrecognized device; SMART will not be run.' >&2; return 1; }
    sudo smartctl -H "$selection" || echo 'SMART requires review; this is not a complete test.'
  fi
  echo 'Firmware: check available updates; no firmware installation.'
  read -r -p 'Check firmware with fwupdmgr? [y/N] ' selection || return 0
  if [[ $selection == y || $selection == Y || $selection == s || $selection == S ]]; then fwupdmgr get-updates || echo 'Firmware: no updates or check unavailable; review the message.'; fi
}
