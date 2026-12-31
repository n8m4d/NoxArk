# Módulos opcionales, sin AUR ni cambios de grupos o servicios.
# Todos los argumentos son identificadores declarativos; nunca se evalúan como código.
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
  echo 'Subconjuntos: darkarc-network, darkarc-audit, darkarc-wireless, darkarc-forensics.'
  echo 'Virtualización: los módulos agregan headers de los kernels oficiales instalados.'
}
module_targets() {
  local selected=$1 module repo package purpose found=0
  if [[ $selected =~ ^(audit30|audit70|darkarc-network|darkarc-audit|darkarc-wireless|darkarc-forensics)$ ]]; then
    darkarc_targets "$selected"; return $?
  fi
  [[ $selected =~ ^(defense|productivity|training|privacy|connectivity|recovery-btrfs|greeter|backup|virtualization-vbox)$ ]] || {
    echo 'Módulo inválido; usa modules para consultar el catálogo.' >&2; return 2; }
  while IFS=$'\t' read -r module repo package purpose; do
    [[ $module == "$selected" ]] || continue
    [[ $repo =~ ^(core|extra)$ && $package =~ ^[a-z0-9][a-z0-9+._-]*$ && -n $purpose ]] || {
      echo 'Manifiesto de módulos inválido.' >&2; return 2; }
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
      echo 'Inventario DarkArc inválido.' >&2; return 2; }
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
    # Incluso los instalados deben resolver al catálogo oficial de las bases locales.
    if ! pacman -Si "$target" >/dev/null 2>&1; then
      printf 'Sin resolver: %s\n' "$target"; missing=1
    elif pacman -Qq "$package" >/dev/null 2>&1; then
      printf 'Presente: %s\n' "$target"
    else
      printf 'Pendiente: %s\n' "$target"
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
    echo 'Los paquetes oficiales pueden instalar hooks DKMS y archivos de carga de módulos. No se habilitan servicios manualmente.'
  elif declare -F virt_no_guests >/dev/null; then
    virt_no_guests || return 1
  fi
  while IFS= read -r target; do targets+=("$target"); done <<< "$entries"
  echo 'Se realizará una actualización normal de Arch y se instalarán los paquetes oficiales del módulo.'
  echo 'Revisa los conflictos y cambios propuestos por pacman. No se activan servicios ni se realizan capturas, auditorías o conexiones.'
  read -r -p '¿Continuar? [s/N] ' answer || return 0
  [[ $answer == s || $answer == S ]] || return 0
  umask 077
  state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/module-transactions
  mkdir -p "$state"
  log=$(mktemp -d "$state/$selected.XXXXXX")
  printf 'module=%s\n' "$selected" > "$log/status"
  pacman -Q > "$log/before" || { echo 'No se pudo registrar el inventario inicial.' >&2; return 1; }
  sudo pacman -Syu --needed "${targets[@]}" || rc=$?
  pacman -Q > "$log/after" || { echo 'No se pudo registrar el inventario final.' >&2; return 1; }
  LC_ALL=C sort "$log/before" > "$log/before.sorted"
  LC_ALL=C sort "$log/after" > "$log/after.sorted"
  LC_ALL=C comm -13 "$log/before.sorted" "$log/after.sorted" > "$log/added-or-updated"
  printf 'pacman_exit=%s\n' "$rc" >> "$log/status"
  echo "Registro de cambios: $log"
  ((rc == 0)) || { echo 'Pacman no finalizó correctamente. Revisa sus mensajes antes de repetir.' >&2; return "$rc"; }
  for target in "${targets[@]}"; do
    package=${target#*/}
    pacman -Qq "$package" >/dev/null 2>&1 || { echo "Falta $package" >&2; return 1; }
  done
  printf 'verified=1\n' >> "$log/status"
}
