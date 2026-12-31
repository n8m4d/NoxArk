#!/usr/bin/env python3
"""Independent desktop/locker wallpaper choices. Never writes managed assets/config."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

CATALOG = {
    "obsidian": ("Obsidian", "wallpaper.png", "ec54d4cc5c3e3f07b1199b8b9496f291579f7bf52058fa36c928d75cffbea7c4"),
    "noxchan": ("Nox-chan", "wallpaper-noxchan.png", "f1260a3336df952bbfe62e287e58979b8162ebe7ec209b469df40c67379b937e"),
    "midnight": ("Midnight", "wallpaper-midnight.png", "1b11aa528a8b77c982a48951e42a9e08fadcfba40aa5dad192349c45db385698"),
    "skyline": ("Neon Skyline", "wallpaper-skyline.png", "3324a25000e13d3e6ab03cc68bc165d47117020160bdb7c61a11ac8b5411a090"),
    "eclipse": ("Raven Eclipse", "wallpaper-eclipse.png", "9bd5fe2f025cd06dec6160a260bc5b2c0acbc0b34354c79d7b60d3160a6dbe7d"),
}
GREETER = Path("/usr/share/sddm/themes/noxark/background.png")
HOME = Path(__file__).resolve().parent.parent

def state_dir():
    return Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state")) / "noxark"

def regular_state(path, size=64):
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022 or st.st_size > size:
        raise ValueError("Unexpected preference file: " + path.name)
    return path.read_text().strip()

def get_choice(target):
    default = "obsidian" if target == "desktop" else "eclipse"
    filename = "wallpaper" if target == "desktop" else "wallpaper-locker"
    try:
        value = regular_state(state_dir() / filename)
        return value if value in CATALOG else default
    except (OSError, ValueError, UnicodeError):
        return default

def set_locker(choice):
    if choice not in CATALOG:
        raise ValueError("Unknown wallpaper.")
    if not (HOME / "assets" / CATALOG[choice][1]).is_file():
        raise ValueError("Wallpaper asset not found.")
    parent = state_dir()
    parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    st = parent.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
        raise ValueError("Unexpected preference directory.")
    dest = parent / "wallpaper-locker"
    if dest.exists() or dest.is_symlink():
        regular_state(dest)
    fd, name = tempfile.mkstemp(prefix=".wallpaper-locker.", dir=parent)
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(choice + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, dest)
    finally:
        Path(name).unlink(missing_ok=True)

def greeter_choice():
    try:
        if not GREETER.is_file() or GREETER.is_symlink() or GREETER.stat().st_size > 32*1024*1024:
            return None
        digest = hashlib.sha256(GREETER.read_bytes()).hexdigest()
    except OSError:
        return None
    return next((key for key, (_, _, known) in CATALOG.items() if digest == known), "custom")

def locker_config(choice):
    if choice not in CATALOG:
        choice = "eclipse"
    path = HOME / "config/hypr/hyprlock.conf"
    original = path.read_text()
    needle = "path = $NOXARK_HOME/assets/wallpaper-eclipse.png"
    asset = HOME / "assets" / CATALOG[choice][1]
    if original.count(needle) != 1 or not asset.is_file():
        raise ValueError("Locker template or wallpaper unavailable.")
    return original.replace(needle, "path = $NOXARK_HOME/assets/" + CATALOG[choice][1])

def run_locker():
    # The bundled default remains safe even if the preference directory cannot be read/written.
    template = HOME / "config/hypr/hyprlock.conf"
    try:
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        st = runtime.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError("Unsafe runtime directory.")
        rendered = locker_config(get_choice("locker"))
        tmp = tempfile.TemporaryDirectory(prefix="noxark-lock-", dir=runtime)
        path = Path(tmp.name) / "hyprlock.conf"
        path.write_text(rendered)
        path.chmod(0o600)
    except (OSError, KeyError, ValueError):
        os.execvp("hyprlock", ["hyprlock", "--config", str(template)])
    with tmp:
        env = os.environ.copy()
        env["NOXARK_HOME"] = str(HOME)
        return subprocess.call(["hyprlock", "--config", str(path)], env=env)

if __name__ == "__main__":
    if sys.argv[1:] != ["lock"]:
        sys.exit("Usage: wallpaper_manager.py lock")
    sys.exit(run_locker())
