# NoxArk Wallpapers

Open **Super+A → NoxArk Wallpapers**. Choose the Desktop, Lock screen or Sign-in screen tab, select one of the five bundled image previews and click Apply.

- Desktop: immediate selection, saved in your user state directory. **Super+W** continues cycling the same five images and updates the same preference.
- Lock screen: independent selection used the next time Hyprlock starts, including idle/suspend lock. It uses a static bundled image, never a live screenshot. If the private runtime configuration fails, the original Raven Eclipse lock screen remains the fallback.
- Sign-in screen: optional NoxArk SDDM theme only. Selection updates the installed theme's background.png after explicit confirmation and normal sudo authentication in Kitty. It is system-wide for that NoxArk theme; the active theme, QML, PAM, passwords and services remain unchanged. It may be seen at the next sign-in; SDDM is never restarted automatically. The original image is backed up privately and can be restored from the same tab. External edits after a managed change are detected and cause the helper to stop rather than overwrite.

The gallery includes native built-in images, not arbitrary root-installed uploads. User state is outside checksummed managed releases and persists across desktop updates. Third-party greeter themes are not modified.

Optional terminal method (normal local user, from verified NoxArk checkout):
```bash
bash greeter/wallpaper.sh skyline
bash greeter/wallpaper.sh restore
```

Native desktop/locker and privileged greeter must still be checked on real hardware. Fixture tests exercise simulated wallpaper renderer, actual state and mock locker invocation, native GTK parsing and an isolated fake SDDM filesystem. They do not reboot or modify the host.
