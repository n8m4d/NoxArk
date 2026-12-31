# Preview.6 verification
- Shell regression suites: check, dispatch, desktop, shortcuts, flow, modules, connectivity, greeter, keyboard, wallpaper, obsidian, standalone (exact Preview.5 and Preview.2 sources), maintenance, maintenance-transaction, auth, creative-tools, virtualization.
- Python: network status, sandbox, keyboard manager, XKB (real mappings), maintenance core, isolated branding and bilingual welcome structure.
- Lua: actual interpreter with mocked Hyprland API, including first-run command registration.
- Qt6: real English QML render at 1366x768 and 1920x1080 with mock SDDM authentication; no real login.
- Desktop-file validation: no errors. GTK3 import succeeds; no graphical Wayland/X display available in build environment. Welcome display, language switching and first-run visibility need real hardware acceptance.
- No host branding applied, no root package transaction, no DKMS build, no VM or actual ISO built in this environment.
