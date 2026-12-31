#!/usr/bin/env python3
"""Stage a reviewed official Calamares release; never run extracted code or install packages."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tarfile

UPSTREAM="https://codeberg.org/Calamares/calamares"
# Upstream's current 2026 signing key must be independently reviewed first.
# No hash/fingerprint guessed from a mirror; user-supplied review values are required.
SUPPORTED={"3.4.2","3.4.3"}

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def run(args):return subprocess.run(args,capture_output=True,text=True,check=True)
def verify(version,archive,sig,key,fingerprint,expected,out):
    if version not in SUPPORTED:raise ValueError("Release version requires a new upstream review.")
    if not re.fullmatch(r"[A-Fa-f0-9]{40}",fingerprint) or not re.fullmatch(r"[A-Fa-f0-9]{64}",expected):
        raise ValueError("Exact independently verified full signer fingerprint and archive SHA256 required.")
    fp=fingerprint.upper()
    if out.exists() or out.is_symlink():raise ValueError("Use a new staging directory.")
    if len({archive.name,sig.name,key.name})!=3 or "VERIFIED-SOURCE.json" in {archive.name,sig.name,key.name}:raise ValueError("Duplicate or reserved release material filenames.")
    for p in (archive,sig,key):
        if not p.is_file() or p.is_symlink():raise ValueError("Expected local regular upstream release/signature/public-key files.")
    if archive.stat().st_size>128*1024*1024 or sig.stat().st_size>1024*1024 or key.stat().st_size>1024*1024:
        raise ValueError("Unexpected release material sizes.")
    if digest(archive)!=expected.lower():raise ValueError("Archive SHA256 mismatch.")
    with tempfile.TemporaryDirectory(prefix="noxark-calamares-gnupg-") as gh:
        cmd=["gpg","--homedir",gh,"--batch","--no-auto-key-retrieve"]
        listing=run(cmd+["--with-colons","--import-options","show-only","--dry-run","--import",str(key)]).stdout.splitlines()
        fprs={line.split(":")[9].upper() for line in listing if line.startswith("fpr:")}
        if fp not in fprs:raise ValueError("Provided official signer key does not match independently reviewed fingerprint.")
        run(cmd+["--import",str(key)])
        result=run(cmd+["--status-fd=1","--verify",str(sig),str(archive)]).stdout.splitlines()
        valid=[line.split() for line in result if line.startswith("[GNUPG:] VALIDSIG ")]
        if len(valid)!=1 or fp not in (valid[0][2].upper(),valid[0][-1].upper()):
            raise ValueError("Release signature is not tied to the reviewed signer.")
        if any(re.match(r"^\[GNUPG:\] (?:BADSIG|ERRSIG|EXPSIG|EXPKEYSIG|REVKEYSIG|KEYEXPIRED|SIGEXPIRED)",line) for line in result):
            raise ValueError("Release signature or signing key is expired/revoked/invalid.")
    # Do not extract; inspect names only, reject traversals or escaping links.
    source_root=f"calamares-{version}"
    count=0
    with tarfile.open(archive,"r:*") as tf:
        for m in tf:
            path=Path(m.name)
            if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0]!=source_root or m.isdev():
                raise ValueError("Unexpected source archive layout.")
            if m.issym() or m.islnk():
                link=Path(m.linkname)
                if link.is_absolute() or ".." in link.parts:raise ValueError("Unsafe archive link.")
            count+=1
            if count>100000:raise ValueError("Unexpected source archive size.")
    if count<10:raise ValueError("Archive does not appear to be a source release.")
    out.mkdir(mode=0o700)
    shutil.copy2(archive,out/archive.name);shutil.copy2(sig,out/sig.name);shutil.copy2(key,out/key.name)
    record={"upstream":UPSTREAM,"version":version,"archive":archive.name,"sha256":expected.lower(),"reviewed_fingerprint":fp,"signature_verified":True,"package_build_verified":False,"installer_qualified":False}
    (out/"VERIFIED-SOURCE.json").write_text(json.dumps(record,indent=2)+"\n")
    print(f"Verified official release staged at {out}. This is NOT a built or qualified installer.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version",required=True);p.add_argument("--archive",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--key",type=Path,required=True);p.add_argument("--fingerprint",required=True);p.add_argument("--sha256",required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:verify(a.version,a.archive,a.signature,a.key,a.fingerprint,a.sha256,a.out)
    except (ValueError,OSError,subprocess.CalledProcessError,tarfile.TarError) as e:p.exit(2,f"Stopped safely: {e}\n")
