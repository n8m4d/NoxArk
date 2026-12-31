#!/usr/bin/env python3
"""Create the first isolated NoxArk Archiso Alpha profile; never write a disk."""
import argparse
import datetime
import hashlib
import json
import os
import pwd
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

RELEASE=Path(__file__).resolve().parents[1]
ISO=RELEASE/"iso"
RELENG=Path("/usr/share/archiso/configs/releng")
ARCHISO_VERSION="92-1"
MIN_FREE=40*1024**3
BASE_VERSION="0.9.9-preview.14"
ALPHA="1.0.0-alpha.5"
SNAPSHOT="2026-12-29"
PATH="/usr/sbin:/usr/bin:/sbin:/bin"
_TERM=os.environ.get("TERM","dumb")
ENV={"PATH":PATH,"LC_ALL":"C","TZ":"UTC","TERM":_TERM if re.fullmatch(r"[A-Za-z0-9_.+-]{1,32}",_TERM) else "dumb"}

def fail(msg):raise ValueError(msg)
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def verify_source():
    if (RELEASE/"VERSION").read_text().strip()!=BASE_VERSION or (ISO/"VERSION").read_text().strip()!=ALPHA:
        fail("Desktop/ISO version mismatch; use the reviewed p14 release.")
    mapping={}
    for line in (RELEASE/"SHA256SUMS").read_text().splitlines():
        m=re.fullmatch(r"([a-f0-9]{64})  ([^\r\n]+)",line)
        if not m:fail("Invalid release checksum manifest.")
        name=m[2];p=Path(name)
        if p.is_absolute() or ".." in p.parts or name in mapping:fail("Unexpected release manifest path.")
        f=RELEASE/p
        if not f.is_file() or f.is_symlink() or f.resolve()!=f.absolute() or sha(f)!=m[1]:fail(f"Release integrity failed: {name}")
        mapping[name]=m[1]
    for mandatory in (
        "VERSION","LICENSE","packages/desktop.candidates","packages/darkarc.tsv","config/nx-ui","config/nx-media","config/hypr/hyprland.lua","assets/NoxArk.png",
        "iso/VERSION","iso/alpha.py","iso/live/base-packages.txt","iso/live/excluded-desktop.txt","iso/live/live-start.sh","iso/live/profile-login.sh","iso/live/welcome-content.py","iso/live/wifi.py",
        "iso/live/installer-status.sh","iso/live/installer-status.desktop","iso/calamares/qualification.json","iso/calamares/verify-release.py",
        "iso/calamares/settings.conf.candidate","iso/calamares/partition.conf.candidate","iso/calamares/unpackfs.conf.candidate",
        "iso/calamares/bootloader.conf.systemd-boot.candidate","iso/calamares/bootloader.conf.grub.candidate","iso/calamares/users.conf.candidate",
        "iso/calamares/services-systemd.conf.candidate","iso/calamares/branding.desc.candidate",
    ):
        if mandatory not in mapping:fail(f"Missing trusted source path: {mandatory}")
    return mapping

def list_packages(path):
    result=[]
    for line in path.read_text().splitlines():
        line=line.partition("#")[0].strip()
        if not line:continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9+._-]*",line):fail(f"Invalid package name: {line}")
        result.append(line)
    return result
def packages():
    excluded=set(list_packages(ISO/"live/excluded-desktop.txt"))
    names=set(list_packages(RELEASE/"packages/desktop.candidates"))-excluded
    names.update(list_packages(ISO/"live/base-packages.txt"))
    # This alpha includes no optional audit suite, VM hypervisor, or installer.
    blocked={"obsidian","mullvad-vpn","calamares","nmap","tcpdump","archinstall","cloud-init","openssh","virtualbox","vmware-workstation","grub"}
    if names&blocked:fail("Live package policy violation: "+str(names&blocked))
    return sorted(names)
def snapshot_info(day):
    date=datetime.date.fromisoformat(day)
    if date.isoformat()!=day or date>datetime.date.today():fail("Expected completed archive snapshot YYYY-MM-DD.")
    epoch=int(datetime.datetime.combine(date,datetime.time(),datetime.timezone.utc).timestamp())
    return f"https://archive.archlinux.org/repos/{date.strftime('%Y/%m/%d')}",epoch
def newdir(path):
    if path.is_symlink() or path.exists():fail(f"Output must be a new directory: {path}")
    parent=path.parent.resolve(strict=True)
    if not parent.is_dir():fail("Output parent missing.")
    if path.absolute().parent!=parent:fail("Output parent has a symlink or ambiguous path.")
    path.mkdir(mode=0o700)
def put(path,data,mode=0o644):
    for parent in path.parents:
        if parent.is_symlink():fail("Refusing output with symlink parent: "+str(parent))
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_symlink():path.unlink()
    path.write_text(data)
    path.chmod(mode)
def delete(path):
    if path.is_symlink() or path.is_file():path.unlink()
    elif path.is_dir():shutil.rmtree(path)
def safe_copy(src,dst):
    if src.is_symlink() or not src.is_file():fail("Unexpected release asset.")
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)

def prepare(releng,out,snapshot,mapping=None):
    mapping=verify_source() if mapping is None else mapping
    repo,epoch=snapshot_info(snapshot)
    if not releng.is_dir() or releng.is_symlink() or releng.resolve()!=releng.absolute():fail("Expected a real Archiso releng directory.")
    for path in ("profiledef.sh","packages.x86_64","pacman.conf","airootfs/etc/passwd","airootfs/etc/shadow","efiboot/loader/entries/01-archiso-linux.conf"):
        if not (releng/path).is_file() or (releng/path).is_symlink():fail("Unsupported Archiso releng structure, expected version "+ARCHISO_VERSION)
    # Releng contains known unit/file symlinks, never directory symlinks. In
    # particular copied writable parents must be real directories.
    for subtree in ("airootfs","efiboot"):
        top=releng/subtree
        if top.is_symlink() or not top.is_dir():fail("Unexpected releng subtree.")
        for parent,dirs,files in os.walk(top,followlinks=False):
            if any((Path(parent)/name).is_symlink() for name in dirs):
                fail("Releng directory symlink refused.")
            for name in files:
                item=Path(parent)/name
                if item.is_symlink():
                    relative=str(item.relative_to(releng))
                    if relative not in {"airootfs/etc/localtime","airootfs/etc/resolv.conf","airootfs/etc/systemd/system-generators/systemd-gpt-auto-generator"} and not relative.startswith("airootfs/etc/systemd/system/"):
                        fail("Unexpected releng file symlink: "+relative)
                elif not item.is_file():fail("Releng special file refused.")
    # Do not execute or source upstream files. Copy only known profile components.
    newdir(out)
    for path in ("airootfs","efiboot"):
        shutil.copytree(releng/path,out/path,symlinks=True)
    # Rebuild explicit profile rather than retain shell from source.
    put(out/"profiledef.sh",f'''#!/usr/bin/env bash
iso_name="noxark-alpha"
iso_label="NOXARK_A5"
iso_publisher="NoxArk project"
iso_application="NoxArk 1.0 Alpha.5 Live Preview"
iso_version="{ALPHA}"
install_dir="noxark"
bootmodes=('uefi.systemd-boot')
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
airootfs_image_tool_options=('-comp' 'xz' '-b' '1M' '-Xdict-size' '1M')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/etc/gshadow"]="0:0:400"
  ["/root"]="0:0:750"
  ["/usr/local/bin/noxark-live"]="0:0:755"
  ["/usr/local/bin/noxark-install-alpha-status"]="0:0:755"
)
''')
    put(out/"packages.x86_64","\n".join(packages())+"\n")
    put(out/"pacman.conf",f'''[options]
Architecture = x86_64
SigLevel = Required DatabaseOptional
LocalFileSigLevel = Required
RemoteFileSigLevel = Required
ParallelDownloads = 2
DisableDownloadTimeout
[core]
Server = {repo}/$repo/os/$arch
[extra]
Server = {repo}/$repo/os/$arch
''')
    a=out/"airootfs"
    # Drop all inherited enabled-unit links. Re-enable only the explicitly audited set.
    system=a/"etc/systemd/system"
    for directory in system.glob("*.wants"):delete(directory)
    for directory in system.glob("*.requires"):delete(directory)
    for path in system.glob("dbus-org.*.service"):delete(path)
    for name in ("sshd.service","cloud-init.service","cloud-init-local.service","cloud-init-network.service","cloud-init-main.service","cloud-config.service","cloud-final.service","iwd.service","systemd-networkd.service","systemd-networkd.socket","udisks2.service","archinstall.service"):
        target=system/name;delete(target);target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to("/dev/null")
    # Additional releng units are unused; no root network script or mirror selection.
    for name in ("choose-mirror.service","livecd-talk.service"):
        delete(system/name)
    for overrides in system.glob("getty@*.service.d"):delete(overrides)
    for overrides in system.glob("serial-getty@*.service.d"):delete(overrides)
    delete(a/"etc/ssh");delete(a/"root");(a/"root").mkdir(mode=0o750)
    delete(a/"etc/systemd/network")
    # Custom releng hooks are not copied into the ISO's future installed system.
    # The live uses pinned build URLs; remove auto mirror mutation.
    delete(a/"etc/pacman.d/hooks/uncomment-mirrors.hook")
    # Clear inherited rescue SSH config and server tools; live does not expose a shell remotely.
    for unit in ("NetworkManager.service","systemd-resolved.service"):
        d=system/"multi-user.target.wants";d.mkdir(parents=True,exist_ok=True);(d/unit).symlink_to("/usr/lib/systemd/system/"+unit)
    # Reproduce the signed vendor BlueZ service's [Install] links. The stock
    # hardware-triggered bluetooth.target starts it; the D-Bus alias permits
    # activation on demand. No global policy, root password or radio unblock.
    bt=system/"bluetooth.target.wants";bt.mkdir(parents=True,exist_ok=True)
    (bt/"bluetooth.service").symlink_to("/usr/lib/systemd/system/bluetooth.service")
    (system/"dbus-org.bluez.service").symlink_to("/usr/lib/systemd/system/bluetooth.service")
    # Only local tty1 automatic login; no root autologin, no live password, no wheel membership.
    put(a/"etc/passwd","root:x:0:0:root:/root:/usr/bin/bash\nnoxark-live:x:1000:1000:NoxArk Live:/home/noxark-live:/usr/bin/bash\n")
    put(a/"etc/shadow","root:!:1::::::\nnoxark-live:!:1::::::\n",0o400)
    # Explicit private live group; do not rely on package-created users GID.
    put(a/"etc/group","root:x:0:root\nnoxark-live:x:1000:\n")
    put(a/"etc/gshadow","root:!::root\nnoxark-live:!::\n",0o400)
    put(a/"etc/systemd/system/getty@tty1.service.d/autologin.conf","[Service]\nExecStart=\nExecStart=-/usr/bin/agetty --noreset --noclear --autologin noxark-live - \u0024{TERM}\n")
    put(a/"etc/tmpfiles.d/noxark-live.conf","d /home/noxark-live 0700 noxark-live noxark-live -\n")
    put(a/"etc/hostname","noxark-live\n")
    put(a/"etc/vconsole.conf","KEYMAP=us\n")
    put(a/"etc/locale.conf","LANG=en_US.UTF-8\n")
    put(a/"etc/motd","NoxArk Alpha.5 live preview. No installation or disk changes. No root login. Changes are ephemeral.\n")
    put(a/"etc/NetworkManager/conf.d/10-noxark-live.conf","[main]\ndns=systemd-resolved\n")
    put(a/"etc/profile.d/noxark-live.sh",(ISO/"live/profile-login.sh").read_text())
    put(a/"usr/local/bin/noxark-live",(ISO/"live/live-start.sh").read_text(),0o755)
    put(a/"usr/local/bin/noxark-install-alpha-status",(ISO/"live/installer-status.sh").read_text(),0o755)
    # Branded display name in menu/session without altering Arch package identity.
    put(a/"etc/os-release",'NAME="NoxArk"\nPRETTY_NAME="NoxArk 1.0 Alpha.5 (Live)"\nID=arch\nVARIANT="NoxArk Live Alpha"\nVARIANT_ID=noxark-live\n')
    entries=out/"efiboot/loader/entries"
    for entry in entries.iterdir():
        if entry.name!="01-archiso-linux.conf":delete(entry)
    line=(entries/"01-archiso-linux.conf").read_text()
    if not re.search(r"(?m)^title\s+Arch Linux",line):fail("Unexpected releng boot entry.")
    if len(re.findall(r"(?m)^options[ \t]+",line))!=1 or "cow_spacesize=" in line:
        fail("Unexpected releng boot options.")
    line=re.sub(r"(?m)^(options[ \t]+[^\n]+)$",r"\1 cow_spacesize=2G",line)
    put(entries/"01-archiso-linux.conf",re.sub(r"(?m)^title\s+[^\n]+","title    NoxArk Alpha.5 Live (UEFI)",line))
    # UEFI-only image: do not execute the inherited legacy BIOS memdisk hook
    # (Alpha.4 reported memdiskfind missing although the boot succeeded).
    hooks=a/"etc/mkinitcpio.conf.d/archiso.conf"
    text=hooks.read_text()
    if len(re.findall(r"(?m)^HOOKS=\([^\n]*\bmemdisk\b[^\n]*\)$",text))!=1:
        fail("Unexpected Archiso 92 initramfs hook configuration.")
    put(hooks,re.sub(r"(?m)^(HOOKS=\([^\n]*)\bmemdisk[ \t]+",r"\1",text))
    put(out/"efiboot/loader/loader.conf","timeout 10\ndefault 01-archiso-linux.conf\neditor no\n")
    # The live profile is a verified subset of the desktop; no network Git plugins,
    # checkout references, privileged controller, private records or credentials.
    profile=a/"usr/share/noxark-live/profile"
    for name in sorted(mapping):
        if name.startswith(("assets/","config/")) or name in ("VERSION","LICENSE"):
            safe_copy(RELEASE/name,profile/name)
    safe_copy(RELEASE/"packages/darkarc.tsv",profile/"config/toolkit.tsv")
    # Hide unavailable proprietary apps, optional VM and privileged operations.
    for desktop in (profile/"config/share/applications").glob("*.desktop"):
        if any(word in desktop.name for word in ("obsidian","virtual","maintenance","firewall","toolkit","snapshot")):
            desktop.unlink()
    safe_copy(ISO/"live/installer-status.desktop",profile/"config/share/applications/noxark-install-alpha-status.desktop")
    put(profile/"config/yazi/keymap.toml","# Network-fetched optional plugins omitted in live preview.\n")
    # Do not attempt hyprlock password login for the intentionally locked live account.
    hypr=profile/"config/hypr/hyprland.lua"
    text=hypr.read_text().replace('M="maintenance",L="lock",','')
    if 'M="maintenance"' in text or 'L="lock"' in text:fail("Live key binding transformation failed.")
    put(hypr,text)
    # Disable GUI entrypoints to mutating/dependency-dependent options in the live
    # profile: this is a preview, not the installed desktop. Keep all source intact.
    ui=profile/"config/nx-ui"
    s=ui.read_text()
    marker='case "$1" in'
    if marker not in s:fail("Unexpected desktop dispatcher.")
    s=s.replace(marker,marker+'''
 network|wifi) exec python3 -B "$c/live-wifi.py" ;;
 bluetooth)
  if ! systemctl is-active --quiet bluetooth.service; then
   # Official D-Bus activation can start BlueZ on a hotplugged adapter.
   bluetoothctl --timeout 5 show >/dev/null 2>&1 || :
  fi
  if ! systemctl is-active --quiet bluetooth.service; then
   notify-send 'Bluetooth' 'No active BlueZ service or Bluetooth adapter detected.' || :
   exit 1
  fi
  exec blueman-manager ;;

 alpha-status|maintenance|maintenance-update|maintenance-health|maintenance-logs|firewall|snapshots|toolkits|toolkit|toolkit-plan|toolkit-install|virtualization|virtualbox|virt-install|virt-plan|vpn|obsidian|lock)
  exec /usr/local/bin/noxark-install-alpha-status ;;
''',1)
    put(ui,s,0o755)
    # Private connections are allowed to a local live user; never grant system profile or root privileges.
    safe_copy(ISO/"live/wifi.py",profile/"config/live-wifi.py")
    put(profile/"config/share/applications/noxark-network.desktop",
        "[Desktop Entry]\nType=Application\nName=NoxArk Live Wi-Fi\nExec=nx-ui network\nTryExec=nmcli\nIcon=preferences-system-network\nTerminal=false\nCategories=Network;\n")
    # The maintenance indicator refers to an installed-only feature.
    bar=profile/"config/waybar/config.jsonc"
    bar_text=bar.read_text().replace('    "custom/maintenance",\n',"")
    put(bar,bar_text)
    # Adapt the welcome guide only inside the live image; do not alter the installed desktop.
    welcome=profile/"config/welcome.py"
    welcome_text=welcome.read_text()
    start=welcome_text.index("SECTIONS = [")
    end=welcome_text.index("def make_label(")
    welcome_text=welcome_text[:start]+(ISO/"live/welcome-content.py").read_text()+"\n"+welcome_text[end:]
    welcome_text=welcome_text.replace('version=(CFG.parent/"VERSION").read_text().strip()',f'version="{ALPHA} LIVE"')
    welcome_text=welcome_text.replace("Your cybersecurity workstation","Temporary Live preview").replace("Tu estación de ciberseguridad","Vista previa Live temporal")
    put(welcome,welcome_text)
    # No user home from the builder. Root-owned immutable profile plus own checksums.
    files=sorted(p for p in profile.rglob("*") if p.is_file() and not p.is_symlink())
    put(profile/"PROFILE.sha256","".join(f"{sha(p)}  {p.relative_to(profile)}\n" for p in files))
    put(out/"SOURCE.json",json.dumps({"desktop":BASE_VERSION,"iso":ALPHA,"archiso":ARCHISO_VERSION,"snapshot":snapshot,"source_date_epoch":epoch,"desktop_release_manifest_sha256":sha(RELEASE/"SHA256SUMS"),"packages":packages(),"enabled_installer":False},indent=2)+"\n")
    print(f"Prepared experimental live profile: {out}")

def command(args,check=True,env=None):return subprocess.run(args,capture_output=True,text=True,env=ENV if env is None else env,check=check)

ROOTLESS_NAMESPACE=["/usr/bin/unshare","--map-auto","--map-root-user","--mount","--propagation","private","--fork","--"]
ROOT_NAMESPACE=["/usr/bin/unshare","--mount","--propagation","private","--fork","--"]
LOCAL_FS={"ext4","btrfs","xfs","f2fs"}
SAFE_WORKSPACE=re.compile(r"^/[A-Za-z0-9_./+-]+$")
MODES={"vm","native","native-root"}

def path_under(path,parent):
    return path==parent or parent in path.parents
def workspace_mounts(workspace,mountinfo):
    found=[]
    for line in mountinfo.splitlines():
        fields=line.split()
        if len(fields)<6:continue
        value=re.sub(r"\\([0-7]{3})",lambda m:chr(int(m[1],8)),fields[4])
        target=Path(value)
        if path_under(target,workspace):found.append(target)
    return found

def invoking_user(mode,euid=None,environ=None):
    if euid is None:euid=os.geteuid()
    env=os.environ if environ is None else environ
    if mode=="native":
        if euid==0:fail("Rootless native build must run as your normal user, without sudo.")
        return pwd.getpwuid(euid)
    if mode=="native-root":
        if euid!=0:fail("Native root fallback requires explicit sudo by the local user.")
        uid=env.get("SUDO_UID","")
        if not re.fullmatch(r"[1-9][0-9]*",uid):fail("Native root fallback requires an ordinary sudo caller.")
        return pwd.getpwuid(int(uid))
    if euid!=0:fail("VM mode requires explicit root inside a disposable Arch VM.")
    return None

def workspace_check(workspace,mode,user,mountinfo=None):
    if not workspace.is_absolute() or not SAFE_WORKSPACE.fullmatch(str(workspace)) or any(x in (".","..") for x in workspace.parts):
        fail("Use an absolute workspace path with no spaces, shell/pacman config characters, or traversal.")
    if workspace.exists() or workspace.is_symlink():fail("Build workspace must be a new directory; no automatic cleanup or resume.")
    parent=workspace.parent
    if parent.resolve(strict=True)!=parent or not parent.is_dir():
        fail("Workspace parent must be an existing, real local directory, without symlink components.")
    if path_under(workspace,RELEASE) or path_under(RELEASE,workspace):
        fail("Keep the build workspace separate from the source checkout (for example a sibling under your home).")
    if mode=="native":
        home=Path(user.pw_dir)
        if not home.is_absolute() or home.resolve(strict=True)!=home or not path_under(workspace,home) or workspace==home:
            fail("Native build workspace must be a new directory under the local caller's real home.")
        st=parent.stat()
        if st.st_uid!=user.pw_uid or st.st_mode&0o022:
            fail("Native workspace parent must be owned by the caller and not group/world writable.")
    elif mode=="native-root":
        if parent!=Path("/var/tmp") or not re.fullmatch(r"noxark-alpha-native-root(?:-[A-Za-z0-9_-]+)?",workspace.name):
            fail("Native root fallback requires a new direct /var/tmp/noxark-alpha-native-root directory (optional safe suffix).")
        st=parent.stat()
        if st.st_uid!=0 or not st.st_mode&stat.S_ISVTX:
            fail("Root fallback needs a root-owned sticky /var/tmp; refusing user-controlled build parents.")
    elif mode=="vm":
        st=parent.stat()
        if st.st_uid!=0 or ((st.st_mode&0o022) and not (st.st_mode&stat.S_ISVTX)):
            fail("Root VM builds require a root-owned parent (for example /var/tmp), not an ordinary user-writable directory.")
    if mountinfo is None:mountinfo=Path("/proc/self/mountinfo").read_text()
    stale=workspace_mounts(workspace,mountinfo)
    if stale:fail("A stale mount exists within the proposed workspace; review mounts manually, do not unmount blindly.")
    if shutil.disk_usage(parent).free<MIN_FREE:fail("At least 40 GiB free required on the workspace filesystem.")

def mapping_is_full(text,caller_id):
    """Check real namespace maps, not just /etc/subuid existence."""
    ranges=[]
    for line in text.splitlines():
        columns=line.split()
        if len(columns)!=3 or not all(v.isdigit() for v in columns):return False
        inner,outer,count=map(int,columns)
        if count<1 or outer==0:return False
        ranges.append((inner,outer,count))
    if not any(i==0 and o==caller_id and n>=1 for i,o,n in ranges):return False
    end=0
    for inner,outer,count in sorted(ranges):
        if inner!=end:return False
        end=inner+count
    return end>=65536

def namespace_probe(mode,user):
    if mode=="native":
        for name in ("newuidmap","newgidmap"):
            if not shutil.which(name,path=PATH):fail(f"Rootless subordinate mapping helper missing: {name}. Review official Arch setup; no host changes made.")
        for kind,caller_id in (("uid",user.pw_uid),("gid",user.pw_gid)):
            result=command(ROOTLESS_NAMESPACE+["/usr/bin/cat",f"/proc/self/{kind}_map"],False)
            if result.returncode or not mapping_is_full(result.stdout,caller_id):
                fail(f"Rootless Archiso needs full subordinate {kind.upper()} mapping (0–65535), not a single-ID namespace. Do not change mappings blindly; see README.")
        ns=ROOTLESS_NAMESPACE
    else:
        cap=re.search(r"(?m)^CapEff:\s*([a-fA-F0-9]+)",Path("/proc/self/status").read_text())
        if not cap or not (int(cap[1],16)&(1<<21)):fail("CAP_SYS_ADMIN missing; cannot isolate a root ISO build.")
        ns=ROOT_NAMESPACE
    result=command(ns+["/usr/bin/findmnt","--noheadings","--output","PROPAGATION","/"],False)
    if result.returncode or result.stdout.strip()!="private":
        fail("Private mount namespace unavailable; refusing ISO build.")

def archive_preflight(repo):
    # A transient DNS or transport failure must not silently abort the build.
    # Retry only transient conditions against the SAME pinned HTTPS archive.
    # Disable curlrc so local options cannot weaken TLS or change the request.
    transient={6,7,28,52,55,56}
    transient_http={408,429,500,502,503,504}
    for name in ("core","extra"):
        url=f"{repo}/{name}/os/x86_64/{name}.db"
        for attempt in range(1,4):
            print(f"Archive preflight: {name} (attempt {attempt}/3)",flush=True)
            result=command(["curl","--disable","--fail","--location","--proto","=https","--proto-redir","=https",
                "--silent","--show-error","--head","--connect-timeout","15","--max-time","60",
                "--output","/dev/null","--write-out","%{http_code}",url],False)
            raw=result.stdout.strip()
            code=int(raw) if re.fullmatch(r"[0-9]{3}",raw) else 0
            if result.returncode==0 and 200<=code<300:
                print(f"Archive preflight: {name} reachable (HTTP {code}).",flush=True)
                break
            rc=result.returncode
            detail=" ".join("".join(c if c.isprintable() else " " for c in result.stderr).split())[:500]
            message=f"{url}: curl {rc}, HTTP {code:03d}"
            if detail:message+=f" ({detail})"
            retryable=rc in transient or (rc==22 and code in transient_http)
            if retryable and attempt<3:
                delay=(2,5)[attempt-1]
                print(f"{message}; retrying in {delay}s.",file=sys.stderr,flush=True)
                time.sleep(delay)
                continue
            if rc==6:
                guidance="DNS could not resolve the archive host. Check your connection: getent ahosts archive.archlinux.org; resolvectl status. Reconnect if necessary, then repeat preflight."
            elif rc in (35,51,58,60,77,82,83,90,91):
                guidance="TLS/certificate check failed. Check system time and trusted CA configuration; do not disable TLS verification."
            elif retryable:
                guidance="Archive connection temporarily unavailable. Check your connection and retry later."
            else:
                guidance="The pinned archive did not return a successful HTTPS response. Check the reported status before retrying."
            fail(f"{message}. {guidance} No workspace created; existing cache and host network settings unchanged.")

def package_integrity(name):
    result=command(["pacman","-Qkk",name],False)
    if result.returncode or not re.search(rf"(?m){re.escape(name)}: \d+ total files, 0 altered files\s*$",result.stdout):
        fail(f"Installed official {name} file integrity check failed.")

# Only ordinary-user cache reuse is supported; never ingest user files as a root builder.
PACKAGE_CACHE_NAME=re.compile(r"[A-Za-z0-9@._+:-]+-(?:any|x86_64)\.pkg\.tar\.(?:zst|xz|gz|bz2|lrz|lzo|Z)(?:\.sig)?")
def cache_source(previous,workspace,mode,user,snapshot):
    if mode!="native":fail("Cache reuse is limited to ordinary-user native builds; never mix privilege modes.")
    if (not previous.is_absolute() or previous.resolve(strict=True)!=previous or
        not SAFE_WORKSPACE.fullmatch(str(previous)) or not path_under(previous,Path(user.pw_dir)) or
        previous==Path(user.pw_dir) or path_under(previous,RELEASE) or path_under(RELEASE,previous) or
        path_under(workspace,previous) or path_under(previous,workspace)):
        fail("Select the previous native build directory under your home, separate from source and new workspace.")
    if workspace_mounts(previous,Path("/proc/self/mountinfo").read_text()):fail("Previous workspace has visible mounts; no automatic cleanup or unmount.")
    for path in (previous,previous/"profile",previous/"cache"):
        st=path.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=user.pw_uid or st.st_mode&0o022:
            fail("Previous build/cache must be real caller-owned directories, not writable by others.")
    records={}
    for name in ("build-command.json","build-result.json","profile/SOURCE.json"):
        path=previous/name
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=user.pw_uid or st.st_nlink!=1 or st.st_size>1024*1024 or st.st_mode&0o022:
                fail("Unexpected previous build record.")
            records[name]=json.load(f)
    cmd,result,source=(records[n] for n in ("build-command.json","build-result.json","profile/SOURCE.json"))
    epoch=snapshot_info(snapshot)[1]
    # A later live launcher revision may reuse signed package files from Alpha.1.
    # The previous image/root/profile is never copied or trusted as a target.
    rc=result.get("returncode")
    valid_result=type(rc) is int and ((rc!=0 and result.get("iso_built") is False) or (rc==0 and result.get("iso_built") is True))
    if (cmd.get("build_mode")!=mode or cmd.get("cache_dir")!=str(previous/"cache") or cmd.get("SOURCE_DATE_EPOCH")!=epoch or
        source.get("snapshot")!=snapshot or source.get("archiso")!=ARCHISO_VERSION or source.get("iso") not in {"1.0.0-alpha.1","1.0.0-alpha.2","1.0.0-alpha.3","1.0.0-alpha.4",ALPHA} or not valid_result):
        fail("Previous workspace must record a completed or failed native build of a supported Alpha revision, same pinned snapshot and Archiso version.")
    return previous/"cache"

def reuse_cache(previous,workspace,mode,user,snapshot,copy=False):
    cache=cache_source(previous,workspace,mode,user,snapshot)
    selected=[]
    # Never use links, partial downloads, special files, DBs, keyrings or previous root.
    # Read via an open directory descriptor and no-follow file descriptors.
    fd=os.open(cache,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for name in sorted(os.listdir(fd)):
            if not PACKAGE_CACHE_NAME.fullmatch(name):continue
            st=os.stat(name,dir_fd=fd,follow_symlinks=False)
            if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=user.pw_uid or st.st_mode&0o022 or st.st_size==0):continue
            selected.append((name,st))
        # Keep space for the complete new build plus copied cache; prior workspace remains untouched.
        if shutil.disk_usage(workspace.parent).free<MIN_FREE+sum(st.st_size for _,st in selected):
            fail("Insufficient space for a new build and copied package cache (40 GiB plus selected cache bytes).")
        if copy:
            for name,original in selected:
                src=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
                with os.fdopen(src,"rb") as inp:
                    st=os.fstat(inp.fileno())
                    if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)!=(original.st_dev,original.st_ino,original.st_size,original.st_mtime_ns,original.st_ctime_ns):
                        fail("Previous cache changed during copy. Retain both workspaces; do not run concurrent builds.")
                    with (workspace/"cache"/name).open("xb") as out:
                        os.fchmod(out.fileno(),0o600)
                        shutil.copyfileobj(inp,out,1024*1024)
                    after=os.fstat(inp.fileno())
                    if (after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=(st.st_size,st.st_mtime_ns,st.st_ctime_ns):
                        fail("Previous cached package changed during copy.")
    finally:os.close(fd)
    print(f"Cache {'copied' if copy else 'eligible'}: {len(selected)} files, {sum(st.st_size for _,st in selected)} bytes. Pacman will verify packages against the pinned repositories.")
    return len(selected)

def preflight(workspace,mode="vm",snapshot=SNAPSHOT,previous=None):
    if mode not in MODES:fail("Unknown build mode.")
    user=invoking_user(mode)
    osinfo=Path("/etc/os-release").read_text()
    if not re.search(r'(?m)^ID=(?:arch|"arch")$',osinfo) or os.uname().machine!="x86_64":fail("Native Arch Linux x86_64 required.")
    for c in ("mkarchiso","pacman","pacstrap","pacman-conf","pacman-key","arch-chroot","curl","sha256sum","findmnt","unshare","gpg","systemd-detect-virt","mksquashfs","mkfs.fat","mcopy","mmd","xorriso"):
        if not shutil.which(c,path=PATH):fail(f"Builder command missing: {c}. Install only reviewed official Arch packages yourself.")
    if mode=="vm":
        if command(["systemd-detect-virt","--vm"],False).returncode!=0:fail("Disposable VM required for VM mode; use explicit native mode if building on a personal Arch system.")
        # Preserve the conservative previous VM loop-device prerequisite.
        if not Path("/dev/loop-control").exists() or not stat.S_ISCHR(Path("/dev/loop-control").stat().st_mode):
            fail("/dev/loop-control unavailable in VM mode.")
    workspace_check(workspace,mode,user)
    if mode.startswith("native"):
        result=command(["findmnt","--json","--target",str(workspace.parent),"--output","TARGET,SOURCE,FSTYPE,OPTIONS"])
        mounts=json.loads(result.stdout).get("filesystems",[])
        if len(mounts)!=1:fail("Ambiguous workspace filesystem.")
        m=mounts[0];opts=set(m.get("options","").split(","))
        if m.get("fstype") not in LOCAL_FS or not m.get("source","").startswith("/dev/") or "rw" not in opts or "noexec" in opts:
            fail("Use a writable, executable local ext4/Btrfs/XFS/F2FS workspace filesystem; no FUSE/network/USB workarounds.")
        # Reject hotplug and removable device workspaces even when mounted below home.
        source=m["source"].split("[",1)[0]
        if not shutil.which("lsblk",path=PATH):fail("lsblk missing; cannot verify local storage.")
        result=command(["lsblk","--json","--inverse","--output","PATH,RM,HOTPLUG,TRAN",source])
        def removable(devices):
            return any(str(d.get("rm")).lower() in ("1","true") or str(d.get("hotplug")).lower() in ("1","true") or d.get("tran") in ("usb","firewire") or removable(d.get("children") or []) for d in devices)
        devices=json.loads(result.stdout).get("blockdevices",[])
        if not devices or removable(devices):fail("Workspace must be on internal local storage, not removable/hotplug drives.")
    if command(["pacman","-Q","archiso"]).stdout.strip()!=f"archiso {ARCHISO_VERSION}":fail(f"Require official archiso {ARCHISO_VERSION}; do not downgrade a running Arch host.")
    package_integrity("archiso")
    package_integrity("archlinux-keyring")
    namespace_probe(mode,user)
    if previous is not None:reuse_cache(previous,workspace,mode,user,snapshot)
    mapping=verify_source()
    repo,epoch=snapshot_info(snapshot);archive_preflight(repo)
    print(f"Preflight OK ({mode}): verified source, Archiso, keyring, private namespace, internal workspace and archive date.")
    return mapping,repo,epoch,user

def isolate_settings(profile,workspace):
    cache=workspace/"cache";keyring=workspace/"keyring"
    cache.mkdir(mode=0o700);keyring.mkdir(mode=0o700)
    conf=profile/"pacman.conf"
    text=conf.read_text()
    text=text.replace("[options]\n",f"[options]\nCacheDir = {cache}\nGPGDir = {keyring}\n",1)
    put(conf,text)
    # Archiso 92 copies profile CacheDir only when nondefault and different
    # from the host CacheDir. Verify this before any packages are acquired.
    actual=command(["pacman-conf","--config",str(conf),"CacheDir"]).stdout.strip().rstrip("/")
    host={line.rstrip("/") for line in command(["pacman-conf","CacheDir"]).stdout.splitlines()}
    if actual!=str(cache) or actual in host or actual=="/var/cache/pacman/pkg":
        fail("Could not isolate package cache from the host; refusing build.")
    actual_key=command(["pacman-conf","--config",str(conf),"GPGDir"]).stdout.strip().rstrip("/")
    if actual_key!=str(keyring):fail("Could not isolate package verification keyring.")
    return keyring

def run_logged(args,env,cwd,log):
    # Keep a copy while streaming to terminal. Preserve the actual subprocess status.
    with log.open("xb") as handle:
        os.chmod(log,0o600)
        with subprocess.Popen(args,env=env,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as process:
            assert process.stdout is not None
            for block in iter(lambda:process.stdout.read1(65536),b""):
                handle.write(block);handle.flush()
                sys.stdout.buffer.write(block);sys.stdout.buffer.flush()
            status=process.wait()
        os.fsync(handle.fileno())
    return status

def reported_package_failure(log):
    # Archiso 92 may continue after a failed pacstrap; don't accept a misleading
    # success line or an image after a fatal package installation message.
    fatal=re.compile(rb"failed to install packages to new root|failed to commit transaction|failed to synchronize all databases",re.I)
    with log.open("rb") as stream:
        return any(fatal.search(line) for line in stream)

def build(workspace,snapshot,mode,confirmed,previous=None):
    if not confirmed:fail("Explicit build-mode confirmation is required.")
    mapping,repo,epoch,user=preflight(workspace,mode,snapshot,previous)
    workspace_check(workspace,mode,user)
    newdir(workspace)
    profile=workspace/"profile";prepare(RELENG,profile,snapshot,mapping)
    out=workspace/"out";out.mkdir(mode=0o700)
    keyring=isolate_settings(profile,workspace)
    copied=reuse_cache(previous,workspace,mode,user,snapshot,copy=True) if previous is not None else 0
    isolated_home=workspace/"builder-home";isolated_home.mkdir(mode=0o700)
    temp=workspace/"tmp";temp.mkdir(mode=0o700)
    env={**ENV,"HOME":str(isolated_home),"XDG_CACHE_HOME":str(isolated_home/".cache"),"XDG_CONFIG_HOME":str(isolated_home/".config"),"TMPDIR":str(temp),"SOURCE_DATE_EPOCH":str(epoch)}
    # Populate a workspace-only verification keyring from the verified installed
    # Arch public-key package; no host GPGDir, no imported personal key or TrustAll.
    ns=ROOTLESS_NAMESPACE if mode=="native" else ROOT_NAMESPACE
    key_cmd=ns+["/usr/bin/pacman-key","--gpgdir",str(keyring)]
    subprocess.run(key_cmd+["--init"],env=env,cwd=workspace,check=True)
    subprocess.run(key_cmd+["--populate","archlinux"],env=env,cwd=workspace,check=True)
    args=["/usr/bin/mkarchiso","-v","-w",str(workspace/"work"),"-o",str(out),str(profile)]
    # Native rootless: official mkarchiso itself invokes mapped namespaces and
    # pacstrap -N. Root modes: wrap all build mounts in a private namespace.
    actual=args if mode=="native" else ROOT_NAMESPACE+args
    put(workspace/"build-command.json",json.dumps({"argv":actual,"SOURCE_DATE_EPOCH":epoch,"build_mode":mode,"cache_dir":str(workspace/"cache"),"gpg_dir":str(keyring),"reused_cache_files":copied},indent=2)+"\n")
    status=run_logged(actual,env,workspace,workspace/"mkarchiso.log")
    fatal=reported_package_failure(workspace/"mkarchiso.log")
    effective=status or int(fatal)
    put(workspace/"build-result.json",json.dumps({"returncode":effective,"mkarchiso_returncode":status,"package_failure_reported":fatal,"iso_built":False},indent=2)+"\n")
    if fatal:fail("Fatal package acquisition/install error in mkarchiso log; no image accepted. Keep this failed workspace for cache reuse.")
    if status!=0:raise subprocess.CalledProcessError(status,actual)
    stale=workspace_mounts(workspace,Path("/proc/self/mountinfo").read_text())
    if stale:fail("Build left mounts visible outside its namespace; no automatic unmount or cleanup. Review the workspace manually.")
    images=list(out.glob("*.iso"))
    if len(images)!=1 or images[0].is_symlink() or not images[0].is_file() or images[0].stat().st_size==0:fail("Expected one non-empty regular ISO output.")
    put(out/"SHA256SUMS","".join(f"{sha(p)}  {p.name}\n" for p in sorted(images)))
    shutil.copy2(profile/"SOURCE.json",out/"SOURCE.json")
    pkglist=workspace/"work"/"iso"/"noxark"/"pkglist.x86_64.txt"
    if pkglist.is_file() and not pkglist.is_symlink():shutil.copy2(pkglist,out/"pkglist.x86_64.txt")
    put(workspace/"build-result.json",json.dumps({"returncode":0,"iso_built":True,"boot_tested":False},indent=2)+"\n")
    # Logs in the private work directory may reveal local filesystem paths;
    # never publish automatically. A copy of the command/result is made available
    # with output artifacts only on explicit successful build.
    shutil.copy2(workspace/"build-command.json",out/"build-command.json")
    shutil.copy2(workspace/"build-result.json",out/"build-result.json")
    shutil.copy2(workspace/"mkarchiso.log",out/"mkarchiso.log")
    if mode=="native-root":
        # Keep potentially privileged target files inaccessible outside root.
        # Expose only the completed image/checksums/records to the sudo caller.
        for item in workspace.iterdir():
            if item==out:continue
            if item.is_symlink():fail("Unexpected root workspace symlink; keep the entire workspace private.")
            os.chmod(item,0o700 if item.is_dir() else 0o600)
        for item in out.iterdir():
            if item.is_symlink() or not item.is_file() or item.stat().st_nlink!=1:
                fail("Unexpected output object; keeping entire root workspace private.")
            os.chmod(item,0o600);os.chown(item,user.pw_uid,user.pw_gid)
        os.chown(out,user.pw_uid,user.pw_gid);os.chmod(workspace,0o711)
    print("Experimental ISO image built; NOT boot-tested. Test only in a disposable UEFI VM before physical media. Workspace retained; no automatic cleanup.")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    pl=sub.add_parser("plan");pl.add_argument("--snapshot",default=SNAPSHOT)
    pr=sub.add_parser("prepare");pr.add_argument("--releng",type=Path,default=RELENG);pr.add_argument("--output",type=Path,required=True);pr.add_argument("--snapshot",default=SNAPSHOT)
    pf=sub.add_parser("preflight");pf.add_argument("--workspace",type=Path,required=True);pf.add_argument("--snapshot",default=SNAPSHOT);pf.add_argument("--reuse-cache",type=Path)
    pfm=pf.add_mutually_exclusive_group(required=True)
    pfm.add_argument("--native",dest="mode",action="store_const",const="native");pfm.add_argument("--native-root",dest="mode",action="store_const",const="native-root");pfm.add_argument("--vm",dest="mode",action="store_const",const="vm")
    bu=sub.add_parser("build");bu.add_argument("--workspace",type=Path,required=True);bu.add_argument("--snapshot",default=SNAPSHOT);bu.add_argument("--reuse-cache",type=Path)
    bm=bu.add_mutually_exclusive_group(required=True)
    bm.add_argument("--confirm-disposable-arch-vm",dest="mode",action="store_const",const="vm")
    bm.add_argument("--confirm-native-arch",dest="mode",action="store_const",const="native")
    bm.add_argument("--confirm-native-arch-root",dest="mode",action="store_const",const="native-root")
    a=p.parse_args(argv)
    if a.action=="plan":
        verify_source();repo,epoch=snapshot_info(a.snapshot)
        print(json.dumps({"desktop":BASE_VERSION,"iso":ALPHA,"archiso":ARCHISO_VERSION,"repo":repo,"source_date_epoch":epoch,"packages":packages(),"installer":"disabled pending verified Calamares and VM qualification"},indent=2));return
    if a.action=="prepare":prepare(a.releng.absolute(),a.output.absolute(),a.snapshot);return
    if a.action=="preflight":preflight(a.workspace.absolute(),a.mode,a.snapshot,a.reuse_cache.absolute() if a.reuse_cache else None);return
    build(a.workspace.absolute(),a.snapshot,a.mode,True,a.reuse_cache.absolute() if a.reuse_cache else None)

if __name__=="__main__":
    try:main()
    except subprocess.CalledProcessError as e:
        print(f"Stopped safely: command exited {e.returncode}; review output/retained build workspace if created.",file=sys.stderr)
        raise SystemExit(e.returncode if e.returncode>0 else 1)
    except (ValueError,OSError,KeyError) as e:raise SystemExit(f"Stopped safely: {e}")
