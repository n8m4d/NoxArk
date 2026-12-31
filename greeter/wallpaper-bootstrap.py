#!/usr/bin/env python3
"""Install the verified constrained helper through graphical administrator authentication."""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

DEST = Path("/usr/local/libexec/noxark-greeter-wallpaper")
MAX_HELPER = 256 * 1024
LIMIT = 2 * 1024 * 1024

def read_source(path, cap):
    with os.fdopen(os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as handle:
        st=os.fstat(handle.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>cap:
            raise ValueError(f"Unexpected source: {path.name}")
        data=handle.read(cap+1)
        if len(data)>cap:raise ValueError("Source exceeds limit.")
        return data

def verified_helper(release):
    helper=read_source(release/"greeter/wallpaper.py",MAX_HELPER)
    manifest=read_source(release/"SHA256SUMS",LIMIT).decode("utf-8")
    matches=re.findall(r"(?m)^([a-fA-F0-9]{64}) [ *](?:\./)?greeter/wallpaper\.py$",manifest)
    if len(matches)!=1 or hashlib.sha256(helper).hexdigest()!=matches[0].lower():
        raise ValueError("Greeter helper checksum does not match the release manifest.")
    if not helper.startswith(b"#!/usr/bin/python3 -I\n"):
        raise ValueError("Unexpected helper executable header.")
    return helper

def safe_destination(dest):
    for path in (dest.parent.parent.parent,dest.parent.parent,dest.parent):
        if not path.exists() and not path.is_symlink() and path==dest.parent:
            continue
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError(f"Unsafe system destination: {path}")
    if dest.exists() or dest.is_symlink():
        info=dest.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)!=0o755:
            raise ValueError("Existing helper is not a root-owned executable; refusing to overwrite.")
        return True
    return False

def bootstrap(release,dest=DEST,runner=subprocess.run,check=safe_destination):
    helper=verified_helper(release)
    present=check(dest)
    if present:
        if read_source(dest,MAX_HELPER)==helper:
            print("The verified graphical greeter helper is already installed.")
            return
        raise ValueError("A different greeter helper is installed; manual administrator review required.")
    # Send the exact already-verified bytes over stdin, not a mutable source path.
    # The only elevated program is root-owned GNU install. No policy exceptions.
    result=runner(["/usr/bin/pkexec","--disable-internal-agent","/usr/bin/install","-D","-o","root","-g","root","-m","0755","/dev/stdin",str(dest)],input=helper,capture_output=True)
    if result.returncode:
        raise ValueError("Administrator authorization or helper installation failed: "+result.stderr.decode(errors="replace").strip())
    if not check(dest) or read_source(dest,MAX_HELPER)!=helper:
        raise ValueError("Installed helper identity could not be verified.")
    print("Graphical NoxArk greeter helper installed and verified.")

if __name__=="__main__":
    if os.geteuid()==0 or len(sys.argv)!=1:
        sys.exit("Run as a normal user after explicit graphical confirmation.")
    try:
        bootstrap(Path(__file__).resolve().parents[1])
    except (ValueError,OSError,UnicodeError) as error:
        sys.exit(f"NoxArk greeter helper: {error}")
