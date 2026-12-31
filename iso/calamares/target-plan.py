#!/usr/bin/env python3
"""Review the independent install-target package plan; deliberately cannot build or install."""
import argparse
import importlib.util
import json
from pathlib import Path
import tarfile

ISO=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("alpha",ISO/"alpha.py")
alpha=importlib.util.module_from_spec(spec)
spec.loader.exec_module(alpha)

def metadata(db,wanted):
    result={}
    with tarfile.open(db,"r:*") as t:
        for m in t:
            if not m.isfile() or not m.name.endswith("/desc") or m.size>1024*1024:continue
            fields=t.extractfile(m).read().decode().splitlines()
            if "%NAME%" not in fields:continue
            name=fields[fields.index("%NAME%")+1]
            if name in wanted:
                if name in result:raise ValueError("Duplicate package metadata: "+name)
                result[name]={key:fields[fields.index("%"+key.upper()+"%")+1] for key in ("version","filename","sha256sum")}
    return result

def plan(core_db,extra_db):
    alpha.verify_source()
    root=ISO/"calamares"
    desktop=set(alpha.list_packages(alpha.RELEASE/"packages/desktop.candidates"))
    base=set(alpha.list_packages(root/"target-base-packages.txt.candidate"))
    excluded=set(alpha.list_packages(root/"target-excluded-desktop.txt.candidate"))
    wanted=(desktop-excluded)|base
    forbidden={"mkinitcpio-archiso","mkinitcpio-nfs-utils","calamares","archinstall","cloud-init","openssh","obsidian","mullvad-vpn","virtualbox","vmware-workstation","grub"}
    if wanted & forbidden:raise ValueError("Unexpected Live/installer/deferred package: "+str(wanted & forbidden))
    core=metadata(core_db,wanted)
    extra=metadata(extra_db,wanted)
    if set(core)&set(extra):raise ValueError("Ambiguous package repository")
    if wanted != set(core)|set(extra):raise ValueError("Package missing from supplied archive indexes: "+str(wanted-set(core)-set(extra)))
    packages=[dict(package=name,repo="core" if name in core else "extra",**(core.get(name) or extra[name])) for name in sorted(wanted)]
    return {
     "desktop":alpha.BASE_VERSION,"iso":alpha.ALPHA,"snapshot":alpha.SNAPSHOT,
     "input_archive_indexes":{"core_sha256":alpha.sha(core_db),"extra_sha256":alpha.sha(extra_db)},
     "purpose":"read-only candidate explicit package list; supplied indexes are review evidence, not executable trust",
     "packages":packages,
     "deferred":sorted(excluded),
     "target_policy":{"separate_root_required":True,"clone_live_root":False,"live_account":False,
        "autologin":False,"new_user_created_by_qualified_installer":True,"installer_enabled":False,
        "uefi_systemd_boot_first":True,"btrfs_luks_grub_separate_gates":True},
     "blocking_gates":["verified upstream signed Calamares release","signed Arch package and exact dependencies",
        "independent target rootfs built from signed official packages","qualified systemd-boot/kernel-install/initramfs",
        "blank disposable UEFI VM installation/cancel/reboot/recovery"]
    }

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-db",type=Path,required=True)
    parser.add_argument("--extra-db",type=Path,required=True)
    args=parser.parse_args()
    try:print(json.dumps(plan(args.core_db,args.extra_db),indent=2))
    except (OSError,ValueError,KeyError,IndexError,tarfile.TarError) as exc:parser.exit(2,f"Stopped safely: {exc}\n")
