#!/usr/bin/env python3
"""Graphical helper/installer fixtures with no real Polkit elevation or system changes."""
import importlib.util
import io
from pathlib import Path
import hashlib
import json
import os
import struct
import subprocess
import tempfile
import zlib

ROOT=Path(__file__).resolve().parents[1]

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

g=module("greeter_wallpaper","greeter/wallpaper.py")
b=module("greeter_bootstrap","greeter/wallpaper-bootstrap.py")

def chunk(tag,data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)

def png(rgb,w=2,h=2,extra=b""):
    raw=(b"\x00"+rgb*w)*h
    return g.PNG_MAGIC+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+extra+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")

def must_fail(call):
    try:call()
    except (OSError,ValueError):return
    raise AssertionError("Expected safe refusal.")

one=png(b"\x08\x18\x20")
two=png(b"\x44\x88\xcc")
assert g.validated_png(one)==one
must_fail(lambda:g.validated_png(png(b"\x00\x00\x00",extra=chunk(b"tEXt",b"forbidden"))))
must_fail(lambda:g.validated_png(one[:-1]+b"\xff"))
must_fail(lambda:g.validated_png(one+b"extra"))
must_fail(lambda:g.validated_png(one[:-12]))
must_fail(lambda:g.validated_png(g.PNG_MAGIC+chunk(b"IHDR",struct.pack(">IIBBBBB",4000,1080,8,2,0,0,0))+chunk(b"IDAT",b"dummy")+chunk(b"IEND",b"")))
must_fail(lambda:g.validated_png(b"x"*(g.MAX_GUI+1)))

with tempfile.TemporaryDirectory() as name:
    r=Path(name)
    theme=r/"usr/share/sddm/themes/noxark";theme.mkdir(parents=True)
    (r/"var/lib").mkdir(parents=True)
    qml=(ROOT/"greeter/noxark/Main.qml").read_bytes()+b"\n// custom styling retained"
    meta=(ROOT/"greeter/noxark/metadata.desktop").read_bytes()
    (theme/"Main.qml").write_bytes(qml)
    (theme/"metadata.desktop").write_bytes(meta)
    bg=theme/"background.png"
    original=(ROOT/"assets/wallpaper-eclipse.png").read_bytes()
    bg.write_bytes(original);bg.chmod(0o644)
    state=r/"var/lib/noxark-greeter-wallpaper"
    # Existing p10 legacy backup is recognized and remains the restore baseline.
    g.perform(r,ROOT/"assets","noxchan",lambda _:True)
    backup=state/"original.png";assert backup.read_bytes()==original
    before=(state/"active.json").read_bytes()
    must_fail(lambda:g.graphical(r,"update",io.BytesIO(one+b"junk")))
    assert (state/"active.json").read_bytes()==before
    g.graphical(r,"update",io.BytesIO(one))
    assert bg.read_bytes()==one and backup.read_bytes()==original
    g.graphical(r,"update",io.BytesIO(two))
    assert bg.read_bytes()==two and backup.read_bytes()==original
    assert (theme/"Main.qml").read_bytes()==qml and (theme/"metadata.desktop").read_bytes()==meta
    g.graphical(r,"restore",io.BytesIO())
    assert bg.read_bytes()==original and not (state/"active.json").exists()
    # New GUI transaction can be restored through legacy terminal operation too.
    g.graphical(r,"update",io.BytesIO(one))
    g.perform(r,ROOT/"assets","restore",lambda _:True)
    assert bg.read_bytes()==original
    # Detect concurrent external modification, keep custom file.
    g.graphical(r,"update",io.BytesIO(one))
    bg.write_bytes(two)
    must_fail(lambda:g.graphical(r,"restore",io.BytesIO()))
    assert bg.read_bytes()==two
    bg.unlink();victim=r/"victim";bg.symlink_to(victim)
    must_fail(lambda:g.graphical(r,"update",io.BytesIO(one)))
    assert not victim.exists()

with tempfile.TemporaryDirectory() as name:
    r=Path(name);rel=r/"source";(rel/"greeter").mkdir(parents=True)
    helper=(ROOT/"greeter/wallpaper.py").read_bytes()
    (rel/"greeter/wallpaper.py").write_bytes(helper)
    (rel/"SHA256SUMS").write_text(hashlib.sha256(helper).hexdigest()+"  greeter/wallpaper.py\n")
    dest=r/"installed"
    calls=[]
    def mock(args,**kwargs):
        calls.append(args)
        assert args[:4]==["/usr/bin/pkexec","--disable-internal-agent","/usr/bin/install","-D"]
        assert args[-2:]==["/dev/stdin",str(dest)]
        assert kwargs["input"]==helper
        dest.write_bytes(kwargs["input"])
        return subprocess.CompletedProcess(args,0,b"",b"")
    def check(path):return path.is_file()
    b.bootstrap(rel,dest,mock,check)
    assert dest.read_bytes()==helper and len(calls)==1
    b.bootstrap(rel,dest,mock,check);assert len(calls)==1
    dest.write_bytes(b"unrelated")
    must_fail(lambda:b.bootstrap(rel,dest,mock,check))
    assert dest.read_bytes()==b"unrelated"
    dest.unlink()
    def denied(args,**kwargs):return subprocess.CompletedProcess(args,126,b"",b"cancelled")
    must_fail(lambda:b.bootstrap(rel,dest,denied,check))
    assert not dest.exists()
    (rel/"greeter/wallpaper.py").write_bytes(helper+b"\n# altered")
    must_fail(lambda:b.bootstrap(rel,dest,mock,check))
    assert not dest.exists()
print("OK · strict normalized PNG; p10 legacy backup migration, GUI update/restore, metadata unchanged, custom/drift/symlink refusal; checksum bootstrap, fixed authenticated install argv, cancellation and unrelated-helper refusal")
