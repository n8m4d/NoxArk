#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$root/lib/base.sh"
source "$root/lib/desktop.sh"
source "$root/lib/inspect.sh"
source "$root/lib/modules.sh"
source "$root/lib/connectivity.sh"
source "$root/lib/maintenance.sh"
source "$root/lib/virtualization.sh"
sub=${1:---help}
if (($#)); then shift; fi
keyboard=
if [[ $sub == module-plan || $sub == module-install ]]; then
  [[ $# == 1 ]] || { echo "Usage: $sub <module>" >&2; exit 2; }
  module_selected=$1
  shift
fi
if (($#)); then
  [[ $# == 2 && $1 == --kb && $2 =~ ^(latam|es|us|us-intl)$ && $sub =~ ^(plan|desktop-plan|desktop-install|desktop-update|install)$ ]] || { echo 'Usage: plan|install|desktop-install --kb latam|es|us|us-intl' >&2; exit 2; }
  keyboard=$2
fi
if [[ -z $keyboard && $sub =~ ^(plan|desktop-plan|install|desktop-install|desktop-update)$ ]]; then
  keyboard=$(desktop_selected_keyboard) || exit 1
fi
case $sub in
  --version) printf 'NoxArk %s\n' "$(<"$root/VERSION")" ;;
  --help|-h) echo "NoxArk $(cat "$root/VERSION") · plan | install [--kb latam|es|us|us-intl] | doctor | baseline | desktop-plan | desktop-deps | desktop-install | desktop-start | desktop-verify | desktop-restore | rollback | desktop-update | desktop-deactivate | desktop-reactivate | connectivity-setup | firewall-setup | maintenance-check | maintenance-status | maintenance-update | maintenance-health | auth-status | virtualization-status | virtualbox-usb | modules | module-plan <module> | module-install <module>" ;;
  connectivity-setup) baseline >/dev/null; connectivity_setup ;;
  firewall-setup) baseline >/dev/null; firewall_setup ;;
  maintenance-check) exec python3 -B "$root/config/maintenance_core.py" check ;;
  maintenance-status) exec python3 -B "$root/config/maintenance_core.py" status ;;
  maintenance-update) baseline >/dev/null; maintenance_update ;;
  maintenance-health) baseline >/dev/null; maintenance_health ;;
  auth-status) exec bash "$root/config/nx-auth" status ;;
  virtualization-status) virt_status ;;
  virtualbox-usb) baseline >/dev/null; virt_usb ;;
  modules) module_catalog ;;
  module-plan) baseline >/dev/null; module_plan "$module_selected" ;;
  module-install) baseline >/dev/null; module_install "$module_selected" ;;
  baseline) baseline ;;
  doctor) doctor ;;
  plan) plan ;;
  install) exec bash "$root/install.sh" --kb "$keyboard" ;;
  desktop-plan) echo "Destination $store · Keyboard $keyboard"; printf '%s\n' "${packages[@]}" ;;
  desktop-deps) baseline >/dev/null; desktop_packages ;;
  desktop-install|desktop-update) baseline >/dev/null; desktop_install ;;
  desktop-preflight) baseline >/dev/null; desktop_preflight ;;
  desktop-deactivate) baseline >/dev/null; desktop_deactivate ;;
  desktop-reactivate) baseline >/dev/null; desktop_reactivate ;;
  desktop-start) baseline >/dev/null; desktop_start ;;
  desktop-verify) baseline >/dev/null; desktop_verify_config ;;
  desktop-restore|rollback) baseline >/dev/null; desktop_restore ;;
  *) echo 'Command unavailable' >&2; exit 2 ;;
esac
