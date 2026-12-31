from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"branding"))
from os_identity import apply
with TemporaryDirectory() as t:
    root=Path(t)
    for d in ("etc","usr/lib","var/lib"): (root/d).mkdir(parents=True)
    vendor=root/"usr/lib/os-release";target=root/"etc/os-release"
    arch=b'NAME="Arch Linux"\nPRETTY_NAME="Arch Linux"\nID=arch\nBUILD_ID=rolling\n'
    vendor.write_bytes(arch)
    target.symlink_to("../usr/lib/os-release")
    apply(root,"apply");assert not target.is_symlink() and b'NAME="NoxArk"' in target.read_bytes() and b'ID=arch' in target.read_bytes()
    assert vendor.read_bytes()==arch
    apply(root,"apply");apply(root,"restore");assert target.is_symlink() and target.read_bytes()==arch
    target.unlink();target.write_bytes(b'NAME="Other OS"\nID=arch\n')
    try:apply(root,"apply")
    except ValueError:pass
    else:raise AssertionError("overwrote custom identity")
    target.unlink();apply(root,"apply");apply(root,"restore");assert not target.exists()
    target.write_bytes(arch);apply(root,"apply")
    target.write_bytes(b'replaced')
    try:apply(root,"restore")
    except ValueError:pass
    else:raise AssertionError("overwrote external change")
print("OK · branding, compatibility, idempotence, restore, custom identity refusal")
