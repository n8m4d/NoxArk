# Milestone: live image and Calamares

**Current status:** ISO Alpha.1 source engineering has begun from preview.11. See `iso/` and [the live/installer qualification checklist](iso-testing.md). The existing desktop and actual installer release gates below are independent.
This is an English-first, bilingual-welcome desktop candidate, not a tested ISO. The next phase is a reproducible archiso profile and independently built/pinned Calamares, with signed artifacts. Keep Arch official repositories and full upgrades; no AUR or proprietary VMware host modules. Review third-party redistribution (e.g. Obsidian, wallpapers, codecs) before publishing binary media.
 
1. Freeze desktop package manifest and test clean installation, update, rollback and real hardware. Verify keyboard, welcome, lock, snapshots including recovery, network/VPN, firewall, sleep, audio, external display and optional VirtualBox. Verify existing user home paths remain intact.
2. Build minimal live profile with installer and NoxArk branding. No login secrets, client contents or preconfigured VPN credentials. Use a live environment with no privileged automatic network scans.
3. Build and validate the installer from pinned upstream source with documented dependencies and package/signature verification. No automatic disk selection, wipe or partitioning. Explicit selection and confirmation, UEFI boot, optional encryption, Btrfs/ext4. Test error handling and offline/online installation.
4. Test VM UEFI boot, installation on blank virtual disk and recovery; then real spare hardware. Verify bootloader, network, updates, rollback and signatures. Label experimental media accordingly; publish 1.0 only after acceptance.
