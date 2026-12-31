#!/usr/bin/env python3
"""Opt-in NoxArk GRUB appearance; never install or replace the bootloader."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

DROP = 'GRUB_DISTRIBUTOR="NoxArk"\nGRUB_THEME="/boot/grub/themes/noxark-raven/theme.txt"\n'
DROP_NAME = "90-noxark-appearance.cfg"
THEME_NAME = "noxark-raven"
SRC = Path(__file__).resolve().parent / "theme"
EXPECTED = {"theme.txt", "background.png"} | {f"{style}_{part}.png" for style in ("selected","terminal") for part in ("c","n","ne","e","se","s","sw","w","nw")}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def regular(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Expected a regular file: {path}")

def directory(path):
    if not path.is_dir() or path.is_symlink() or path.resolve()!=path.absolute() or path.stat().st_uid!=os.geteuid() or path.stat().st_mode & 0o022:
        raise ValueError(f"Expected a real directory: {path}")

def atomic_copy(src,dest):
    fd,name=tempfile.mkstemp(prefix=".noxark-",dir=dest.parent)
    os.close(fd)
    try:
        shutil.copyfile(src,name)
        os.chmod(name,src.stat().st_mode & 0o777)
        with open(name,"rb") as f: os.fsync(f.fileno())
        os.replace(name,dest)
    finally:
        if os.path.exists(name):os.unlink(name)

def assignments(path):
    out={}
    for line in path.read_text().splitlines():
        m=re.match(r"^\s*(GRUB_[A-Z0-9_]+)\s*=\s*(.*?)\s*$",line)
        if m:
            k,v=m.groups()
            if k in out: raise ValueError(f"Duplicate GRUB setting: {k}")
            out[k]=v.strip("'\"")
    return out

def boot_signature(text):
    # Preserve entry order, identifiers, scripts, kernel args, initrd, chainloader,
    # filesystem/cryptodisk/root commands etc. Compare all generated entry bodies.
    result=[]
    in_entry=False
    for line in text.splitlines():
        s=line.strip()
        if re.match(r"^(menuentry|submenu)\s",s):
            in_entry=True
            # Compare ID, classes except distribution-specific class, all other flags.
            if s.startswith("menuentry") or s.startswith("submenu"):
                # Only normalize stock gnulinux identifiers, preserving unrelated
                # menu names (including os-prober/dual-boot entries) byte for byte.
                if re.search(r"['\"]gnulinux-[^'\"]+['\"]",s):
                    def title(m):
                        text=m[3]
                        if m[1]=="submenu":
                            text=re.sub(r"^Advanced options for (?:Arch Linux|Arch|NoxArk Linux|NoxArk)$","Advanced options for DISTRO",text)
                        else:
                            text=re.sub(r"^(?:Arch Linux|Arch|NoxArk Linux|NoxArk)(?=$|, with Linux )","DISTRO",text)
                        return m[1]+" "+m[2]+text+m[2]
                    s=re.sub(r"^(menuentry|submenu)\s+(['\"])(.*?)\2",title,s,count=1)
                    s=re.sub(r"--class (arch|noxark)\b","--class DISTRO",s)
                result.append(s)
        elif in_entry and s and not s.startswith("#"):
            # Generator localizes its informational echo messages incl distro name.
            # Do not alter the actual commands or kernel paths.
            if s.startswith("echo "): continue
            if s.startswith("### "): continue
            result.append(s)
    # Header before first entry: preserve default, timeout and fallback semantics.
    header=text.splitlines()
    choices=[l.strip() for l in header if re.match(r"^\s*set\s+(default|timeout|timeout_style|fallback)=",l)]
    return result,choices

def guard_generated(old,new,apply):
    if not re.search(r"^\s*menuentry\s",old,re.M) or not re.search(r"^\s*menuentry\s",new,re.M):
        raise ValueError("Could not prove valid generated entries.")
    if apply and (not re.search(r"^\s*menuentry\s+['\"]NoxArk",new,re.M) or "noxark-raven/theme.txt" not in new):
        raise ValueError("Candidate lacks NoxArk menu or theme.")
    if not apply and "noxark-raven/theme.txt" in new:
        raise ValueError("Theme remains in restored candidate.")
    if boot_signature(old)!=boot_signature(new):
        raise ValueError("Candidate changes boot entries, boot commands or timeout/default. No configuration installed. Refresh stock GRUB independently and retry if appropriate.")

def run(args):
    subprocess.run(args,check=True,env={**os.environ,"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LC_ALL":"C"})

def perform(root,mode,runner=run):
    boot=root/"boot/grub"; defaults=root/"etc/default/grub"; cfg=boot/"grub.cfg"
    drop_dir=root/"etc/default/grub.d"; drop=drop_dir/DROP_NAME
    themes=boot/"themes"; theme=themes/THEME_NAME
    state=root/"var/lib/noxark-grub"; active=state/"active.json"
    for p in (root/"boot",boot,defaults.parent,state.parent):directory(p)
    for p in (defaults,cfg):regular(p)
    if not state.exists():state.mkdir(mode=0o700)
    directory(state)
    if state.stat().st_uid!=os.geteuid() or state.stat().st_mode & 0o077:raise ValueError("Unsafe backup permissions.")
    import fcntl
    lock=state/"transaction.lock"
    fd=os.open(lock,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"r+") as lockfile:
        fcntl.flock(lockfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if mode=="apply":
            if active.exists() or active.is_symlink():raise ValueError("Managed GRUB theme already installed; restore first.")
        else:
            regular(active)
        opts=assignments(defaults)
        if opts.get("GRUB_DEFAULT","0")!="0" or opts.get("GRUB_SAVEDEFAULT","false") not in ("false",""):
            raise ValueError("Non-default boot selection or saved entries need manual review.")
        if opts.get("GRUB_THEME") or opts.get("GRUB_BACKGROUND") or opts.get("GRUB_TERMINAL") or opts.get("GRUB_TERMINAL_OUTPUT","gfxterm") not in ("","gfxterm"):
            raise ValueError("Existing theme, background or non-graphics terminal; refusing to override.")
        if opts.get("GRUB_DISTRIBUTOR","") not in ("","Arch","Arch Linux","NoxArk"):
            raise ValueError("Existing distributor is not a recognized standard value.")
        # Hidden menus or custom authentication are intentionally not changed.
        if opts.get("GRUB_TIMEOUT_STYLE","menu")!="menu" or not re.fullmatch(r"\d+",opts.get("GRUB_TIMEOUT","5")) or int(opts.get("GRUB_TIMEOUT","5"))==0:
            raise ValueError("Hidden/immediate boot layout; refusing to change it.")
        if drop_dir.exists() or drop_dir.is_symlink():directory(drop_dir)
        if themes.exists() or themes.is_symlink():directory(themes)
        if drop_dir.exists() and any(p.name!=DROP_NAME for p in drop_dir.glob("*.cfg")):
            raise ValueError("Additional GRUB drop-ins need manual review.")
        old=cfg.read_text()
        if "DO NOT EDIT THIS FILE" not in old or not re.search(r"^\s*menuentry\s+['\"](?:Arch Linux|Arch|NoxArk)",old,re.M):
            raise ValueError("Expected a conventional generated Arch/NoxArk GRUB configuration.")
        if re.search(r"^\s*(set\s+superusers=|password_pbkdf2\s)",old,re.M):
            raise ValueError("Custom GRUB authentication needs manual review.")
        if mode=="apply" and (drop.exists() or drop.is_symlink() or theme.exists() or theme.is_symlink()):
            raise ValueError("Appearance files already exist; refusing to replace them.")
        if mode=="restore":
            record=json.loads(active.read_text())
            regular(drop);directory(theme)
            if drop.read_text()!=DROP or {p.name for p in theme.iterdir()}!=EXPECTED or any(p.is_symlink() or not p.is_file() or digest(p)!=record["assets"][p.name] for p in theme.iterdir()):
                raise ValueError("Managed files changed; refusing automatic restoration.")
        runner(["grub-script-check",str(cfg)])
        # Backup the exact current configuration, before staging anything.
        backup=Path(tempfile.mkdtemp(prefix=mode+"-",dir=state))
        shutil.copy2(cfg,backup/"grub.cfg")
        shutil.copy2(defaults,backup/"default-grub")
        old_hash=digest(cfg); defaults_hash=digest(defaults)
        old_drop=backup/"drop-in.cfg"
        staged_theme=False;staged_drop=False;removed_drop=False
        temp_fd,temp_name=tempfile.mkstemp(prefix=".noxark-grub-",suffix=".cfg",dir=boot)
        os.close(temp_fd);temp=Path(temp_name)
        try:
            if mode=="apply":
                if {p.name for p in SRC.iterdir()}!=EXPECTED or any(p.is_symlink() or not p.is_file() for p in SRC.iterdir()):
                    raise ValueError("Unexpected theme assets.")
                drop_dir.mkdir(mode=0o755,exist_ok=True);themes.mkdir(mode=0o755,exist_ok=True)
                theme.mkdir(mode=0o755);staged_theme=True
                for p in sorted(SRC.iterdir()):
                    shutil.copyfile(p,theme/p.name);os.chmod(theme/p.name,0o644)
                assets={p.name:digest(p) for p in theme.iterdir()}
                old_drop.write_text(DROP);os.chmod(old_drop,0o644)
                atomic_copy(old_drop,drop);staged_drop=True
            else:
                shutil.copy2(drop,old_drop)
                drop.unlink();removed_drop=True
            runner(["grub-mkconfig","-o",str(temp)])
            runner(["grub-script-check",str(temp)])
            guard_generated(old,temp.read_text(),mode=="apply")
            if digest(cfg)!=old_hash or digest(defaults)!=defaults_hash:
                raise ValueError("GRUB configuration changed during generation; aborting.")
            os.chmod(temp,cfg.stat().st_mode & 0o777)
            # Persist active state before commit; remove on rollback.
            if mode=="apply":
                marker=backup/"record.json"
                marker.write_text(json.dumps({"backup":str(backup),"assets":assets},indent=2))
                os.chmod(marker,0o600);atomic_copy(marker,active)
            try:
                os.replace(temp,cfg)
            except BaseException:
                if mode=="apply" and active.exists():active.unlink()
                raise
        except BaseException:
            if staged_drop and drop.exists():drop.unlink()
            if staged_theme and theme.exists():shutil.rmtree(theme)
            if removed_drop:atomic_copy(old_drop,drop)
            raise
        finally:
            if temp.exists():temp.unlink()
            tmpnew=Path(str(temp)+".new")
            if tmpnew.exists():tmpnew.unlink()
        if mode=="restore":
            # No stale grub.cfg restoration: regenerate using current kernel/menu.
            # Assets are no longer referenced; keep backup for manual recovery.
            active.unlink();shutil.rmtree(theme)
        print(f"GRUB {mode} complete. Backup: {backup}")

def mounted_boot_check(fstab=Path("/etc/fstab"), runner=subprocess.run):
    # If fstab declares a separate /boot or /boot/grub, ensure it really is
    # mounted at that path, not an empty/stale directory on the root filesystem.
    regular(fstab)
    declared=set()
    for line in fstab.read_text().splitlines():
        line=line.split("#",1)[0].strip()
        fields=line.split()
        if len(fields)>1 and fields[1] in ("/boot","/boot/grub"):
            if fields[1] in declared:raise ValueError("Ambiguous separate boot mount in fstab.")
            declared.add(fields[1])
    for mount in declared:
        p=runner(["findmnt","--mountpoint",mount,"--noheadings","--output","TARGET"],capture_output=True,text=True,env={**os.environ,"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LC_ALL":"C"})
        if p.returncode or p.stdout.strip()!=mount:
            raise ValueError(f"Separate boot mount {mount} is not mounted exactly as declared.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("apply","restore"))
    a=p.parse_args()
    if os.geteuid()!=0:raise SystemExit("Run explicitly with sudo from a verified NoxArk checkout.")
    if not os.isatty(0) or not os.isatty(1):raise SystemExit("Use a local interactive terminal.")
    if os.environ.get("SSH_CONNECTION"):raise SystemExit("Do not modify boot configuration over SSH.")
    for cmd in ("grub-mkconfig","grub-script-check","findmnt"):
        if not shutil.which(cmd,path="/usr/sbin:/usr/bin:/sbin:/bin"):raise SystemExit(f"Missing {cmd}; no changes made.")
    # Ensure drop-in mechanism exists on this particular GRUB package.
    mkconfig=Path(shutil.which("grub-mkconfig",path="/usr/sbin:/usr/bin:/sbin:/bin"))
    if "/default/grub.d" not in mkconfig.read_text():raise SystemExit("Installed grub-mkconfig does not expose expected drop-in support.")
    if input(f"{a.mode.title()} NoxArk GRUB appearance? Ensure independent recovery media/backup first. [y/N] ").lower()!="y":raise SystemExit("Cancelled.")
    try:
        mounted_boot_check()
        perform(Path("/"),a.mode)
    except (ValueError,OSError,subprocess.CalledProcessError) as e:raise SystemExit(f"Stopped safely: {e}")
