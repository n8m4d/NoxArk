# Preview.9 App Identity
- 11 project-native icons designed as independent scalable SVGs, rendered and inspected as a set. GTK3 icon-theme lookup through hicolor resolved the actual files and rendered them at the 36 px Wofi size.
- Actual GIO desktop-entry visibility test with temporary command stand-ins checked all native/own entries and six hidden obsolete aliases. Native icon keys and package desktop IDs verified in official Arch file inventories; no installed application removed.
- Wofi uses an explicit local configuration with image display enabled, alphabetical ordering and no previous drun cache. Custom session launchers retain Kitty Fastfetch and Yazi, Code isolated profile, OBS Wayland and rootless network editor. No change to the power menu, user desktop files, boot or packages.
- Real Wofi rendering on Hyprland and installed vendor icon resolution require a laptop check; no graphical compositor available here.
- Real GTK/GIO tests are a separate developer validation step, not part of a simulated installer run; executable aliases and icon visibility/config are checked in the portable install suite.
