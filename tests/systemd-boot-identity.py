#!/usr/bin/env python3
"""Actual CLI entrypoint under isolated temporary mount fixtures; no live boot files."""
import importlib.util
from pathlib import Path
import tempfile
import contextlib
import io

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("identity",ROOT/"boot/systemd-boot-identity.py")
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
BASE=b"# system entry\ntitle   Arch Linux (linux)\nlinux /vmlinuz-linux\ninitrd /amd-ucode.img\ninitrd /initramfs-linux.img\noptions root=UUID=example rw quiet\n"
FALLBACK=BASE.replace(b"(linux)",b"(fallback initramfs)").replace(b"initramfs-linux.img",b"initramfs-linux-fallback.img")
FOREIGN=BASE.replace(b"UUID=example",b"UUID=foreign")
WINDOWS=b"title Windows Boot Manager\nefi /EFI/Microsoft/Boot/bootmgfw.efi\n"
def fixture():
    t=tempfile.TemporaryDirectory()
    root=Path(t.name)
    boot=root/"boot"
    entries=boot/"loader/entries";entries.mkdir(parents=True)
    for name in ("vmlinuz-linux","amd-ucode.img","initramfs-linux.img","initramfs-linux-fallback.img"):(boot/name).write_bytes(b"fixture")
    for name,data in [("arch.conf",BASE),("arch-fallback.conf",FALLBACK),("other.conf",FOREIGN),("windows.conf",WINDOWS)]:
        (entries/name).write_bytes(data)
    (boot/"loader/loader.conf").write_text("default arch.conf\ntimeout 5\n")
    state=root/"state";state.mkdir(mode=0o700)
    return t,boot,entries,state

with contextlib.redirect_stdout(io.StringIO()) as output:
    t,b,e,s=fixture()
    with t:
        def cli(argv,answer="y"):
            a.main(argv,discovery=lambda:({b:"partition-demo"},"arch.conf","systemd-boot 261"),state=s,check_mount=lambda _: "partition-demo",confirm=lambda _: answer)
        cli(["status"]);cli(["plan"])
        assert (e/"arch.conf").read_bytes()==BASE and not (s/"active.json").exists()
        cli(["apply"],answer="n")
        assert (e/"arch.conf").read_bytes()==BASE and not (s/"active.json").exists()
        # Explicit sibling and selected, preserving unrelated foreign Arch and Windows.
        cli(["apply","--entry","arch.conf","--entry","arch-fallback.conf"])
        assert (e/"arch.conf").read_bytes()==BASE.replace(b"Arch Linux",b"NoxArk")
        assert (e/"arch-fallback.conf").read_bytes()==FALLBACK.replace(b"Arch Linux",b"NoxArk")
        assert (e/"other.conf").read_bytes()==FOREIGN and (e/"windows.conf").read_bytes()==WINDOWS
        assert (b/"loader/loader.conf").read_text()=="default arch.conf\ntimeout 5\n"
        # Future kernel option update remains untouched during restore.
        revised=(e/"arch.conf").read_bytes().replace(b"rw quiet",b"rw loglevel=3 new-option")
        (e/"arch.conf").write_bytes(revised)
        cli(["restore"])
        assert (e/"arch.conf").read_bytes()==revised.replace(b"NoxArk",b"Arch Linux")
        assert (e/"arch-fallback.conf").read_bytes()==FALLBACK and not (s/"active.json").exists()
        # Foreign installation cannot be selected even by an explicit ID.
        for argv in (["plan","--entry","other.conf"],["plan","--entry","windows.conf"]):
            try:cli(argv)
            except ValueError:pass
            else:raise AssertionError("Foreign entry accepted")
        # Duplicate title lines and symlinked entry are refused.
        (e/"arch.conf").write_bytes(BASE+b"title Arch Linux duplicate\n")
        try:cli(["apply"])
        except ValueError:pass
        else:raise AssertionError("Duplicate title accepted")
        (e/"arch.conf").unlink();(e/"arch.conf").symlink_to(e/"other.conf")
        try:cli(["apply"])
        except ValueError:pass
        else:raise AssertionError("Symlink entry accepted")
        (e/"arch.conf").unlink();(e/"arch.conf").write_bytes(BASE)
        cli(["apply"])
        (e/"arch.conf").write_bytes(BASE.replace(b"Arch Linux",b"Customized"))
        try:cli(["restore"])
        except ValueError:pass
        else:raise AssertionError("Customized title overwritten")
        assert (s/"active.json").exists()
    t,b,e,s=fixture()
    with t:
        # Inject a write failure on second file and verify first file restored.
        real=a.atomic
        count=[0]
        def failing(path,data):
            count[0]+=1
            if count[0]==2:raise OSError("fixture write failure")
            return real(path,data)
        a.atomic=failing
        try:
            a.main(["apply","--entry","arch.conf","--entry","arch-fallback.conf"],discovery=lambda:({b:"partition-demo"},"arch.conf","systemd-boot 261"),state=s,check_mount=lambda _: "partition-demo",confirm=lambda _: "y")
        except OSError:pass
        else:raise AssertionError("Expected write failure")
        finally:a.atomic=real
        assert (e/"arch.conf").read_bytes()==BASE and (e/"arch-fallback.conf").read_bytes()==FALLBACK and not (s/"active.json").exists()
    t,b,e,s=fixture()
    with t:
        # Detected partition substitution must stop before editing title.
        try:a.main(["apply"],discovery=lambda:({b:"partition-demo"},"arch.conf","systemd-boot 261"),state=s,check_mount=lambda _: "foreign-partition",confirm=lambda _: "y")
        except ValueError:pass
        else:raise AssertionError("Accepted changed mount")
        assert (e/"arch.conf").read_bytes()==BASE
# Exercise real mount parser with mocked command output and stand-alone EFI decoding.
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/"fstab";f.write_text("UUID=boot /boot vfat defaults 0 2\n")
    real=a.run
    try:
        a.run=lambda argv:"/\n"
        try:a.declared_mounts_check(f)
        except ValueError:pass
        else:raise AssertionError("Allowed unmounted declared boot")
        a.run=lambda argv:"/boot\n"
        a.declared_mounts_check(f)
        efivar=Path(tmp)/"LoaderEntrySelected"
        efivar.write_bytes(b"\x07\x00\x00\x00"+"arch.conf\0".encode("utf-16-le"))
        assert a.decode_efi(efivar)=="arch.conf"
    finally:a.run=real
assert "Windows Boot Manager" in output.getvalue()
print("systemd-boot identity fixtures OK: status/plan, cancellation, title-only byte check, same-system siblings, unrelated OS/default unchanged, future-options restore, invalid/symlink refusal, rollback, mount substitution refusal.")
