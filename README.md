# NoxArk

**NoxArk · Arch-based Hyprland desktop · 0.9.9-preview.14 “Hardware Controls”**

NoxArk is a cyan and violet cybersecurity workstation built on Arch Linux. It includes a legible terminal, graphical maintenance, optional lab toolkits, recovery tools and a bilingual first-run guide. This preview is an additive desktop installation, not a standalone ISO or a certified security product.

![NoxArk desktop design reference](referencias/NoxArk_Escritorio.png)

## Install or update

Use an updated x86_64 Arch installation with systemd, an ordinary user with sudo, internet access and working graphics. Back up personal files and confirm a recovery method before package updates. From a free local TTY:

```bash
git clone --depth 1 https://github.com/n8m4d/NoxArk.git ~/NoxArk-src
cd ~/NoxArk-src
grep -Fxq "0.9.9-preview.14" VERSION
sha256sum -c --quiet --strict SHA256SUMS
bash install.sh
```

For an existing NoxArk checkout, update the source and verify it, then deploy the profile. The wallpaper manager uses the official Arch `python-pillow` package for image normalization; preview.14 adds native multimedia controls and the official brightnessctl/playerctl dependencies, preserving preview.13 artwork. Review the full dependency transaction and recovery before confirming:

```bash
cd ~/NoxArk
git pull --ff-only
grep -Fxq "0.9.9-preview.14" VERSION
sha256sum -c --quiet --strict SHA256SUMS
bash noxark.sh desktop-deps
bash noxark.sh desktop-update
```

Older releases need any missing dependencies first: `bash noxark.sh desktop-deps` (full Arch update, interactive confirmation). Do not install from an unverified checkout. The bundled checksums detect file changes, not publisher authenticity.

NoxArk keeps release directories, an independent controller and rollback in the user's local data directory. After logging out, start from a free local TTY with `~/.local/bin/noxarkctl desktop-start`, or select the previously configured NoxArk SDDM session. Do not launch a second session from Kitty. See [standalone controller](docs/standalone.md) and [metal validation](docs/metal.md).

## Getting started

Open **Super+A → NoxArk Welcome** for an offline English/Spanish guide with shortcuts, package management, maintenance, recovery, network privacy, capture and virtualization. The guide opens at login until you check **Don’t show at startup**. It can always be reopened from Wofi, and the preference can be unchecked there. The default interface is English, with an explicit EN/ES language switch. US International remains the default keyboard, with other layouts selectable from Wofi. Laptop Fn keys emitting standard XF86 media events control volume, mute, microphone, screen/keyboard backlight, playback and Wi-Fi/Bluetooth. The RFKill/airplane key opens explicit radio choices when reported to the compositor; firmware-handled keys remain firmware-controlled. No ordinary F1–F12 bindings, sudo, or blanket authorization.

| Shortcut | Action |
|---|---|
| Super+A | Wofi application menu |
| Super+Q | Kitty / Fastfetch |
| Super+E | Yazi file manager |
| Super+F | Firefox |
| Super+C | Close window |
| Super+W | Cycle wallpaper |
| Super+M | Maintenance center |
| Super+P | Hide/show IP in Waybar |
| Super+G | Guard |
| Super+L | Lock screen |
| Super+N | Neovim |
| Super+X | Session menu |
| Super+V | Toggle floating |
| Super+1–5 | Switch workspace |
| Super+Shift+1–5 | Move window |
| Print / Super+Print | Region / full screenshot |
| Super+Shift+R | OBS Studio (manual recording) |
| Super+Shift+Q | Emergency Kitty terminal |

Wofi displays graphical applications with 36 px icons, and refreshes the application list every time it opens. Terminal-only utilities are excluded from the list but remain available via Kitty or shortcuts. Yazi is the explicit exception and opens directly in Kitty. Native apps retain their own names and icon identifiers; only NoxArk utilities have custom cyan/violet icons. Duplicate legacy aliases are hidden without removing any installed app. See [application menu](docs/menu.md).

Three-finger horizontal swipes switch workspaces; natural scrolling is enabled for the touchpad. Kitty uses CaskaydiaMono Nerd Font Mono SemiBold at 16 pt. Open **Super+A → NoxArk Wallpapers** to choose included or personal images independently for desktop, lock screen and optional SDDM sign-in. Choose image folders and see each surface’s saved source. The sign-in screen uses a graphical administrator authorization dialog; the application itself stays unprivileged. See [Wallpapers](docs/wallpapers.md). A consistent dark GTK/Qt theme, Code - OSS, Obsidian and CherryTree are included. Existing personal evidence, notes and screenshots are not renamed; fresh paths use English.

## Identity

Fastfetch displays NoxArk. For the optional system-wide name, after verifying source checksums run `sudo python3 branding/os_identity.py apply`. This keeps `ID=arch` for compatibility and backs up the original name. No change to Arch-owned release file or packages. Undo with `sudo python3 branding/os_identity.py restore`. Existing NoxArk greeters can be updated to English with `bash greeter/update-english.sh` after verification. See [Welcome and identity](docs/welcome.md).

## Packages and safe maintenance

Use official Arch repositories. Search with `pacman -Ss NAME`; inspect with `pacman -Si NAME`; install with `sudo pacman -Syu --needed NAME` after reviewing Arch news and recovery. Never refresh databases alone or perform partial upgrades. Maintenance (Super+M) checks updates, security advisories, disk health and services; actual updates always require confirmation. Btrfs Assistant/Snapper or Timeshift provide local snapshots according to filesystem; keep independent encrypted backups. No automatic restore, reboot or firmware update.

NoxArk Toolkits inventories 100 optional DarkArc tools. Open it from Wofi and choose a module plan before installing. Use only on systems you own or are authorized to assess. No scans or attacks execute automatically. Optional VirtualBox uses official packages, DKMS and matching installed kernel headers. Reboot and verify modules; VMware is excluded to protect rolling-release stability.

NetworkManager, Blueman, Mullvad and Firewalld have dedicated launchers. Service activation is explicit. The Waybar IP privacy switch only affects displayed information, not traffic or anonymity. Guard creates scoped file workspaces; it is not suitable for running real malware. High-risk lab work belongs in an isolated disposable VM.

## Release verification and ISO

This release was checked with simulated transactions and local regression tests. Hardware acceptance is still required; use a spare system or disk and test login, updates, snapshot recovery, audio, networking, lock/unlock, keyboard, VM startup and rollback. See [ISO readiness](docs/iso-readiness.md). The independent ISO Alpha engineering profile is now under `iso/`. It does not change the desktop release version, and no bootable binary or installed-system qualification is implied.

Further historical implementation details are retained under [docs](docs/) (some reference guides are in Spanish).

## Optional systemd-boot identity

On a system currently booted with systemd-boot, inspect the real entries using `sudo python3 boot/systemd-boot-identity.py status`. Review `sudo python3 boot/systemd-boot-identity.py plan`; then, if the plan is correct and recovery media are ready, `sudo python3 boot/systemd-boot-identity.py apply` changes only the conventional current entry title. Restore with the same script and `restore`. See [systemd-boot identity](docs/systemd-boot.md). This is not a visual boot splash; no bootloader or boot options are changed.

## Optional GRUB appearance

Raven Eclipse adds the NoxArk identity to an existing conventional Arch GRUB installation. The normal desktop update never changes the boot configuration. Back up the system and separate boot/EFI partitions, verify rescue media, then review [GRUB appearance](docs/grub.md). Apply only on a supported GRUB installation with `sudo python3 grub/appearance.py apply`; restore with `sudo python3 grub/appearance.py restore`. No GRUB installation, EFI/partition changes or automatic reboot.

## NoxArk ISO Alpha.5 (live build source)

The desktop is now **0.9.9-preview.14**. `iso/VERSION` tracks the independent ISO milestone **1.0.0-alpha.5**. This fifth source candidate uses Archiso 92-1, the official completed Arch Linux Archive snapshot (2026-12-29), and a conservative UEFI live session. Alpha.1 booted on a ThinkPad T14s and reached Hyprland via a temporary live-launch correction. Alpha.2 incorporated that correction, private Wi-Fi selector, font-cache initialization and a Live-specific welcome. Alpha.3 preserves all of those fixes and includes the twelve-image Nox-chan collection. Alpha.4 adds bounded archive connectivity retries and explicit DNS/TLS/HTTP diagnostics without modifying the host resolver or weakening verification. Alpha.4 booted and passed desktop, Wi-Fi, audio, microphone and isolation checks on a ThinkPad. Alpha.5 adds BlueZ vendor activation, native multimedia keys, and a 2 GiB temporary write layer; the new image needs physical validation. It is not a finished installer. Calamares and target-disk writes stay disabled until verified upstream source, package/module review, and disposable-VM installation tests pass.

Read [ISO build instructions](iso/README.md) and the [qualification checklist](docs/iso-testing.md) first. On the verified source checkout, inspect a build plan on any host without privilege:

```bash
sha256sum -c --quiet --strict SHA256SUMS
python3 iso/alpha.py plan
```

Compile the experimental binary with the official Archiso 92-1 on an x86_64 Arch builder, preferably rootless on the explicitly selected native host or in the existing disposable VM path. A native builder needs a fresh protected workspace, at least 40 GiB free and a successful preflight. Back up the builder first; use a dedicated build directory rather than the checkout. No disk installation, bootloader modification, USB writing, automatic workspace deletion or publication is performed. See the [native builder instructions](iso/README.md) for the exact commands and privilege modes. The existing desktop version remains unchanged.
