# NoxArk ISO Alpha — qualification checklist

This milestone is a live-media engineering candidate built from the tested desktop preview. It is not a production installer, an invitation to erase an existing system, or a stable 1.0 release. The first live build and the installer have separate release gates. Keep the existing laptop installation and repository intact.

## Build environment

A disposable x86_64 Arch builder VM remains an excellent isolation option. Recommended starting resources: 4–6 virtual CPUs, 8–12 GiB RAM, and an 80 GiB dynamically allocated virtual disk (at least 40 GiB free after the Arch installation). Enable UEFI, use NAT networking, disable shared host folders and do not pass through physical storage devices. A fresh builder workspace is required. Preserve a VM snapshot or create a new VM for subsequent builds. After a successful build, copy only the ISO, its checksum and `SOURCE.json` through a dedicated empty transfer location; do not expose the host home directory. Verify the transferred SHA256 again. Do not attach client evidence, password stores, VPN credentials or personal home directories.

If a VM cannot build reliably, explicitly select the native x86_64 Arch/NoxArk builder mode instead. Back up the system and important data independently, close unrelated workloads, use a fresh local build directory outside the checkout, ensure at least 40 GiB free, and disconnect external/evidence disks. Prefer Archiso’s supported rootless mode if preflight confirms the subordinate UID/GID mapping; any root fallback must be explicitly chosen and confined to a private mount namespace. Do not change host security settings just to make a rootless probe pass. Never remove a failed work tree while it may contain mounted or bind-mounted filesystems. Build is image generation only; separate disposable VM or spare-disk testing remains the installation gate.

Verify the source manifest before running anything and read the ISO build guide. Keep the official Arch package signature checks enabled; a signed package is not a substitute for a pinned, reviewed build specification. Never use `SigLevel=Never`, skip upstream Calamares signature verification, or fetch a random third-party binary to unblock the build.

## Recorded first physical boot — Alpha.1
- Native build and SHA256 verified by the tester. The audited passwd/shadow and home/root contents contained the intended locked Live account and root, not the existing installed home.
- ThinkPad T14s reached UEFI tty1, automatically logged in as noxark-live. Archiso's copy-to-RAM session had a read-only squashfs and temporary overlay; the original bootmnt guard failed. A temporary launcher using findmnt reached Hyprland, Waybar, dock and Welcome. No installation was attempted.
- Alpha.1 Wi-Fi adapter detected, unlocked and associated successfully using an ordinary-user private connection; system-wide connection creation requested locked root authentication. Caskaydia Nerd Font was installed but only resolved correctly after user fc-cache -f. Alpha.2 source incorporates these fixes and corrects the mounted-root check without granting privileges. Alpha.3 preserves Alpha.2 fixes and adds the p13 collection. Alpha.4 diagnoses archive DNS failures and retries transient errors before workspace creation. Alpha.4 physical boot and first-round checks are documented below. Installer and release gates remain outstanding.

## Physical validation — Alpha.4, 31 December 2026
- ThinkPad T14s: native ISO checksum OK, USB UEFI boot into Hyprland automatically; no temporary launcher/font fix.
- Live /etc/os-release reports Alpha.4, only loop0 mounted as airootfs, internal NVMe partitions unmounted, Caskaydia font matched. Wi-Fi and Firefox/YouTube, audio and microphone, desktop applications, wallpapers, input gestures and captures reported working.
- Both system and user service-failure lists empty. RAM 30 GiB total, 4.1 GiB used, 26 GiB available; 1.9 GiB copied image and 187 MiB (73%) of 256 MiB temporary writable overlay in use.
- Blueman failed: bluetooth.service installed but disabled/inactive; hci0 detected and hard/soft unblocked. Alpha.5 reproduces the vendor bluetooth.target enablement and D-Bus alias, uses explicit unprivileged multimedia events and expands RAM-backed overlay to 2 GiB. Verify BlueZ service, pairing a test device, A2DP playback and mic where supported, Fn volume/brightness/radios, plain F keys, and /run/archiso/cowspace after new boot. Do not turn off both radios during an active remote session. No user data or disk writes.
- Legacy memdiskfind warning did not stop Alpha.4's UEFI boot. Alpha.5 removes only the inherited memdisk hook from the UEFI-only initramfs; verify no regression.

## Live ISO gate — a second VM, initially with no virtual disk

| Check | Pass condition |
| --- | --- |
| Artifact integrity | Build produced one ISO and recorded SHA256; verify the checksum before attaching it. |
| UEFI boot | Firmware starts the NoxArk live menu; there is no fallback to the builder disk. |
| Live session | An ordinary live user reaches Hyprland; no persistent user/password, root shell or unattended privilege grant. |
| Desktop | Wofi/Super+A, Kitty/Super+Q, Yazi/Super+E, welcome, wallpapers, US International and three-finger gesture settings work. |
| Network | NetworkManager, Bluetooth and IP privacy UI behave as expected; no VPN credential or automatic scan. |
| Security | No remote services listening by default, no private host paths copied, no default client evidence, and no automatic installer/partition operation. |
| Reliability | Audio, time, browser and external display where supported; suspend and lock are deliberately unavailable in the locked live account. Test installed locker/suspend separately. Record failures and logs rather than bypassing checks. |

VirtualBox can test the UEFI boot and desktop with a separate VM and no attached hard disk. Set the video controller to VMSVGA and appropriate VRAM; verify graphics and input in the VM, not just boot menu appearance. Bare-metal graphics and wireless drivers require separate later testing.

## Calamares qualification — only after the live gate and source verification

- Build a pinned Calamares package from its authentic upstream signed release, verify the dependency/ABI set against the Arch snapshot, and record package hashes. Configure from the exact verified module schemas; do not assume configuration from older distributions is compatible.
- Test a second disposable VM with exactly one newly created empty virtual disk, explicit target selection and summary confirmation. Do not use a physical disk, host USB storage or the daily-use machine. First qualify UEFI/systemd-boot; GRUB is a separately validated option, not an automatic replacement.
- Validate Ext4/Btrfs and encryption separately; if a filesystem or encryption path is untested, leave it unavailable rather than imply support. Snapshot configuration and restoration belong to the installed system, not to the live overlay.
- Verify the installed machine boots without the ISO, starts the NoxArk session under the new user's own account, has no live credentials or autologin, retains the local recovery policy, clears installer-only services/packages and secrets, and can update/rollback with its own backups. Check the boot menu title, boot partition, initramfs and encryption handling before release.
- Repeat cancellation, disk-selection and failure paths using deliberately disposable images. A screenshot of the installer alone does not prove a completed or recoverable installation.

## Public release gate

Audit redistribution licenses for all binary packages and artwork. Keep proprietary/unreviewed packages and optional offensive toolkits out of the default ISO until separately cleared. Review package/source licenses, ship notices and corresponding source as applicable, and publish signed artifacts plus an auditable build manifest. Only after clean physical validation should an ISO move beyond alpha. The script-based preview remains available independently throughout this process.
