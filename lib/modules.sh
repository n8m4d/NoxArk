# Optional modules without AUR, group or service changes.
# All arguments are declarative identifiers, never evaluated as code.
module_catalog() {
  local module repo package purpose
  while IFS=$'\t' read -r module repo package purpose; do
    [[ -z $module || $module == \#* ]] && continue
    printf '%-14s %-8s %-23s %s\n' "$module" "$repo" "$package" "$purpose"
  done < "$root/packages/modules.tsv"
  local suite category version
  while IFS=$'\t' read -r suite category repo package version; do
    [[ -z $suite || $suite == \#* ]] && continue
    printf '%-14s %-8s %-23s DarkArc / %s\n' "$suite" "$repo" "$package" "$category"
  done < "$root/packages/darkarc.tsv"
  echo 'Subsets: darkarc-network, darkarc-audit, darkarc-wireless, darkarc-forensics.'
  echo 'Virtualization: modules add headers for installed official kernels.'
}
module_targets() {
  local selected=$1 module repo package purpose found=0
  if [[ $selected =~ ^(audit30|audit70|darkarc-network|darkarc-audit|darkarc-wireless|darkarc-forensics)$ ]]; then
    darkarc_targets "$selected"; return $?
  fi
  [[ $selected =~ ^(defense|productivity|training|privacy|connectivity|recovery-btrfs|greeter|backup|virtualization-vbox)$ ]] || {
    echo 'Invalid module; use modules to view the catalog.' >&2; return 2; }
  while IFS=$'\t' read -r module repo package purpose; do
    [[ $module == "$selected" ]] || continue
    [[ $repo =~ ^(core|extra)$ && $package =~ ^[a-z0-9][a-z0-9+._-]*$ && -n $purpose ]] || {
      echo 'Invalid module manifest.' >&2; return 2; }
    printf '%s/%s\n' "$repo" "$package"
    found=1
  done < "$root/packages/modules.tsv"
  ((found)) || return 2
  if [[ $selected == virtualization-vbox ]]; then
    virt_headers || return 1
  fi
  return 0
}
darkarc_targets() {
  local selected=$1 suite category repo package version found=0
  local -A seen=()
  while IFS=$'\t' read -r suite category repo package version; do
    [[ -z $suite || $suite == \#* ]] && continue
    [[ $selected == "$suite" || $selected == "darkarc-$category" ]] || continue
    [[ $suite =~ ^(audit30|audit70)$ && $category =~ ^(network|audit|wireless|forensics)$ && $repo =~ ^(core|extra)$ && $package =~ ^[a-z0-9][a-z0-9+._-]*$ && -n $version ]] || {
      echo 'Invalid DarkArc inventory.' >&2; return 2; }
    if [[ -z ${seen[$package]:-} ]]; then
      printf '%s/%s\n' "$repo" "$package"
      seen[$package]=1; found=1
    fi
  done < "$root/packages/darkarc.tsv"
  ((found)) || return 2
}
module_plan() {
  local entries target package missing=0
  entries=$(module_targets "$1") || return $?
  while IFS= read -r target; do
    package=${target#*/}
    # Even installed packages must resolve in the official local catalog.
    if ! pacman -Si "$target" >/dev/null 2>&1; then
      printf 'Unresolved: %s\n' "$target"; missing=1
    elif pacman -Qq "$package" >/dev/null 2>&1; then
      printf 'Present: %s\n' "$target"
    else
      printf 'Pending: %s\n' "$target"
    fi
  done <<< "$entries"
  ((missing == 0))
}
module_install() {
  local selected=$1 entries answer target package state log rc=0
  local -a targets=()
  entries=$(module_targets "$selected") || return $?
  module_plan "$selected" || return $?
  if [[ $selected == virtualization-vbox ]]; then
    virt_preflight || return 1
    echo 'Official packages may install DKMS hooks and module load files. Services are not manually enabled.'
  elif declare -F virt_no_guests >/dev/null; then
    virt_no_guests || return 1
  fi
  while IFS= read -r target; do targets+=("$target"); done <<< "$entries"
  echo 'A normal full Arch update will run and official module packages will be installed.'
  echo 'Review conflicts and proposed changes in pacman. No services are activated and no captures, audits or connections are performed.'
  read -r -p 'Continue? [y/N] ' answer || return 0
  [[ $answer == y || $answer == Y || $answer == s || $answer == S ]] || return 0
  umask 077
  state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/module-transactions
  mkdir -p "$state"
  log=$(mktemp -d "$state/$selected.XXXXXX")
  printf 'module=%s\n' "$selected" > "$log/status"
  pacman -Q > "$log/before" || { echo 'Could not record the initial inventory.' >&2; return 1; }
  sudo pacman -Syu --needed "${targets[@]}" || rc=$?
  pacman -Q > "$log/after" || { echo 'Could not record the final inventory.' >&2; return 1; }
  LC_ALL=C sort "$log/before" > "$log/before.sorted"
  LC_ALL=C sort "$log/after" > "$log/after.sorted"
  LC_ALL=C comm -13 "$log/before.sorted" "$log/after.sorted" > "$log/added-or-updated"
  printf 'pacman_exit=%s\n' "$rc" >> "$log/status"
  echo "Change log: $log"
  ((rc == 0)) || { echo 'Pacman did not finish successfully. Review its messages before retrying.' >&2; return "$rc"; }
  for target in "${targets[@]}"; do
    package=${target#*/}
    pacman -Qq "$package" >/dev/null 2>&1 || { echo "Missing $package" >&2; return 1; }
  done
  printf 'verified=1\n' >> "$log/status"
}
