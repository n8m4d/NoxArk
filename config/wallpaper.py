"""One controller per session. It manages only its own swaybg processes."""
import os
import signal
import fcntl
import hashlib
import select
import subprocess
import sys
import tempfile
from pathlib import Path

os.umask(0o077)
base = Path(os.environ["NOXARK_HOME"]) / "assets"
# Keep the original IDs so upgrades preserve the previously selected wallpaper.
images = {
    "obsidian": base / "wallpaper.png",
    "noxchan": base / "wallpaper-noxchan.png",
    "midnight": base / "wallpaper-midnight.png",
    "skyline": base / "wallpaper-skyline.png",
    "eclipse": base / "wallpaper-eclipse.png",
}
order = tuple(images)
state = Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state") / "noxark/wallpaper"
display = os.environ.get("WAYLAND_DISPLAY", "wayland-0")
runtime = Path(os.environ.get("XDG_RUNTIME_DIR") or state.parent) / "noxark"
session = hashlib.sha256(display.encode()).hexdigest()[:16]
record = runtime / ("wall-" + session)
def remember(name, state=state):
    state.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=state.parent, delete=False) as out:
        out.write((name + "\n").encode())
    try:
        os.replace(out.name, state)
    finally:
        Path(out.name).unlink(missing_ok=True)


def stop(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(1)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def launch(name):
    path = images[name]
    if not path.is_file():
        raise FileNotFoundError(str(path))
    proc = subprocess.Popen(["swaybg", "-i", str(path), "-m", "fill"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        proc.wait(timeout=0.25)
    except subprocess.TimeoutExpired:
        return proc
    raise OSError("swaybg exited while starting " + name)


def previous():
    """Validate user, process, start time and wallpaper before signaling."""
    fd = None
    try:
        pid, started, image = record.read_text().strip().split()
        pid = int(pid)
        if pid <= 1 or image not in images:
            return None
        fd = os.pidfd_open(pid)
        proc = Path("/proc") / str(pid)
        args = (proc / "cmdline").read_bytes().split(b"\0")
        if Path(os.fsdecode(args[0])).name == "bash":
            args = args[1:]
        if (proc.stat().st_uid == os.getuid()
                and (proc / "stat").read_text().split()[21] == started
                and args[1:5] == [b"-i", os.fsencode(images[image]), b"-m", b"fill"]
                and Path(os.fsdecode(args[0])).name == "swaybg"
                and not select.select([fd], [], [], 0)[0]):
            return fd
    except (ValueError, IndexError, OSError, OverflowError):
        pass
    if fd is not None:
        os.close(fd)
    return None


def change(toggle, selection=None):
    try:
        current = state.read_text().strip()
    except (OSError, UnicodeError):
        current = "obsidian"
    if current not in images:
        current = "obsidian"
    old = previous()
    if old is not None and not toggle and selection is None:
        os.close(old)
        return
    if selection is not None:
        current = selection
    elif toggle:
        start = order.index(current)
        for step in range(1, len(order) + 1):
            candidate = order[(start + step) % len(order)]
            if images[candidate].is_file():
                current = candidate
                break
        else:
            raise OSError("No wallpapers available")
    elif not images[current].is_file():
        current = "obsidian"
    try:
        new = launch(current)
    except BaseException:
        if old is not None:
            os.close(old)
        raise
    try:
        started = Path(f"/proc/{new.pid}/stat").read_text().split()[21]
        remember(current)
        remember(f"{new.pid} {started} {current}", record)
    except Exception:
        stop(new)
        if old is not None:
            os.close(old)
        raise
    if old is not None:
        try:
            signal.pidfd_send_signal(old, signal.SIGTERM)
        except ProcessLookupError:
            pass
        finally:
            os.close(old)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args not in (["wall"], ["wallpaper-toggle"]) and not (len(args) == 2 and args[0] == "wallpaper-select" and args[1] in images):
        sys.exit("Usage: wall | wallpaper-toggle | wallpaper-select ID")
    runtime.mkdir(parents=True, exist_ok=True)
    with (runtime / "wall.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            change(args[0] == "wallpaper-toggle", args[1] if len(args) == 2 else None)
        except OSError as error:
            sys.exit(f"NoxArk: {error}")
