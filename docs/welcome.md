# Welcome, language and OS identity
NoxArk-owned desktop labels, dialogs, prompts, Waybar, keyboard, maintenance, toolkits and configuration are in English. The session selects English messages without changing machine locale or keyboard. Third-party applications may retain their own language preferences. Existing user evidence/notes/screenshots keep their old paths; new folders use English names. The Welcome guide is displayed once per user when mapped, and is always available via Super+A → NoxArk Welcome. Its English and Spanish tabs work offline and buttons only open interfaces.
 
Fastfetch displays **NoxArk**. For a system-wide display identity on existing Arch installations, after verifying the release checksums:
 
```sh
sudo python3 branding/os_identity.py apply
cat /etc/os-release
```
 
This is optional for the additive desktop. It preserves `ID=arch` for compatibility and never modifies Arch's package-owned `/usr/lib/os-release`, pacman, repositories, keyrings, boot or partitions. The local override has a root-only backup. It refuses custom pre-existing identities or an externally modified override. Restore with `sudo python3 branding/os_identity.py restore`. Run the operation explicitly after a system backup; desktop rollback does not restore system branding automatically. See [os-release](https://www.freedesktop.org/software/systemd/man/latest/os-release.html) and [Arch filesystem files](https://archlinux.org/packages/core/any/filesystem/files/). A future standalone ISO can use its own vendor package and ID with ID_LIKE=arch only after testing downstream compatibility; the current additive preview deliberately retains ID=arch.
 
For an existing NoxArk SDDM theme, run `bash greeter/update-english.sh` from the verified checkout in a local terminal. It replaces only known unmodified theme text files after confirmation; SDDM/PAM are not restarted or modified. If an earlier theme differs, it refuses rather than overwriting. Fresh theme installs use the new English files.
