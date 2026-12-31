"""One controller per session. It manages only its own swaybg processes."""
import os
import signal
import fcntl
import hashlib
import select
import subprocess
import sys
import tempfile
sys.dont_write_bytecode = True
from wallpaper_manager import CATALOG, get_choice, get_folder, get_source, save_source, files_in, cache_image, image_path
from pathlib import Path

os.umask(0o077)
order = tuple(CATALOG)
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
    path = image_path(name)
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
        if pid <= 1:
            return None
        fd = os.pidfd_open(pid)
        proc = Path("/proc") / str(pid)
        args = (proc / "cmdline").read_bytes().split(b"\0")
        if Path(os.fsdecode(args[0])).name == "bash":
            args = args[1:]
        if (proc.stat().st_uid == os.getuid()
                and (proc / "stat").read_text().split()[21] == started
                and args[1:5] == [b"-i", os.fsencode(image_path(image)), b"-m", b"fill"]
                and Path(os.fsdecode(args[0])).name == "swaybg"
                and not select.select([fd], [], [], 0)[0]):
            return fd
    except (ValueError, IndexError, OSError, OverflowError):
        pass
    if fd is not None:
        os.close(fd)
    return None


def change(toggle, selection=None, source=""):
    current = get_choice("desktop")
    if selection is None and not toggle:
        old = previous()
        if old is not None:
            os.close(old)
            return
    else:
        old = None
    if selection is not None:
        current = selection
    elif toggle:
        folder = get_folder("desktop")
        if folder is not None:
            options = files_in(folder)
            if not options:
                raise OSError("No images in the selected directory.")
            last = get_source("desktop")
            names = [p.name for p in options]
            index = names.index(last) if last in names else -1
            for step in range(1, len(options) + 1):
                candidate = options[(index + step) % len(options)]
                try:
                    current = cache_image(candidate)
                    source = candidate.name
                    break
                except (OSError, ValueError):
                    continue
            else:
                raise OSError("No supported wallpapers in the selected directory.")
        else:
            start = order.index(current) if current in order else -1
            for step in range(1, len(order) + 1):
                candidate = order[(start + step) % len(order)]
                if image_path(candidate).is_file():
                    current = candidate
                    break
            else:
                raise OSError("No wallpapers available")
    elif not image_path(current).is_file():
        current = "obsidian"
    else:
        source = get_source("desktop")
    if source and (Path(source).name != source or "\n" in source or "\r" in source or len(source.encode()) > 1024):
        raise ValueError("Invalid source name.")
    if old is None:
        old = previous()
    try:
        new = launch(current)
    except BaseException:
        if old is not None:
            os.close(old)
        raise
    try:
        started = Path(f"/proc/{new.pid}/stat").read_text().split()[21]
        remember(current)
        save_source("desktop", source)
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
    if args not in (["wall"], ["wallpaper-toggle"]) and not (len(args) in (2, 3) and args[0] == "wallpaper-select"):
        sys.exit("Usage: wall | wallpaper-toggle | wallpaper-select ID")
    runtime.mkdir(parents=True, exist_ok=True)
    with (runtime / "wall.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            change(args[0] == "wallpaper-toggle", args[1] if len(args) >= 2 else None, args[2] if len(args) == 3 else "")
        except (OSError, ValueError) as error:
            sys.exit(f"NoxArk: {error}")
