"""NoxArk keyboard selection. Only changes Hyprland's two XKB options."""
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import time

LAYOUTS = {"us-intl": ("US International · acentos", "us", "intl"),
           "us": ("US standard", "us", ""),
           "latam": ("Latin American Spanish", "latam", ""),
           "es": ("Spanish (Spain)", "es", "")}

class KeyboardError(RuntimeError):
    pass

def command(*args):
    try:
        result = subprocess.run(["hyprctl", *args], capture_output=True, text=True, timeout=4, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise KeyboardError("Could not query the Hyprland session.") from error
    if result.returncode:
        raise KeyboardError("Hyprland rejected the request.")
    return result.stdout.strip()

class Manager:
    def __init__(self, release=None, run=command):
        value = release or os.environ.get("NOXARK_HOME")
        if not value or os.geteuid() == 0:
            raise KeyboardError("Open NoxArk Keyboard from your user session.")
        self.release = Path(value).resolve(strict=True)
        self.store = self.release.parent
        self.path = self.release / "keyboard.override"
        self.run = run
        if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            raise KeyboardError("No active Hyprland session.")
        self.active()

    def active(self):
        if not (self.store / "current").is_symlink() or (self.store / "current").resolve() != self.release:
            raise KeyboardError("The active profile changed. Log out and back in before changing the keyboard.")
        if not (self.release / "managed.sha256").is_file():
            raise KeyboardError("The active NoxArk profile is not recognized.")

    def option(self, key):
        raw = self.run("-j", "getoption", "input." + key)
        try:
            value = json.loads(raw)
            result = value["str"]
            if not isinstance(result, str): raise ValueError("invalid value")
            # Hyprland can expose the internal empty string sentinel via IPC.
            # Never infer emptiness from "set": false or ignore a real path.
            if key in ("kb_file", "kb_variant") and result == "[[EMPTY]]":
                return ""
            return result
        except (ValueError, KeyError, TypeError) as error:
            raise KeyboardError("Unrecognized Hyprland configuration response.") from error

    def current(self):
        if self.option("kb_file"):
            raise KeyboardError("A custom XKB map exists. NoxArk Keyboard will not replace it.")
        pair = self.option("kb_layout"), self.option("kb_variant")
        for name, (_, layout, variant) in LAYOUTS.items():
            if pair == (layout, variant): return name
        raise KeyboardError("The session uses a custom or multiple layout. This selector will not modify it.")

    def saved(self):
        try:
            meta = self.path.lstat()
        except FileNotFoundError:
            name = (self.release / "keyboard").read_text().strip()
        else:
            if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_size > 32:
                raise KeyboardError("Invalid local preference; it will not be overwritten.")
            name = self.path.read_text().strip()
        if name not in LAYOUTS:
            raise KeyboardError("Invalid keyboard preference.")
        return name

    def switch(self, name):
        if name not in LAYOUTS:
            raise KeyboardError("Layout unavailable.")
        _, layout, variant = LAYOUTS[name]
        # All values originate from the fixed whitelist, not input entered as code.
        result = self.run("eval", f'hl.config({{input={{kb_layout="{layout}",kb_variant="{variant}"}}}})')
        if result != "ok":
            raise KeyboardError("Hyprland did not accept the requested layout.")
        for _ in range(5):
            if self.current() == name: return
            time.sleep(0.1)
        raise KeyboardError("Hyprland did not confirm the requested layout.")

    def persist(self, name):
        # Use a private regular temp file and atomic replace, outside managed paths.
        fd, temp = tempfile.mkstemp(prefix=".keyboard-", dir=self.release)
        try:
            with os.fdopen(fd, "w", encoding="utf8") as handle:
                handle.write(name + "\n")
                handle.flush(); os.fsync(handle.fileno())
            os.replace(temp, self.path)
        finally:
            Path(temp).unlink(missing_ok=True)

    def apply(self, name):
        if name not in LAYOUTS:
            raise KeyboardError("Layout unavailable.")
        self.active()
        # Same lock as deployment; do not change an inactive release.
        fd = os.open(self.store / ".lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
                raise KeyboardError("Unexpected profile lock file.")
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error: raise KeyboardError("Another NoxArk operation is in progress.") from error
            self.active()
            self.saved() # refuse surprising existing files/invalid preference
            previous = self.current()
            try:
                if previous != name: self.switch(name)
                self.persist(name)
            except (OSError, KeyboardError) as error:
                # A rejected eval can still have changed an option; check and restore previous map.
                try:
                    self.switch(previous)
                except KeyboardError as restore:
                    raise KeyboardError("Could not confirm restoration. Do not lock the screen; restart the session to recover the saved layout.") from restore
                raise KeyboardError("The change was not saved; the previous layout was preserved.") from error
            return name
        finally:
            os.close(fd)
