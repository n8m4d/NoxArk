#!/usr/bin/env bash
# No installer invocation or privileged action is accessible from Alpha.5.
message='NoxArk 1.0 Alpha.5 is a live preview. Calamares installation is disabled until upstream verification, disposable-VM installation and recovery tests are complete. No disks have been changed.'
if command -v zenity >/dev/null; then zenity --info --title='NoxArk Alpha' --text="$message" --width=460
elif command -v notify-send >/dev/null; then notify-send 'NoxArk Alpha' "$message"
else printf '%s\n' "$message"; fi
