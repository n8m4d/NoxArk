#!/usr/bin/env python3
import importlib.util
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/"config"))
from wallpaper_manager import CATALOG, get_choice, set_locker, locker_config

spec = importlib.util.spec_from_file_location("greeter_bg", root/"greeter/wallpaper.py")
greeter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(greeter)

def must_fail(call):
    try:
        call()
    except (OSError, ValueError):
        return
    raise AssertionError("Operation should have failed")

with tempfile.TemporaryDirectory() as name:
    tmp = Path(name)
    os.environ.update(XDG_STATE_HOME=str(tmp/"state"), XDG_RUNTIME_DIR=name, NOXARK_HOME=str(root))
    assert get_choice("desktop") == "obsidian"
    assert get_choice("locker") == "eclipse"
    for key, (_, file, expected) in CATALOG.items():
        # The original five also have legacy CLI IDs. The UI sends normalized PNGs.
        if key not in greeter.ASSETS:
            from wallpaper_manager import normalize
            png=normalize(root/"assets"/file)
            assert greeter.validated_png(png)==png
        else:
            assert greeter.ASSETS[key] == (file, expected)
        assert greeter.digest((root/"assets"/file).read_bytes()) == expected
        set_locker(key)
        assert get_choice("locker") == key
        assert get_choice("desktop") == "obsidian"
        assert "path = $NOXARK_HOME/assets/"+file in locker_config(key)
        assert "TextInput" not in locker_config(key)
        assert "input-field" in locker_config(key)
    set_locker("skyline")
    bindir = tmp/"bin"; bindir.mkdir()
    mock = bindir/"hyprlock"
    mock.write_text('#!/bin/sh\n[ "$1" = --config ] || exit 2\ncat "$2" > "$XDG_RUNTIME_DIR/lock-capture"\n')
    mock.chmod(0o700)
    os.environ["PATH"] = str(bindir)+":"+os.environ["PATH"]
    subprocess.run(["bash", str(root/"config/nx-ui"), "lock"], check=True)
    assert "path = $NOXARK_HOME/assets/wallpaper-skyline.png" in (tmp/"lock-capture").read_text()
    locker = tmp/"state/noxark/wallpaper-locker"
    locker.unlink()
    locker.symlink_to(tmp/"victim")
    must_fail(lambda: set_locker("midnight"))
    assert get_choice("locker") == "eclipse"
    assert not (tmp/"victim").exists()
    must_fail(lambda: set_locker("../bad"))

    fake = tmp/"system"
    theme = fake/"usr/share/sddm/themes/noxark"
    theme.mkdir(parents=True)
    (fake/"var/lib").mkdir(parents=True)
    qml = (root/"greeter/noxark/Main.qml").read_bytes()+b"\n// custom user styling\n"
    metadata = (root/"greeter/noxark/metadata.desktop").read_bytes()
    (theme/"Main.qml").write_bytes(qml)
    (theme/"metadata.desktop").write_bytes(metadata)
    original = (root/"assets/wallpaper-eclipse.png").read_bytes()
    bg = theme/"background.png"
    bg.write_bytes(original)
    bg.chmod(0o644)
    apply = lambda choice, yes=True: greeter.perform(fake,root/"assets",choice,lambda _: yes)
    apply("noxchan", False)
    assert bg.read_bytes() == original
    assert not (fake/"var/lib/noxark-greeter-wallpaper").exists()
    apply("noxchan")
    assert bg.read_bytes() == (root/"assets/wallpaper-noxchan.png").read_bytes()
    apply("midnight")
    assert bg.read_bytes() == (root/"assets/wallpaper-midnight.png").read_bytes()
    assert stat.S_IMODE(bg.stat().st_mode) == 0o644
    assert (theme/"Main.qml").read_bytes() == qml and (theme/"metadata.desktop").read_bytes() == metadata
    # Every new built-in image uses the existing, bounded graphical helper path.
    from wallpaper_manager import normalize
    for key,(_,file,_) in CATALOG.items():
        if key in greeter.ASSETS:continue
        png=normalize(root/"assets"/file)
        greeter.perform(fake,None,"update",lambda _:True,normalized=png)
        assert bg.read_bytes()==png
    apply("restore")
    assert bg.read_bytes() == original
    apply("skyline")
    bg.write_bytes(original)
    must_fail(lambda: apply("midnight"))
    must_fail(lambda: apply("restore"))
    assert bg.read_bytes() == original
    bg.unlink()
    bg.symlink_to(tmp/"victim")
    must_fail(lambda: apply("obsidian"))
    assert not (tmp/"victim").exists()
    bg.unlink()
    bg.write_bytes(original)
    (theme/"metadata.desktop").write_text("Name=Foreign\n")
    must_fail(lambda: apply("midnight"))
print("OK · independent choices, locker entrypoint, safe greeter apply multiple selections, restore/cancel and drift/link refusal")
