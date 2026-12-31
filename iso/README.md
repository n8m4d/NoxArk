# NoxArk ISO Alpha.5 build source

This is a **live-first source candidate**, based on desktop 0.9.9-preview.14. It does not modify the current NoxArk installation, carry its private files, or install anything automatically. It does not include a compiled ISO or an enabled Calamares installer.

## Build on your own Arch / NoxArk workstation

Archiso 92-1 supports ordinary-user builds through user namespaces. Prefer this mode when the VM is unavailable; unlike root-building, package extraction and build hooks run in mapped namespaces. Use a full official Arch x86_64 installation with Archiso dependencies and the official Arch keyring already installed. Check and install only reviewed official packages yourself; this project never installs host dependencies, modifies subuid/subgid maps, changes sysctls, mounts USB media, touches partitions, invokes bootctl/grub-install, or writes a physical disk.

Keep a backup and close unrelated software/VMs. Use a NEW workspace outside the source checkout, under your own home on internal local ext4/Btrfs/XFS/F2FS with at least **40 GiB free**. No spaces/symlinks/network filesystems/USB paths or pre-existing work directories. From the verified release:

    sha256sum -c --quiet --strict SHA256SUMS
    python3 iso/alpha.py plan
    python3 iso/alpha.py preflight --workspace "$HOME/noxark-alpha-native" --native
    python3 iso/alpha.py build --workspace "$HOME/noxark-alpha-native" --confirm-native-arch

The preflight is read-only (including archive URL HEAD checks and a private namespace probe), so it creates no workspace, does not acquire packages and cannot start the build. If the archive probe encounters a transient DNS, connection or HTTP service failure, it retries up to three attempts per repository, with 2- and 5-second pauses. It reports the URL, curl and HTTP codes and relevant diagnostics; permanent failures still stop before any workspace creation. For DNS error 6, run `getent ahosts archive.archlinux.org` and `resolvectl status`, reconnect if needed, and repeat preflight. Persistent DNS failures must be resolved on the host or network; the builder never modifies resolvers, VPN, firewall, or global networking settings, changes mirrors, or disables signature/TLS verification. The ordinary-user build is explicit and uses the official mkarchiso rootless path rather than sudo. It requires actual UID/GID namespace mappings of at least 65536 IDs, including mapped namespace root, and newuidmap/newgidmap. If the check fails, do not blindly edit /etc/subuid, /etc/subgid or kernel settings; review official Arch user-namespace documentation first. Alpha.1 successfully built rootlessly on the ThinkPad; native package hooks or namespace restrictions may still fail on another host.

### Rebuild Alpha.5 using the existing package cache

A slow or intermittent archive connection can cause pacstrap to fail before airootfs creation. The Alpha pacman profile now uses two parallel downloads and the official `DisableDownloadTimeout` option; host pacman settings are unchanged, and package signature verification is still required. This does not guarantee archive uptime. A stalled download may wait indefinitely; Ctrl+C can cancel the build, and the old workspace is retained.

After updating the reviewed source and verifying SHA256SUMS, build Alpha.5 into a NEW directory. The example reuses the completed Alpha.4 cache:

    python3 iso/alpha.py preflight --workspace "$HOME/noxark-alpha5-native" --native --reuse-cache "$HOME/noxark-alpha4-native"
    python3 iso/alpha.py build --workspace "$HOME/noxark-alpha5-native" --confirm-native-arch --reuse-cache "$HOME/noxark-alpha4-native"

The prior native build must have a consistent recorded successful or failed result, be Alpha.1 through Alpha.5, have identical archive date and Archiso version, caller-owned real directories, and no visible stale mounts. This copies eligible complete package and signature filenames to a fresh isolated cache (40 GiB free **plus** copied cache size). Pacman still verifies the packages, downloads missing signatures/packages, and does not trust old package bytes by filename alone. Partial downloads, links, FIFOs, databases, keyrings, the old target root and all other files are excluded. Do not run two builds simultaneously against the old workspace; the old files remain intact, and a new pinned keyring is created. No automatic unmount, removal, mirror switch, signature exception or privilege escalation. If it fails again, review the new log and choose another fresh retry workspace. Archiso may print a misleading package success line after pacstrap reports fatal errors; the wrapper refuses such a result even if Archiso returns zero. Never accept an ISO unless build-result.json says iso_built=true and the final checksums exist.

### Explicit native root fallback (only if rootless is unavailable)

Use this only for a confirmed rootless UID/GID mapping or private namespace problem, not to bypass package/version/integrity/signature, storage or network failures. This is less isolated than rootless: the trusted signed Arch package hooks operate with root privileges within a build chroot, not as a security sandbox. Keep the workstation backed up, disconnect unrelated external drives and use the separate preflight and explicit flag; no automatic escalation occurs:

    sudo python3 iso/alpha.py preflight --workspace /var/tmp/noxark-alpha-native-root --native-root
    sudo python3 iso/alpha.py build --workspace /var/tmp/noxark-alpha-native-root --confirm-native-arch-root

Root fallback verifies the ordinary sudo caller, root-owned sticky /var/tmp and private mount namespace. The fresh build directory is directly under /var/tmp, not a user-controlled parent which could be renamed while root builds. The entire root-based mkarchiso command runs under unshare --mount --propagation private --fork. The workspace stays root-private (including potentially privileged extracted files). On successful build only, the completed ISO, checksums, command/result/source records and build log in the out directory are granted to the sudo caller without recursive ownership changes; the rest of the root workspace remains private. If the root build fails, inspect its log with sudo and keep it intact until mounts are reviewed. No cleanup or automatic retries are performed.

## Disposable Arch VM path (still recommended if available)

Use a fresh Arch x86_64 VM, 4 or more vCPUs, 8 GiB RAM recommended / 4 GiB minimum, at least 40 GiB free storage, UEFI and an isolated virtual disk. No attached real drives or shared evidence folders. Install official Archiso 92-1 and prerequisites separately. This old explicit VM path remains available:

    python3 iso/alpha.py prepare --output "$(pwd)/alpha-profile-inspection"
    sudo python3 iso/alpha.py preflight --workspace /var/tmp/noxark-alpha-vm --vm
    sudo python3 iso/alpha.py build --workspace /var/tmp/noxark-alpha-vm --confirm-disposable-arch-vm

The build does not write physical media. It accepts only a new workspace, Arch Linux x86_64, Archiso 92-1 with installed file integrity verified, verified official Arch public keyring package, adequate local space and working namespaces. VM mode retains its conservative loop-control requirement; live rootless mode uses squashfs and UEFI FAT **image files** (no raw block devices). The only privileged host commands are those explicitly invoked in root build mode. All package acquisitions and verification are confined to a separate cache and newly populated Arch public-key verification keyring inside the workspace. No personal GPG keys or host package cache/database are modified by project code.

Snapshot is pinned to **2026-12-29** Arch Linux Archive core/extra repositories (both observed available); it refuses unavailable archive URLs instead of falling back to a moving mirror. An explicit --snapshot YYYY-MM-DD selects a different completed archive date if necessary; review changed package availability. Package signatures are required; repository database signatures optional as in Arch baseline. No local unsigned repo or TrustAll. SOURCE_DATE_EPOCH, manifest digest, package list, Archiso version, repository snapshot and build command are recorded. Reproducibility is a controlled build input, **not** a claim of identical rebuilt ISO bytes.

Successful output would be under your selected workspace's out/ directory, with ISO, SHA256SUMS, source record, build-command.json, build-result.json, mkarchiso.log and installed package list where retained. A rootless or VM build also retains the full workspace, including logs. No cleanup is automatic: if a build fails, **do not remove it until checking for stale mounts**, and never unmount an unrelated system filesystem. For example, from the same terminal inspect:

    findmnt -rn -o TARGET | grep -F "$HOME/noxark-alpha-native/" || true

Read the failure and verify any reported path belongs only to the failed build workspace; use a fresh new directory for later retries. Alpha.1 built natively on a ThinkPad and booted in UEFI to tty1 and then Hyprland via a temporary launcher fix; Alpha.4 was physically booted and tested; Alpha.5 itself is not yet built or boot-tested, and release signing/public distribution remains a separate approval once a trusted release-signing key and asset rights review are complete. Test any resulting experimental ISO only in a disposable UEFI VM or other independently isolated test environment; do not install it on a real disk, and the installer remains disabled.

## Live Alpha.5 design

- UEFI systemd-boot only, a RAM-backed 2 GiB copy-on-write ceiling (not preallocated RAM), legacy BIOS memdisk hook removed; branded NoxArk title, no forced GRUB/BIOS switch; GRUB remains an alternate future qualified installer path.
- Unprivileged local tty1 live account noxark-live, locked passwords, explicit private GID, ephemeral home; no root autologin, SSH/cloud-init, sudo membership, host-disk automount, user secrets, VPN account or privileged scans. NetworkManager/resolved handle ordinary connectivity only. The Live Wi-Fi menu launches the confirmed private-connection path in Kitty; no root password, sudo or blanket Polkit grant. Fontconfig refreshes the live user's stale font cache before graphical startup. No installer executable invocation or disk write action.
- BlueZ uses its vendor bluetooth.target enablement and D-Bus activation alias. No global Polkit grant or forced radio unblock; the visible manager handles the ordinary local session. Native XF86 controls use wpctl, brightnessctl, playerctl, nmcli and bluetoothctl with no elevation. Ordinary F keys stay free; actual firmware-driven keys and hardware availability vary. The airplane/RFKill binding opens an explicit radio menu to avoid duplicate firmware toggles.
- Verified p14 Hyprland profile subset, twelve bundled wallpaper assets, Caskaydia terminal and Wofi, US International. Yazi optional network-fetched plugins, privileged controller, lockscreen (locked live password), installed-only maintenance/snapshot/firewall/virtualization features are disabled or absent in live. No Obsidian, Mullvad vendor redistribution, DarkArc optional suites, VMware or VirtualBox host packages in the image. Installed desktop remains untouched; the Alpha is not the full desktop package set.
- The "NoxArk Installation (Alpha status)" menu item is intentionally non-destructive and explains that Calamares is disabled. Candidate files are not loaded by Calamares or copied into the preview filesystem.

## Calamares evidence and next gate

Alpha.5 adds an independent, read-only installed-target package candidate. It does not reuse the live root, write any disk, create users, or enable Calamares. Given the archived core/extra metadata:

    python3 iso/calamares/target-plan.py --core-db /path/to/core.db --extra-db /path/to/extra.db

This produces the explicit package/repository/version/hash plan with index digests, excludes live-only installer and deferred vendor packages, and deliberately stops short of dependency resolution or staging an executable rootfs. A clean package transaction with the required signatures, login/session deployment, and bootloader hooks must still be built and qualified. Codeberg's official release metadata endpoint returned HTTP 429 again on 31 December 2026. No trust exception or alternate unverified binary is accepted.



The official website announced 3.4.2 in March 2026; 3.4.3 appeared in an independently packaged Debian release. Codeberg source asset requests returned HTTP429 and the old maintainer key expired January 2026. **Do not trust third-party mirror hashes or the expired key**. Acquire the exact reviewed upstream tarball, detached signature and new public key directly from [Codeberg](https://codeberg.org/Calamares/calamares/releases), independently verify the current signer fingerprint via the maintainer's official current key publication and archive SHA256, then use:

    python3 iso/calamares/verify-release.py --version 3.4.3 \
      --archive /path/to/original-release.tar.xz --signature /path/to/original-release.tar.xz.sig \
      --key /path/to/current-upstream-key.asc --fingerprint FULL_REVIEWED_FINGERPRINT \
      --sha256 EXACT_REVIEWED_ARCHIVE_SHA256 --out "$(pwd)/calamares-verified-source"

The verifier requires all checks, isolates GPG, rejects expired/revoked/bad signatures and unsafe archive paths, and stages the verified source without executing or extracting it. It generates no package or trust exception. A signed Arch-local build package and independently built target rootfs still need to be produced and verified using the official snapshot. The target payload must not clone the Alpha live root (would carry live-only login/credentials). Candidate settings and module YAML were reviewed against the Debian 3.4.3 reference source **for schema inspection only**; that external reference is not an authenticated upstream release pin. The systemd-boot 3.4.3 implementation invokes kernel-install and needs proven Arch mkinitcpio/BLS hooks, initrd generation, real reboot and kernel-update testing. The candidate target rootfs path does not exist. All qualification flags are false. Manual partitioning with no initial destructive choice, fresh users and password, default ext4, explicit FAT32 ESP, Btrfs/LUKS/GRUB separate tests: these are not claimed functional until actual isolated installations pass.

## Verification performed

Read-only plan and prepare using the genuine Archiso 92-1 releng reference (archive package SHA256 matched captured official package DB). All 110 explicit live package names resolve in official archived 2026-12-29 core/extra indexes. The host is Debian with no CAP_SYS_ADMIN, /dev/loop-control, mkarchiso, pacman or KVM; actual native and VM builds blocked before workspace creation. Native-mode preflight, namespace mapping checks, stale-mount and workspace safety rules and isolated log/exit behavior were validated with isolated fixtures. Alpha.1 completed a real rootless native build and USB UEFI boot on a ThinkPad T14s; output hash and live accounts/home were checked. The original mountpoint guard rejected Archiso's default copy-to-RAM mode. A temporary user-only test using findmnt reached the graphical desktop, Waybar, dock and welcome. Alpha.2 detects the read-only squashfs, root overlay, tmpfs cowspace and USB or RAM-backed live mode using the mount table; it keeps the user, tty and profile checksum gates. Private Wi-Fi connection activation and the font-cache repair were confirmed on Alpha.1; Alpha.2 adds a Wofi network selector using nmcli private connections and refreshes Fontconfig before Hyprland. The live welcome now explains only available functionality. Alpha.3 preserves those fixes and adds the complete approved twelve-image wallpaper collection. Alpha.4 adds bounded archive connectivity retries and diagnostic messages for DNS, TLS and HTTP errors. Alpha.4 was built and booted physically with no manual launcher or font fix. Tester reported successful Wi-Fi, Firefox/YouTube, audio, microphone, wallpapers, keyboard, apps, gestures and captures; no mounted internal SSD, zero failed units in system and user managers, 4.1 GiB used of 30 GiB and 187 MiB used of the 256 MiB write layer. BlueZ was installed but disabled, while hci0 was present and unblocked. Alpha.5 includes the corrections above. Its source tests cover these cases; the new ISO still needs physical validation. No root/partition/EFI changes. See tests/iso-alpha.py for isolated checks; reference schemas/libraries are optional arguments rather than redistributed.

Sources: [Archiso](https://wiki.archlinux.org/title/Archiso), [pacman.conf(5)](https://man.archlinux.org/man/pacman.conf.5), [Arch Linux Archive](https://archive.archlinux.org/), [Calamares current official site](https://calamares.codeberg.page/), [deployment guide](https://calamares.codeberg.page/docs/deploy-configuration/).

Hardware references: [Hyprland native media binds](https://wiki.hypr.land/0.56.0/configuring/basics/binds/), [WirePlumber wpctl](https://pipewire.pages.freedesktop.org/wireplumber/man/wpctl.html), [brightnessctl](https://github.com/Hummer12007/brightnessctl), [NetworkManager radio controls](https://networkmanager.dev/docs/api/latest/nmcli), [mkinitcpio-archiso upstream](https://github.com/archlinux/mkinitcpio-archiso). The pinned BlueZ 5.88-1, brightnessctl 0.5.1-3 and mkinitcpio-archiso 73-1 package contents were inspected after matching SHA256 to the archived official package database; package execution is not claimed on the development host.
