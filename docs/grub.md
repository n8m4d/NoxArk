# NoxArk Raven Eclipse — optional GRUB branding

The theme is separate from the desktop and does not install a bootloader. It uses the original NoxArk mark, restrained cyan and violet, a graphical menu, and a timeout label. The distribution label is **NoxArk**. Existing boot entries, numeric default selection, timeouts, kernel arguments, initrds, and boot commands are checked against a newly generated candidate. No UEFI changes, partition writes, Secure Boot changes, or `grub-install` are performed.

## Apply (only when GRUB is already installed)

Back up your system, including the independent /boot and EFI partitions if applicable, and have working rescue media. Use a local interactive terminal, not SSH. If you use systemd-boot or a custom/multiboot GRUB configuration, leave it alone and request a manual review.

From the verified release checkout:

```bash
sha256sum -c --quiet --strict SHA256SUMS
sudo python3 grub/appearance.py apply
```

The script asks for confirmation. It requires a conventional generated configuration at `/boot/grub/grub.cfg`, installed `grub-mkconfig` with drop-in support, and `grub-script-check`. If fstab declares a separate /boot or /boot/grub mount, it must be mounted as declared. It refuses custom themes, backgrounds, saved or nonzero default selections, hidden/immediate menus and additional GRUB drop-ins. It places **only** a NoxArk appearance drop-in at `/etc/default/grub.d/90-noxark-appearance.cfg` and the theme in `/boot/grub/themes/noxark-raven`. The new `grub.cfg` is generated to a temporary path, syntax checked and compared against the previous entry bodies and boot semantics. Changes to boot commands or unresolved generation failures stop the installation and restore the staged appearance files. This conservative comparison can reject valid but different configurations; do not bypass it.

If it reports success, review the output and have your recovery media ready before rebooting voluntarily. The main Arch entry should become NoxArk Linux and the Raven Eclipse theme should be shown when graphical GRUB supports the display. No forced resolution or timeout is configured. The real GRUB boot and graphical rendering still need testing on a spare VM/disk; syntax checks alone do not prove bootability.

## Restore

```bash
sudo python3 grub/appearance.py restore
```

This removes the managed appearance override and regenerates a checked candidate using the current kernels. It does **not** blindly restore a possibly stale GRUB configuration from an earlier kernel version. Unmodified backups remain under root-only `/var/lib/noxark-grub/`; the script prints the specific backup directory. If another program has changed the managed appearance or the candidate's boot commands differ, the script stops. For recovery after a failed boot, use your independent rescue media and restore the backup only after reviewing kernels and mount layout.

The background is part of the native theme and may be regenerated offline with `python3 grub/render-background.py` in the developer workspace (Pillow and DejaVu fonts). No new package is required on the installed desktop. The theme is staged separately so a normal desktop update never touches /boot.

## References

- [GNU GRUB manual, Simple configuration](https://www.gnu.org/software/grub/manual/grub/html_node/Simple-configuration.html)
- [GNU GRUB manual, Theme file format](https://www.gnu.org/software/grub/manual/grub/html_node/Theme-file-format.html)
- [ArchWiki, GRUB configuration](https://wiki.archlinux.org/title/GRUB)
- [ArchWiki, drop-ins and themes](https://wiki.archlinux.org/title/GRUB/Tips_and_tricks)
