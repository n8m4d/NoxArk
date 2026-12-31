# NoxArk identity — systemd-boot

This is an optional **title-only** change for the systemd-boot menu. It is separate from GRUB Raven Eclipse and desktop identity. It never installs/reinstalls a loader, writes EFI variables, changes the default entry, renames entry files, changes a timeout, edits a kernel/initrd/UKI, or alters boot arguments.

## First inspect, then apply

From the verified NoxArk source (local terminal):

```bash
sha256sum -c --quiet --strict SHA256SUMS
sudo python3 boot/systemd-boot-identity.py status
sudo python3 boot/systemd-boot-identity.py plan
sudo python3 boot/systemd-boot-identity.py apply
```

The default plan changes the **currently booted** conventional Arch Linux entry from `Arch Linux` (or `Arch Linux (linux)`) to `NoxArk` (or `NoxArk (linux)`). The script shows the exact entry ID and partition before asking for confirmation. If another matching fallback entry should be renamed too, use exact IDs from status, for example:

```bash
sudo python3 boot/systemd-boot-identity.py plan --entry arch.conf --entry arch-fallback.conf
sudo python3 boot/systemd-boot-identity.py apply --entry arch.conf --entry arch-fallback.conf
```

Only use IDs that actually exist. Explicit siblings must be on the same detected partition with identical kernel path, options and machine-ID values as the current entry. Unrelated Arch installations, Windows and other systems are excluded. Since it edits only the `title` value, all other bytes (including comments, whitespace, initrds and kernel options) are preserved, and the filename/entry ID does not change. The script confirms mounted boot/ESP paths with PARTUUIDs, checks the current EFI loader and selected entry, creates a backup under root-only `/var/lib/noxark-systemd-boot/` before the edit, uses atomic replacements and verifies read-back. No boot-time service or hook runs automatically.

UKIs (Boot Loader Specification Type #2), boot-counted entries, duplicates, custom kernel layouts, unsupported/ambiguous mounts, or unrecognized titles require manual review. The procedure targets the systemd-boot menu, not the firmware's boot picker; systemd-boot may still append version information to duplicate menu titles. It does not modify the OS's ID or release metadata. Kernel generators may regenerate the original title later; rerun the review/restore/apply procedure if needed.

## Restore

```bash
sudo python3 boot/systemd-boot-identity.py restore
```

This uses the saved title record and changes only the managed title back. It does **not** restore a stale kernel or options file; any later kernel-option changes are retained. If the entry has been renamed, deleted, moved to another partition, or assigned an unrelated custom title, restoration stops. A backup and tested rescue medium are recommended for all boot configuration work. VM and physical boot acceptance remain necessary; isolated unit fixtures do not prove actual hardware behavior.

If your current loader is GRUB, use the independent optional [GRUB Raven Eclipse instructions](grub.md) instead. Do not switch bootloaders just to change a display name.

References: [UAPI.1 Boot Loader Specification](https://uapi-group.org/specifications/specs/boot_loader_specification/), [bootctl manual](https://www.freedesktop.org/software/systemd/man/latest/bootctl.html).
