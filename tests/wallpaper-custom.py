#!/usr/bin/env python3
"""Exercise custom-image choices, directory state, normalization and GUI-only auth contract."""
import hashlib
import io
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import struct, zlib

sys.dont_write_bytecode = True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"config"))
import wallpaper_manager as wm
from PIL import Image

def reject(fn):
    try: fn()
    except (OSError,ValueError): return
    raise AssertionError("Unsafe input accepted")

with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    os.environ.update(XDG_STATE_HOME=str(tmp/"state"),XDG_RUNTIME_DIR=temp,NOXARK_HOME=str(root),WAYLAND_DISPLAY="custom-wallpaper")
    folder=tmp/"Images # mixed"; folder.mkdir()
    second=tmp/"Locker images"; second.mkdir()
    Image.new("RGB",(800,600),(10,150,190)).save(folder/"a.png")
    Image.new("RGB",(640,480),(20,50,190)).save(folder/"b.jpg")
    Image.new("RGBA",(100,100),(20,50,190,0)).save(second/"lock.webp")
    (folder/"bad.jpg").write_text("not an image")
    (folder/"link.png").symlink_to(folder/"a.png")
    (folder/"directory.png").mkdir()
    os.mkfifo(folder/"fifo.png")
    assert [p.name for p in wm.files_in(folder)]==["a.png","b.jpg","bad.jpg"]
    reject(lambda:wm.normalize(folder/"bad.jpg"))
    reject(lambda:wm.normalize(folder/"link.png"))
    reject(lambda:wm.normalize(folder/"fifo.png"))
    def chunk(kind,data): return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    bomb=tmp/"huge.png"
    bomb.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",200000,200000,8,2,0,0,0))+chunk(b"IDAT",b"")+chunk(b"IEND",b""))
    reject(lambda:wm.normalize(bomb))
    wm.set_folder("desktop",folder)
    wm.set_folder("locker",second)
    assert wm.get_folder("desktop")==folder and wm.get_folder("locker")==second and wm.get_folder("greeter") is None
    data=wm.normalize(folder/"b.jpg")
    with Image.open(io.BytesIO(data)) as image:
        assert image.mode=="RGB" and image.size==(640,480)
        assert not image.info
    key=wm.cache_image(folder/"a.png")
    assert wm.image_path(key).is_file()
    assert key=="custom-"+hashlib.sha256(wm.image_path(key).read_bytes()).hexdigest()
    lockkey=wm.cache_image(second/"lock.webp")
    wm.set_locker(lockkey,"lock.webp")
    assert wm.get_choice("locker")==lockkey and wm.get_source("locker")=="lock.webp"

    binpath=tmp/"bin"; binpath.mkdir()
    sway=binpath/"swaybg"
    sway.write_text('#!/bin/bash\n[[ $1 == -i && -s $2 && $3 == -m && $4 == fill ]] || exit 1\necho "$2" >> "$XDG_RUNTIME_DIR/log"\necho "$$" >> "$XDG_RUNTIME_DIR/pids"\nfor i in {1..90}; do sleep .2; done\n')
    sway.chmod(0o700)
    lock=binpath/"hyprlock"
    lock.write_text('#!/bin/sh\ncat "$2" > "$XDG_RUNTIME_DIR/lock-capture"\np=$(sed -n "s/^ *path = //p" "$2"); test -s "$p"\n')
    lock.chmod(0o700)
    os.environ["PATH"]=str(binpath)+":"+os.environ["PATH"]
    def nx(*args):
        return subprocess.run(["bash",str(root/"config/nx-ui"),*args],check=True,capture_output=True,timeout=5)
    try:
        nx("wallpaper-select",key,"a.png")
        assert wm.get_choice("desktop")==key and wm.get_source("desktop")=="a.png"
        nx("wallpaper-toggle")
        key2=wm.get_choice("desktop")
        assert key2!=key and wm.get_source("desktop")=="b.jpg"
        nx("wallpaper-toggle") # skip unsupported bad.jpg and wrap
        assert wm.get_choice("desktop")==key
        nx("lock")
        config=(tmp/"lock-capture").read_text()
        assert re.search(r"path = /[^\n]+/noxark-lock-[^\n]+/wallpaper.png",config)
        assert "path = $NOXARK_HOME/assets" not in config
        # Removing source directory does not remove cached selected images.
        folder.rename(tmp/"moved")
        second.rename(tmp/"moved-locker")
        os.environ["WAYLAND_DISPLAY"]="new-session"
        nx("wall")
        assert wm.get_choice("desktop")==key and wm.get_choice("locker")==lockkey
        assert wm.image_path(lockkey).is_file()
        assert wm.get_folder("desktop")==folder
        assert subprocess.run(["bash",str(root/"config/nx-ui"),"wallpaper-toggle"],capture_output=True,timeout=5).returncode != 0
        assert wm.get_choice("desktop")==key
        wm.set_folder("desktop",None)
        nx("wallpaper-toggle")
        assert wm.get_choice("desktop")=="obsidian"
    finally:
        if (tmp/"pids").exists():
            import signal
            for pid in (tmp/"pids").read_text().splitlines():
                try:os.kill(int(pid),signal.SIGTERM)
                except ProcessLookupError:pass

    # Existing helper graphical invocation; do not authenticate or change host files.
    class FakeHelper:
        def exists(self): return True
        def lstat(self): return SimpleNamespace(st_mode=stat.S_IFREG|0o755,st_uid=0)
        def __str__(self): return "/usr/local/libexec/noxark-greeter-wallpaper"
    old=wm.HELPER
    wm.HELPER=FakeHelper()
    calls=[]
    def runner(args,**kwargs):
        calls.append((args,kwargs))
        return SimpleNamespace(returncode=0,stdout=b"",stderr=b"")
    with patch.object(wm,"verified_greeter_helper") as check:
        wm.greeter_change("update",data,runner=runner)
        check.assert_called_once()
    assert calls[0][0][-1]=="ensure"
    assert calls[1][0]==["/usr/bin/pkexec","--disable-internal-agent","/usr/local/libexec/noxark-greeter-wallpaper","update"]
    assert calls[1][1]["input"]==data
    def deny(args,**kwargs):
        return SimpleNamespace(returncode=126 if args[0]=="/usr/bin/pkexec" else 0,stdout=b"",stderr=b"")
    with patch.object(wm,"verified_greeter_helper"):
        reject(lambda:wm.greeter_change("update",data,runner=deny))
    assert wm.get_folder("greeter") is None
    wm.HELPER=old
print("OK · custom folder choices; normalization and symlink/FIFO/corrupt refusal; desktop select/rotate/restart, locker cache and source-folder move; graphical-only authentication command/cancellation")
