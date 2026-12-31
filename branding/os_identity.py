#!/usr/bin/env python3
"""Explicit, reversible display branding for an Arch-based NoxArk installation."""
import base64
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

def brand(vendor):
    lines=vendor.decode("utf-8").splitlines()
    if not any(l in ("ID=arch",'ID="arch"') for l in lines):
        raise ValueError("Arch vendor ID required.")
    fields={"NAME","PRETTY_NAME","VARIANT","VARIANT_ID","NOXARK_BRANDING"}
    output=[l for l in lines if l.split("=",1)[0] not in fields]
    output.extend(['NAME="NoxArk"','PRETTY_NAME="NoxArk"','VARIANT="NoxArk"','VARIANT_ID=noxark','NOXARK_BRANDING=1'])
    return ("\n".join(output)+"\n").encode()

def write_atomic(path,data,mode=0o644):
    fd,tmp=tempfile.mkstemp(prefix=".noxark-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno()); os.fchmod(f.fileno(),mode)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def encode(b): return base64.b64encode(b).decode("ascii")
def decode(s): return base64.b64decode(s,validate=True)

def apply(root, action):
    vendor=root/"usr/lib/os-release"; target=root/"etc/os-release"
    state=root/"var/lib/noxark-branding"; record=state/"original.json"
    if state.is_symlink() or (state.exists() and not state.is_dir()):
        raise ValueError("Unexpected branding state path.")
    if state.exists() and (state.stat().st_uid != os.geteuid() or stat.S_IMODE(state.stat().st_mode)!=0o700):
        raise ValueError("Unexpected branding state owner or permissions.")
    if record.is_symlink(): raise ValueError("Unexpected branding record.")
    payload=brand(vendor.read_bytes())
    if record.exists():
        backup=json.loads(record.read_text())
        managed=decode(backup["managed"])
        regular=target.exists() and not target.is_symlink() and target.is_file()
        if not regular or target.read_bytes()!=managed:
            raise ValueError("OS identity differs from the saved NoxArk identity; refusing to overwrite.")
        if action=="apply":
            print("NoxArk identity already active."); return
        old=backup["kind"]
        if old=="symlink":
            # Create a replacement symlink in a private temporary directory, then atomically swap.
            with tempfile.TemporaryDirectory(prefix=".noxark-",dir=target.parent) as temp:
                link=Path(temp)/"link"; link.symlink_to(backup["link"]); os.replace(link,target)
        elif old=="regular": write_atomic(target,decode(backup["content"]),backup["mode"])
        elif old=="absent": target.unlink()
        else: raise ValueError("Unknown original identity type.")
        record.unlink()
        print("Original OS identity restored."); return
    if action=="restore": raise ValueError("No managed branding backup.")
    if target.is_symlink():
        # Real host uses /usr/lib/os-release and may have an absolute or relative symlink.
        link=os.readlink(target)
        if link!="/usr/lib/os-release" and target.resolve()!=vendor.resolve():
            raise ValueError("Unrecognized OS identity symlink.")
        backup={"kind":"symlink","link":link}
    elif target.exists():
        if not target.is_file() or target.read_bytes()!=vendor.read_bytes():
            raise ValueError("Custom OS identity exists; refusing to overwrite.")
        backup={"kind":"regular","content":encode(target.read_bytes()),"mode":stat.S_IMODE(target.stat().st_mode)}
    else: backup={"kind":"absent"}
    # Keep release identification for third-party scripts; do not edit the vendor file.
    state.mkdir(mode=0o700,exist_ok=True)
    backup["managed"]=encode(payload)
    write_atomic(record,json.dumps(backup).encode(),0o600)
    try: write_atomic(target,payload)
    except BaseException:
        record.unlink(); raise
    print("System display identity: NoxArk (ID=arch, original backed up).")

def main():
    if os.geteuid()!=0 or len(sys.argv)!=2 or sys.argv[1] not in ("apply","restore"):
        sys.exit("Usage: sudo python3 branding/os_identity.py apply|restore")
    try: apply(Path("/"),sys.argv[1])
    except (OSError,ValueError,KeyError) as e: sys.exit(f"Branding stopped: {e}")
if __name__=="__main__": main()
