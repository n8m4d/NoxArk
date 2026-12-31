#!/usr/bin/env python3
"""Opt-in, title-only branding for the currently used systemd-boot Type #1 menu."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

PATH="/usr/sbin:/usr/bin:/sbin:/bin"
ENV={**os.environ,"PATH":PATH,"LC_ALL":"C","SYSTEMD_COLORS":"0","SYSTEMD_PAGER":""}
GUID="4a67b082-0a4c-41cf-b6c7-440b29bb8c4f"
STATE=Path("/var/lib/noxark-systemd-boot")
TITLE=re.compile(rb"(^[ \t]*title[ \t]+)([^\r\n]*)(\r?\n|$)",re.M)
ARCH_TITLE=re.compile(rb"^Arch Linux(?=$|[ \t(])")
SAFE_NAME=re.compile(r"^[A-Za-z0-9_.-]+\.conf$")
MAX=256*1024

def digest(data): return hashlib.sha256(data).hexdigest()

def secure_directory(path):
    if not path.is_dir() or path.is_symlink() or path.resolve()!=path.absolute():
        raise ValueError(f"Missing or ambiguous directory: {path}")
    info=path.stat()
    if info.st_uid!=os.geteuid() or info.st_mode&0o022:
        raise ValueError(f"Unsafe ownership/permissions: {path}")

def data_for(path):
    if path.is_symlink() or path.resolve()!=path.absolute():
        raise ValueError(f"Ambiguous entry path: {path}")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o022 or st.st_nlink!=1 or st.st_size>MAX:
            raise ValueError(f"Unsafe entry file: {path}")
        data=f.read(MAX+1)
    if len(data)>MAX or b"\0" in data:
        raise ValueError(f"Invalid entry data: {path}")
    data.decode("utf-8")
    return data

def single_title(data):
    matches=list(TITLE.finditer(data))
    if len(matches)!=1: raise ValueError("Entry must have exactly one title line.")
    m=matches[0]
    if not m[2].strip():raise ValueError("Empty entry title.")
    return m

def change_title(data, expected, replacement):
    m=single_title(data)
    if m[2]!=expected:raise ValueError("Entry title changed unexpectedly; no overwrite.")
    candidate=data[:m.start(2)]+replacement+data[m.end(2):]
    if single_title(candidate)[2]!=replacement or candidate[:m.start(2)]!=data[:m.start(2)] or candidate[m.start(2)+len(replacement):]!=data[m.end(2):]:
        raise ValueError("Candidate is not a title-only change.")
    return candidate

def fields(data,key):
    return re.findall(rb"^[ \t]*"+key+rb"[ \t]+([^\r\n]+)",data,re.M)

def validate_linux(entry,data,boot):
    linux=fields(data,b"linux")
    options=fields(data,b"options")
    if len(linux)!=1 or fields(data,b"efi") or len(options)!=1:
        raise ValueError("Only ordinary Type #1 Linux entries with one options line are supported.")
    # Restrict to direct, stock kernel paths used by Arch installations.
    if not re.fullmatch(rb"/vmlinuz-linux(?:-[A-Za-z0-9_-]+)?",linux[0].strip()):
        raise ValueError("Unsupported kernel layout; request manual review.")
    for raw in linux+fields(data,b"initrd"):
        name=raw.strip().decode("utf-8")
        p=Path(name)
        if not p.is_absolute() or ".." in p.parts or "\\" in name:
            raise ValueError("Unexpected boot resource path.")
        resource=boot/name.lstrip("/")
        if not resource.is_file() or resource.is_symlink() or resource.resolve()!=resource.absolute() or resource.stat().st_dev!=entry.stat().st_dev:
            raise ValueError(f"Missing or ambiguous boot resource: {resource}")
    return linux[0].strip(), options[0].strip(), fields(data,b"machine-id")

def run(args):return subprocess.run(args,capture_output=True,text=True,env=ENV,check=True).stdout

def decode_efi(path):
    raw=path.read_bytes()
    if len(raw)<6 or len(raw)>4096:raise ValueError("Invalid EFI variable.")
    value=raw[4:].decode("utf-16-le").rstrip("\0")
    if not value or "\0" in value:raise ValueError("Invalid EFI variable.")
    return value

def mounted(path):
    # Exact mountpoint, not parent filesystem, with stable partition UUID.
    secure_directory(path)
    raw=run(["findmnt","--json","--mountpoint",str(path),"--output","TARGET,SOURCE,FSTYPE,PARTUUID"])
    mounts=json.loads(raw)["filesystems"]
    if len(mounts)!=1 or mounts[0]["target"]!=str(path) or not mounts[0].get("partuuid"):
        raise ValueError(f"Could not prove exact mounted boot partition: {path}")
    m=mounts[0]
    if not m.get("source") or not m.get("fstype"):raise ValueError("Incomplete mount information.")
    return m["partuuid"]

def declared_mounts_check(fstab=Path("/etc/fstab")):
    if not fstab.is_file() or fstab.is_symlink():raise ValueError("Cannot verify declared boot mounts.")
    seen=set()
    for line in fstab.read_text().splitlines():
        fields=line.split("#",1)[0].split()
        if len(fields)<2 or fields[1] not in ("/boot","/efi","/boot/efi"):continue
        target=fields[1]
        if target in seen:raise ValueError("Duplicate declared boot mount.")
        seen.add(target)
        found=run(["findmnt","--noheadings","--mountpoint",target,"--output","TARGET"]).strip()
        if found!=target:raise ValueError(f"Declared boot mount is not mounted exactly: {target}")

def discover():
    declared_mounts_check()
    # LoaderInfo and LoaderEntrySelected reflect the current boot, unlike is-installed.
    efivars=Path("/sys/firmware/efi/efivars")
    info=decode_efi(efivars/f"LoaderInfo-{GUID}")
    if not re.match(r"^systemd-boot(?:\s|$)",info):raise ValueError(f"Current EFI loader is not systemd-boot: {info}")
    selected=decode_efi(efivars/f"LoaderEntrySelected-{GUID}")
    if not selected.endswith(".conf"):selected+=".conf"
    if not SAFE_NAME.fullmatch(selected) or selected.startswith(".") or "+" in selected:raise ValueError("Unsupported/boot-counted selected entry ID; no changes.")
    boot=Path(run(["bootctl","--print-boot-path"]).strip())
    esp=Path(run(["bootctl","--print-esp-path"]).strip())
    roots={}
    for p in (boot,esp):
        if not p.is_absolute():raise ValueError("Invalid boot partition path.")
        roots[p]=mounted(p)
    return roots,selected,info

def catalog(roots):
    entries={}
    for root,uuid in roots.items():
        ld=root/"loader"
        if not ld.exists():continue
        secure_directory(ld)
        d=ld/"entries"
        if not d.exists():continue
        secure_directory(d)
        if d.stat().st_dev!=root.stat().st_dev:raise ValueError("Entries directory is on a different mount.")
        for p in d.iterdir():
            if p.name.startswith(".") or not p.name.lower().endswith(".conf"):continue
            key=p.name.casefold()
            if key in entries:raise ValueError(f"Duplicate entry ID across boot partitions: {p.name}")
            entries[key]=(p,root,uuid)
    return entries

def apply_plan(roots,selected,explicit=()):
    entries=catalog(roots)
    hit=entries.get(selected.casefold())
    if not hit:raise ValueError("Current selected Type #1 entry is not in the mounted boot partitions.")
    p,root,uuid=hit
    local=data_for(p)
    fingerprint=validate_linux(p,local,root)
    active_title=single_title(local)[2]
    if not ARCH_TITLE.match(active_title) and not re.match(rb"^NoxArk(?=$|[ \t(])",active_title):
        raise ValueError("Selected entry is not a conventional Arch Linux/NoxArk title.")
    chosen=list(explicit) if explicit else [p.name]
    out=[]
    for name in chosen:
        if not SAFE_NAME.fullmatch(name) or name.startswith(".") or "+" in name:
            raise ValueError("Only ordinary, non-boot-counted .conf entry IDs are supported.")
        item=entries.get(name.casefold())
        if not item:raise ValueError(f"Entry unavailable: {name}")
        ep,er,eu=item
        original=data_for(ep)
        # Explicit siblings must use the same kernel, exact options and machine ID
        # as the currently selected entry, on the same partition.
        if er!=root or validate_linux(ep,original,er)!=fingerprint:
            raise ValueError(f"Entry is not the same installed system/kernel: {name}")
        old=single_title(original)[2]
        match=ARCH_TITLE.match(old)
        if not match:
            if re.match(rb"^NoxArk(?=$|[ \t(])",old):continue
            raise ValueError(f"Unrecognized Arch Linux title: {name}")
        new=b"NoxArk"+old[match.end():]
        out.append((ep,er,eu,original,change_title(original,old,new),old,new))
    if len({v[0] for v in out})!=len(out):raise ValueError("Duplicate selected entry.")
    return out

def restore_plan(roots,record):
    entries=catalog(roots);out=[]
    if record.get("format")!=1:raise ValueError("Unsupported backup record.")
    for saved in record["entries"]:
        item=entries.get(saved["name"].casefold())
        if not item:raise ValueError("Managed entry is missing; no stale file recreation.")
        ep,er,eu=item
        if str(ep)!=saved["path"] or eu!=saved["partuuid"]:raise ValueError("Managed entry moved to a different partition/path.")
        original=data_for(ep)
        old=saved["old"].encode("utf-8");new=saved["new"].encode("utf-8")
        if not ARCH_TITLE.match(old) or new!=b"NoxArk"+old[len(b"Arch Linux"):]:
            raise ValueError("Invalid backup title record.")
        current=single_title(original)[2]
        if current==old:continue
        replacement=change_title(original,new,old)
        out.append((ep,er,eu,original,replacement,new,old))
    return out

def atomic(path,data):
    fd,temp=tempfile.mkstemp(prefix=".noxark-title-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            os.fchmod(f.fileno(),path.stat().st_mode & 0o777)
            f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
        # Flush directory metadata when supported.
        df=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def describe(plan):
    if not plan:print("No title change needed.")
    for ep,er,eu,before,after,old,new in plan:
        print(f"{ep.name}: {old.decode()} -> {new.decode()}")
        print(f"  partition {eu}, file {ep} (all other bytes unchanged)")

def write_new(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(data);f.flush();os.fsync(f.fileno())

def syncdir(path):
    df=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(df)
    finally:os.close(df)

def transaction(plan,mode,state,check_mount=None):
    if not plan and mode=="apply":return
    # Record current files before changes, even on restoration. Never restore full
    # files from an old backup, since kernel options can subsequently change.
    backup=Path(tempfile.mkdtemp(prefix=mode+"-",dir=state))
    record={"format":1,"entries":[]}
    for i,(ep,er,eu,before,after,old,new) in enumerate(plan):
        if check_mount and check_mount(er)!=eu:raise ValueError("Boot partition changed.")
        if data_for(ep)!=before:raise ValueError("Entry changed before backup.")
        write_new(backup/f"{i}.before.conf",before)
        record["entries"].append({"name":ep.name,"path":str(ep),"partuuid":eu,"old":old.decode(),"new":new.decode(),"sha256_before":digest(before),"sha256_after":digest(after)})
    write_new(backup/"record.json",json.dumps(record,indent=2).encode())
    syncdir(backup);syncdir(state)
    print(f"Backup: {backup}")
    # Publish record before writes; an interrupted operation remains recoverable.
    active=state/"active.json"
    if mode=="apply":
        staged=backup/"active-record.json"
        write_new(staged,json.dumps(record).encode())
        # Under our exclusive state lock; no overwrite if active unexpectedly appears.
        os.link(staged,active);staged.unlink();syncdir(state)
    done=[]
    try:
        for ep,er,eu,before,after,old,new in plan:
            if check_mount and check_mount(er)!=eu:raise ValueError("Boot partition changed.")
            if data_for(ep)!=before:raise ValueError("Entry changed during operation.")
            done.append((ep,er,eu,before,after))
            atomic(ep,after)
            if data_for(ep)!=after:raise ValueError("Read-back verification failed.")
    except BaseException:
        rolled=True
        for ep,er,eu,before,after in reversed(done):
            try:
                if check_mount and check_mount(er)!=eu:raise ValueError("Mount changed.")
                current=data_for(ep)
                if current==after:atomic(ep,before)
                elif current!=before:raise ValueError("Concurrent modification.")
            except (OSError,ValueError):rolled=False
        if rolled and mode=="apply":active.unlink()
        if not rolled:print("Rollback requires manual review; active record retained.",file=sys.stderr)
        raise
    if mode=="restore":active.unlink()
    print(f"Title-only {mode} complete; reboot when ready.")

def main(argv=None, discovery=discover, state=STATE, check_mount=mounted, confirm=input):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("status","plan","apply","restore"))
    parser.add_argument("--entry",action="append",default=[],help="Explicit additional/sibling .conf ID(s); otherwise current entry only.")
    args=parser.parse_args(argv)
    if args.entry and args.mode not in ("plan","apply"):raise ValueError("--entry is only for plan/apply.")
    roots,selected,info=discovery()
    print(f"Current loader: {info}; selected ID: {selected}")
    for root,uuid in roots.items():print(f"Mounted boot partition: {root} ({uuid})")
    if args.mode=="status":
        for p,r,u in catalog(roots).values():
            try:title=single_title(data_for(p))[2].decode()
            except (OSError,ValueError,UnicodeError):title="[unreadable or invalid title]"
            print(f"{p.name}: {title}")
        print("Managed title backup active." if (state/"active.json").is_file() else "No managed title backup active.")
        return
    if args.mode=="plan":describe(apply_plan(roots,selected,args.entry));return
    if os.geteuid()!=0 and state==STATE:raise ValueError("Use sudo for explicit apply/restore.")
    if state==STATE and (not os.isatty(0) or not os.isatty(1) or os.environ.get("SSH_CONNECTION")):raise ValueError("Use a local interactive terminal, not SSH.")
    secure_directory(state.parent)
    if not state.exists():state.mkdir(mode=0o700)
    secure_directory(state)
    if state.stat().st_mode&0o077:raise ValueError("Unsafe backup directory permissions.")
    fd=os.open(state/"transaction.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"r+") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        active=state/"active.json"
        if args.mode=="apply":
            if active.exists() or active.is_symlink():raise ValueError("Managed title backup already active; restore first.")
            plan=apply_plan(roots,selected,args.entry)
        else:
            record=json.loads(data_for(active))
            plan=restore_plan(roots,record)
        describe(plan)
        if not plan and args.mode=="apply":return
        if confirm(f"{args.mode.title()} only the listed title changes? [y/N] ").strip().lower()!="y":print("Cancelled; no boot edits.");return
        transaction(plan,args.mode,state,check_mount)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,UnicodeError,KeyError,subprocess.CalledProcessError) as e:raise SystemExit(f"Stopped safely: {e}")
