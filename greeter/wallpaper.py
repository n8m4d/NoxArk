#!/usr/bin/python3 -I
"""Opt-in SDDM background-only installer. No changes to QML, auth or services."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import zlib
import sys
import tempfile

ASSETS = {
    "obsidian": ("wallpaper.png", "ec54d4cc5c3e3f07b1199b8b9496f291579f7bf52058fa36c928d75cffbea7c4"),
    "noxchan": ("wallpaper-noxchan.png", "f1260a3336df952bbfe62e287e58979b8162ebe7ec209b469df40c67379b937e"),
    "midnight": ("wallpaper-midnight.png", "1b11aa528a8b77c982a48951e42a9e08fadcfba40aa5dad192349c45db385698"),
    "skyline": ("wallpaper-skyline.png", "3324a25000e13d3e6ab03cc68bc165d47117020160bdb7c61a11ac8b5411a090"),
    "eclipse": ("wallpaper-eclipse.png", "9bd5fe2f025cd06dec6160a260bc5b2c0acbc0b34354c79d7b60d3160a6dbe7d"),
}
MAX = 32 * 1024 * 1024
MAX_GUI = 16 * 1024 * 1024
MAX_PIXELS = 1920 * 1080
INSTALLED = Path("/usr/local/libexec/noxark-greeter-wallpaper")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

def validated_png(data):
    """Check the bounded, metadata-free PNG wire format; never decode pixels as root."""
    if not isinstance(data, bytes) or len(data) > MAX_GUI or not data.startswith(PNG_MAGIC):
        raise ValueError("Expected bounded normalized PNG bytes (16 MiB maximum).")
    position = 8
    header = False
    seen_data = False
    chunks = 0
    while position < len(data):
        if position + 12 > len(data):
            raise ValueError("Truncated PNG.")
        length = struct.unpack_from(">I", data, position)[0]
        tag = data[position+4:position+8]
        end = position + 12 + length
        if end > len(data):
            raise ValueError("Truncated PNG chunk.")
        body = data[position+8:position+8+length]
        crc = struct.unpack_from(">I", data, end-4)[0]
        if zlib.crc32(tag + body) & 0xffffffff != crc:
            raise ValueError("Invalid PNG checksum.")
        chunks += 1
        if chunks > 4096:
            raise ValueError("Too many PNG chunks.")
        if tag == b"IHDR" and not header and position == 8 and length == 13:
            w,h,depth,colour,compression,filter_method,interlace = struct.unpack(">IIBBBBB",body)
            if not w or not h or max(w,h)>3840 or w*h>MAX_PIXELS or depth!=8 or colour not in (2,6) or compression or filter_method or interlace:
                raise ValueError("PNG must be normalized RGB/RGBA, noninterlaced, at most 2,073,600 pixels.")
            header = True
        elif tag == b"IDAT" and header and length:
            seen_data = True
        elif tag == b"IEND" and header and seen_data and not length and end == len(data):
            return data
        else:
            raise ValueError("Unexpected PNG chunk, metadata, animation or trailing data.")
        position = end
    raise ValueError("Missing PNG terminator.")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def directory(path, private=False, owner=None):
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != (os.geteuid() if owner is None else owner) or st.st_mode & (0o077 if private else 0o022):
        raise ValueError(f"Unsafe installed directory: {path}")

def read(path, own=True, owner=None):
    # Refuse links and special files without following them; check opened descriptor.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
        st = os.fstat(handle.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX or (own and (st.st_uid != (os.geteuid() if owner is None else owner) or st.st_mode & 0o022 or st.st_nlink != 1)):
            raise ValueError(f"Unexpected file: {path}")
        data = handle.read(MAX + 1)
        if len(data) > MAX:
            raise ValueError("File too large.")
        return data, stat.S_IMODE(st.st_mode)

def atomic(path, data, mode):
    fd, name = tempfile.mkstemp(prefix=".noxark-wall-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fchmod(handle.fileno(), mode)
            os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)

def verify_theme(root, owner=None):
    theme = root / "usr/share/sddm/themes/noxark"
    for p in reversed((theme, theme.parent, theme.parent.parent, theme.parent.parent.parent, root/"usr")):
        directory(p, owner=owner)
    qml = read(theme/"Main.qml", owner=owner)[0]
    metadata = read(theme/"metadata.desktop", owner=owner)[0]
    if not re.search(rb"(?m)^Name=NoxArk(?:\s|$)", metadata) or b'sddm.login' not in qml or b'TextInput.Password' not in qml or b'Qt.resolvedUrl("background.png")' not in qml:
        raise ValueError("The installed SDDM theme is not a recognized NoxArk theme with background.png.")
    return theme

def perform(root, source, action, confirm, normalized=None):
    theme = verify_theme(root)
    bg = theme / "background.png"
    current, mode = read(bg)
    if not current.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Unexpected installed background format.")
    if action == "update":
        new = validated_png(normalized)
        if new == current:
            print("That background is already installed; nothing changed.")
            return
    elif action in ASSETS:
        if source is None:
            raise ValueError("Built-in asset paths are not accepted by the graphical helper.")
        file, expected = ASSETS[action]
        new = read(source/file, own=False)[0]
        if digest(new) != expected:
            raise ValueError("Built-in wallpaper failed integrity verification.")
        if new == current:
            print("That background is already installed; nothing changed.")
            return
    elif action != "restore":
        raise ValueError("Unknown wallpaper.")
    state = root / "var/lib/noxark-greeter-wallpaper"
    directory(root/"var")
    directory(root/"var/lib")
    if state.exists() or state.is_symlink():
        directory(state, True)
    if action == "restore" and not state.exists():
        raise ValueError("No wallpaper backup available.")
    if not confirm("Change only the installed NoxArk SDDM background? [y/N] " if action != "restore" else "Restore the original NoxArk SDDM background? [y/N] "):
        print("Cancelled; no changes.")
        return
    state.mkdir(mode=0o700, exist_ok=True)
    directory(state, True)
    lock_fd = os.open(state/"lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(lock_fd, "rb+") as lock:
        info = os.fstat(lock.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077 or info.st_nlink != 1:
            raise ValueError("Unsafe backup lock.")
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Detect edits made during the preview before writing.
        verify_theme(root)
        if read(bg) != (current, mode):
            raise ValueError("Installed wallpaper changed during preview.")
        record = state/"active.json"
        original = state/"original.png"
        had_active = record.exists() or record.is_symlink()
        if had_active:
            old_record = read(record)[0]
            meta = json.loads(old_record)
            backup, _ = read(original)
            if digest(backup) != meta["original"] or digest(current) != meta["active"]:
                raise ValueError("Installed wallpaper or backup changed outside this manager. Refusing to overwrite.")
        elif action == "restore":
            raise ValueError("No active wallpaper backup.")
        else:
            if original.exists() or original.is_symlink():
                raise ValueError("Unexpected backup file. Review the backup directory before continuing.")
            backup = current
            atomic(original, backup, 0o600)
        target = backup if action == "restore" else new
        if action != "restore":
            next_record = json.dumps({"original": digest(backup), "active": digest(target)}).encode()
        try:
            atomic(bg, target, mode)
            if action == "restore":
                # Keep a private, immutable recovery copy from this transaction.
                archive = state/("restored-"+digest(backup)+".png")
                if not archive.exists():
                    atomic(archive, backup, 0o600)
                record.unlink()
                original.unlink()
            else:
                atomic(record, next_record, 0o600)
        except BaseException:
            atomic(bg, current, mode)
            if had_active:
                atomic(record, old_record, 0o600)
                atomic(original, backup, 0o600)
            else:
                original.unlink(missing_ok=True)
                record.unlink(missing_ok=True)
            raise
    print("Background updated. SDDM is unchanged and has not restarted; see it at your next sign-in.")

def graphical(root, action, stream):
    # Fixed root-owned system paths only, no paths or executable content supplied.
    if action == "status":
        theme = verify_theme(root)
        print(json.dumps({"background_sha256":digest(read(theme/"background.png")[0])}))
    elif action == "update":
        normalized = validated_png(stream.read(MAX_GUI+1))
        perform(root, None, "update", lambda _: True, normalized)
    elif action == "restore":
        perform(root, None, "restore", lambda _: True)
    else:
        raise ValueError("Use update, restore, or status only.")

def main():
    if len(sys.argv)!=2:
        raise ValueError("Expected a single wallpaper action.")
    action=sys.argv[1]
    if Path(__file__).resolve()==INSTALLED:
        # The installed path is root-owned; validate the directory and file before use.
        directory(INSTALLED.parent, owner=0)
        read(INSTALLED, owner=0)
        if action=="status":
            theme=verify_theme(Path("/"), owner=0)
            print(json.dumps({"background_sha256":digest(read(theme/"background.png", owner=0)[0])}))
            return
        if os.geteuid()!=0 or not re.fullmatch(r"[1-9][0-9]*",os.environ.get("PKEXEC_UID","")):
            raise ValueError("Use graphical administrator authentication (pkexec).")
        graphical(Path("/"),action,sys.stdin.buffer)
    else:
        if os.geteuid()!=0 or action not in {*ASSETS,"restore"}:
            raise ValueError("Run the regular-user greeter/wallpaper.sh ID helper.")
        if not os.isatty(0) or not os.isatty(1) or os.environ.get("SSH_CONNECTION"):
            raise ValueError("Use a local interactive terminal.")
        perform(Path("/"),Path(__file__).resolve().parents[1]/"assets",action,lambda prompt: input(prompt).strip().lower()=="y")

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,KeyError,EOFError) as error:
        sys.exit(f"NoxArk greeter wallpaper: {error}")
