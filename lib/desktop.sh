store=${XDG_DATA_HOME:-$HOME/.local/share}/noxark
mapfile -t packages < "$root/packages/desktop.candidates"
# Versioned release directories and private pointers. No existing user dotfiles are modified.
desktop_pointer() {
  local name=$1 target base
  if [[ ! -e $store/$name && ! -L $store/$name ]]; then return 2; fi
  [[ -L $store/$name ]] || { echo "Unexpected pointer: $name" >&2; return 1; }
  target=$(realpath -e "$store/$name") || return 1
  base=$(realpath -e "$store") || return 1
  [[ -d $target && $(dirname "$target") == "$base" && -f $target/VERSION && -f $target/managed.sha256 ]] || {
    echo "Pointer outside a valid deployment: $name" >&2; return 1; }
  printf '%s\n' "$target"
}
# Fresh installs use US International; an update without --kb preserves the current choice.
desktop_selected_keyboard() {
  local target kb rc=0
  target=$(desktop_pointer current) || rc=$?
  if ((rc==2)); then printf 'us-intl\n'; return 0; fi
  ((rc==0)) || return 1
  if [[ -f $target/keyboard.override && ! -L $target/keyboard.override && $(stat -c %s "$target/keyboard.override") -le 32 ]]; then
    kb=$(cat -- "$target/keyboard.override") || return 1
    if [[ $kb =~ ^(latam|es|us|us-intl)$ ]]; then printf '%s\n' "$kb"; return 0; fi
  fi
  kb=$(cat -- "$target/keyboard") || return 1
  [[ $kb =~ ^(latam|es|us|us-intl)$ ]] || { echo 'Invalid keyboard preference; specify --kb explicitly.' >&2; return 1; }
  printf '%s\n' "$kb"
}
desktop_paths() {
  LC_ALL=C find config assets upstream -name .git -prune -o \( -type f -o -type l \) -printf "%y\t%p\t%l\n" | LC_ALL=C sort
}
desktop_verify_release() {
  local target=$1
  [[ -f $target/managed.sha256 && ! -L $target/managed.sha256 ]] || return 1
  (cd "$target" && sha256sum --check --quiet --strict managed.sha256 && { [[ ! -e managed.paths ]] || desktop_paths | cmp -s - managed.paths; })
}
desktop_preflight() {
  local target rc=0
  [[ ! -L $store ]] || { echo 'The NoxArk directory must not be a symlink.' >&2; return 1; }
  [[ ! -e $store || -d $store ]] || return 1
  if [[ -e $store/disabled || -L $store/disabled ]]; then
    echo 'NoxArk is deactivated. Reactivate the profile before updating.' >&2; return 1
  fi
  target=$(desktop_pointer current) || rc=$?
  if ((rc == 2)); then return 0; elif ((rc != 0)); then return 1; fi
  desktop_verify_release "$target" || {
    echo 'Managed files changed or damaged. Update stopped; preserve the deployment and review doctor/rollback.' >&2; return 1; }
}
desktop_locked() (
  umask 077
  [[ ! -L $store ]] || { echo 'Unexpected NoxArk directory.' >&2; return 1; }
  mkdir -p "$store" || return 1
  [[ ! -L $store/.lock && ( ! -e $store/.lock || -f $store/.lock ) ]] || return 1
  exec 9>"$store/.lock" || return 1
  flock -n 9 || { echo 'Another NoxArk operation is in progress.' >&2; return 1; }
  "$@"
)
desktop_link() {
  local name=$1 target=$2 tmp
  [[ ! -e $store/$name || -L $store/$name ]] || return 1
  tmp=$(mktemp -d "$store/.links.XXXXXX") || return 1
  ln -s "$target" "$tmp/link" && mv -Tf "$tmp/link" "$store/$name" || { rmdir "$tmp" 2>/dev/null || :; return 1; }
  rmdir "$tmp"
}
# A verified, self-contained copy of the release supplies the installed controller.
desktop_stage_controller() {
  local dest=$1 entry file
  mkdir -p "$dest/control" || return 1
  (cd "$root" && sha256sum -c --quiet --strict SHA256SUMS) || return 1
  # Copy only the checksummed source, never .git or untracked personal files.
  (
    cd "$root" || exit 1
    while IFS= read -r entry; do
      file=${entry:66}
      [[ ${entry:0:64} =~ ^[a-f0-9]{64}$ && ${entry:64:2} == '  ' && -n $file && $file != /* && "/$file/" != */../* && -f $file && ! -L $file ]] || exit 1
      cp --parents -- "$file" "$dest/control/" || exit 1
    done < SHA256SUMS
    cp SHA256SUMS "$dest/control/"
  ) || return 1
  (cd "$dest/control" && sha256sum -c --quiet --strict SHA256SUMS) || return 1
}
desktop_install_launcher() {
  local launcher="$store/noxarkctl" bin="$HOME/.local/bin" tmp
  if [[ -e $launcher || -L $launcher ]]; then
    [[ -f $launcher && ! -L $launcher ]] || return 1
    if ! cmp -s "$root/bin/noxarkctl-installed" "$launcher"; then
      local previous_hash
      previous_hash=$(sha256sum "$launcher") || return 1
      [[ ${previous_hash%% *} == "f981f484aa0d4d7224d3c9d71c7600e368dea88587718d35134791e67823ca86" ]] || {
        echo "Unrecognized NoxArk launcher: $launcher. It will not be overwritten." >&2; return 1; }
      tmp=$(mktemp "$store/.launcher.XXXXXX") || return 1
      install -m 700 "$root/bin/noxarkctl-installed" "$tmp" && mv -T "$tmp" "$launcher" || return 1
    fi
  else
    tmp=$(mktemp "$store/.launcher.XXXXXX") || return 1
    install -m 700 "$root/bin/noxarkctl-installed" "$tmp" && mv -T "$tmp" "$launcher" || return 1
  fi
  if [[ -L $bin || ( -e $bin && ! -d $bin ) ]]; then
    echo "Use directly: $launcher" >&2; return 0
  fi
  mkdir -p "$bin" || return 1
  if [[ ! -e $bin/noxarkctl && ! -L $bin/noxarkctl ]]; then
    ln -s "$launcher" "$bin/noxarkctl" || return 1
  elif [[ ! -L $bin/noxarkctl || $(readlink "$bin/noxarkctl") != "$launcher" ]]; then
    echo "The existing command is preserved; use $launcher" >&2
  fi
}
desktop_install() { desktop_locked desktop_install_inner; }
desktop_install_inner() {
  local dest fingerprint current='' ver rc=0
  desktop_preflight || return 1
  if [[ -e $store/disabled || -L $store/disabled ]]; then
    echo 'NoxArk is deactivated. Use desktop-reactivate before updating.' >&2; return 1
  fi
  desktop_pointer previous >/dev/null || rc=$?
  ((rc==0 || rc==2)) || return 1
  rc=0
  current=$(desktop_pointer current) || rc=$?
  ((rc==0 || rc==2)) || return 1
  [[ ${keyboard:-us-intl} =~ ^(latam|es|us|us-intl)$ ]] || return 1
  ver=$(<"$root/VERSION")
  [[ $ver =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[a-z0-9.]+)?$ ]] || return 1
  fingerprint=$(cd "$root" && { sha256sum SHA256SUMS; echo "${keyboard:-us-intl}"; } | sha256sum) || return 1
  if [[ -n $current && -f $current/source.id && $(cat "$current/source.id") == "$fingerprint" && $(desktop_selected_keyboard) == "${keyboard:-us-intl}" && -d $current/control && -L $store/controller && -x $store/noxarkctl ]]; then
    desktop_install_launcher || return 1
    (cd "$current/control" && sha256sum -c --quiet --strict SHA256SUMS) || return 1
    desktop_link controller "$current" || return 1
    echo 'The profile is already up to date. The previous deployment is preserved.'
    return 0
  fi
  dest=$(mktemp -d "$store/$ver.XXXXXX") || return 1
  printf "%s\n" "$fingerprint" > "$dest/source.id" || return 1
  cp -R "$root"/{assets,config,VERSION} "$dest/" || return 1
  chmod 700 "$dest/config/nx-media" "$dest/config/nx-ui" "$dest/config/nx-net" "$dest/config/nx-sandbox" "$dest/config/nx-guard" "$dest/config/nx-keyboard" "$dest/config/nx-code" "$dest/config/nx-guard-run" "$dest/config/nx-firewall-setup" "$dest/config/nx-maintenance" "$dest/config/nx-maintenance-terminal" "$dest/config/nx-auth" "$dest/config/nx-auth-terminal" "$dest/config/nx-capture" "$dest/config/nx-toolkit-terminal" "$dest/config/nx-virt-terminal" || return 1
  cp "$root/packages/darkarc.tsv" "$dest/config/toolkit.tsv" || return 1
  printf "%s\n" "${keyboard:-us-intl}" > "$dest/keyboard" || return 1
  cp "$dest/config/zsh/zshrc" "$dest/config/zsh/.zshrc" || return 1
  install_yazi_plugins "$dest" || { echo "The profile was not activated. Check the GitHub connection and retry." >&2; return 1; }
  (cd "$dest" && desktop_paths > managed.paths) || return 1
  (cd "$dest" && { find config assets upstream -name .git -prune -o -type f -print0; printf "%s\0" VERSION keyboard plugins.rev source.id managed.paths; } | sort -z | xargs -0 sha256sum > managed.sha256) || return 1
  desktop_verify_release "$dest" || return 1
  desktop_stage_controller "$dest" || return 1
  desktop_install_launcher || return 1
  # Keep the controller independent of the profile pointer, including rollback to legacy releases.
  desktop_link controller "$dest" || return 1
  if [[ -n $current ]]; then desktop_link previous "$current" || return 1; fi
  desktop_link current "$dest" || return 1
  echo "Profile ready at $dest"
}
desktop_restore() { desktop_locked desktop_restore_inner; }
desktop_restore_inner() {
  local previous current
  previous=$(desktop_pointer previous) || { echo 'No valid previous version.' >&2; return 1; }
  current=$(desktop_pointer current) || return 1
  [[ $previous != "$current" ]] || { echo 'The previous pointer matches the current one.' >&2; return 1; }
  desktop_verify_release "$previous" || { echo 'The previous version has changes or damage; it will not be activated.' >&2; return 1; }
  # Preserve both directories; remove the previous pointer only after activation.
  desktop_link current "$previous" || return 1
  unlink "$store/previous"
  echo "Restored: $previous; replaced deployment remains at $current"
}
desktop_deactivate() { desktop_locked desktop_deactivate_inner; }
desktop_deactivate_inner() {
  local target
  [[ ! -e $store/disabled && ! -L $store/disabled ]] || { echo 'A deactivated profile already exists.' >&2; return 1; }
  target=$(desktop_pointer current) || return 1
  # Rename is atomic within the store and retains all user files and packages.
  mv -T "$store/current" "$store/disabled" || return 1
  echo "NoxArk deactivated: $target. All files and packages preserved."
}
desktop_reactivate() { desktop_locked desktop_reactivate_inner; }
desktop_reactivate_inner() {
  local target
  [[ ! -e $store/current && ! -L $store/current ]] || { echo 'An active profile already exists.' >&2; return 1; }
  target=$(desktop_pointer disabled) || return 1
  desktop_verify_release "$target" || return 1
  mv -T "$store/disabled" "$store/current" || return 1
  echo "NoxArk reactivated: $target"
}
desktop_packages() {
  local p
  local -a targets=()
  for p in "${packages[@]}"; do
    if pacman -Si "extra/$p" >/dev/null 2>&1; then targets+=("extra/$p");
    elif pacman -Si "core/$p" >/dev/null 2>&1; then targets+=("core/$p");
    else echo "Package unavailable: $p" >&2; return 1; fi
  done
  # Only a full system upgrade is supported on Arch; never refresh selected packages alone.
  desktop_preflight || return 1
  if declare -F virt_no_guests >/dev/null; then virt_no_guests || return 1; fi
  local audit_state transaction rc=0
  umask 077
  audit_state=${XDG_STATE_HOME:-$HOME/.local/state}/noxark/package-transactions
  mkdir -p "$audit_state" || return 1
  transaction=$(mktemp -d "$audit_state/desktop.XXXXXX") || return 1
  pacman -Q > "$transaction/before" || return 1
  printf 'Desktop packages: full Arch upgrade and pacman confirmation.\n' >&2
  sudo pacman -Syu --needed "${targets[@]}" || rc=$?
  pacman -Q > "$transaction/after" || return 1
  LC_ALL=C sort "$transaction/before" > "$transaction/before.sorted"
  LC_ALL=C sort "$transaction/after" > "$transaction/after.sorted"
  LC_ALL=C comm -13 "$transaction/before.sorted" "$transaction/after.sorted" > "$transaction/added-or-updated"
  printf 'pacman_exit=%s\n' "$rc" > "$transaction/status"
  printf 'Inventory: %s\n' "$transaction" >&2
  ((rc == 0)) || { echo 'Pacman did not finish; the new profile will not be activated.' >&2; return "$rc"; }
  for p in "${packages[@]}"; do
    pacman -Qq "$p" >/dev/null 2>&1 || { printf 'Missing: %s\n' "$p" >&2; return 1; }
  done
  printf 'verified=1\n' >> "$transaction/status"
}
desktop_prepare_session() {
  NOXARK_HOME=$(desktop_pointer current) || { echo 'Run desktop-install first.' >&2; return 1; }
  desktop_verify_release "$NOXARK_HOME" || { echo 'Damaged managed files; review doctor or rollback.' >&2; return 1; }
  NOXARK_KB=$(cat -- "$NOXARK_HOME/keyboard") || return 1
  [[ $NOXARK_KB =~ ^(latam|es|us|us-intl)$ ]] || return 1
  export NOXARK_HOME NOXARK_KB
  export YAZI_CONFIG_HOME="$NOXARK_HOME/config/yazi"
  export XDG_DATA_DIRS="$NOXARK_HOME/config/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
  export XDG_CONFIG_DIRS="$NOXARK_HOME/config:$NOXARK_HOME/config/xdg:${XDG_CONFIG_DIRS:-/etc/xdg}"
  export PATH="$NOXARK_HOME/config:$store:$PATH"
  if [[ -f "$NOXARK_HOME/config/session-theme.sh" ]]; then source "$NOXARK_HOME/config/session-theme.sh"; fi
}
desktop_verify_config() (
  desktop_prepare_session || exit 1
  command -v hyprland >/dev/null || { echo 'hyprland is missing.' >&2; exit 1; }
  hyprland --config "$NOXARK_HOME/config/hypr/hyprland.lua" --verify-config
)
desktop_start() {
  [[ -z ${WAYLAND_DISPLAY:-} && -z ${DISPLAY:-} && -z ${SSH_CONNECTION:-} ]] || { echo 'Start from a free local TTY.'; return 1; }
  local cmd
  for cmd in start-hyprland hyprctl kitty waybar swaybg fastfetch zsh python wofi yazi mako nvim firefox hyprlock hypridle code nm-connection-editor; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd. Check desktop-deps." >&2; return 1; }
  done
  desktop_prepare_session || return 1
  exec start-hyprland -- --config "$NOXARK_HOME/config/hypr/hyprland.lua"
}

install_yazi_plugins() {
  local dest=$1 src="$1/upstream" plugins="$1/config/yazi/plugins" path name
  local revision actual
  revision=$(<"$root/packages/yazi-plugins.rev")
  [[ $revision =~ ^[0-9a-f]{40}$ ]] || return 1
  git init -q "$src" || return 1
  git -C "$src" fetch --depth 1 https://github.com/yazi-rs/plugins.git "$revision" || return 1
  git -C "$src" checkout --detach "$revision" || return 1
  actual=$(git -C "$src" rev-parse HEAD) || return 1
  [[ $actual == "$revision" ]] || { echo 'The plugin revision does not match.' >&2; return 1; }
  printf '%s\n' "$actual" > "$dest/plugins.rev" || return 1
  mkdir -p "$plugins" || return 1
  for path in "$src"/*.yazi; do
    name=${path##*/}
    [[ -d $path && ! -L $path && $name != mactag.yazi ]] || continue
    ln -s "../../../upstream/$name" "$plugins/$name" || return 1
  done
  for name in compress mount vcs-files smart-filter chmod smart-paste diff; do
    [[ -f "$plugins/$name.yazi/main.lua" ]] || { echo "Missing $name.yazi" >&2; return 1; }
  done
}
