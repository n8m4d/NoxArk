#!/usr/bin/env python3
"""Exercise user-facing plan/prepare and fail-closed build preflight without root or disks."""
import argparse
import importlib.util
from types import SimpleNamespace
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("--releng",type=Path,help="Optional actual verified Archiso 92-1 releng fixture")
p.add_argument("--core-db",type=Path)
p.add_argument("--extra-db",type=Path)
p.add_argument("--calamares-reference",type=Path,help="Optional reviewed upstream reference tree; schema-only, not trusted to build")
a=p.parse_args()
def run(*args,check=True):return subprocess.run(["python3",str(R/"iso/alpha.py"),*map(str,args)],capture_output=True,text=True,check=check)
def fake_releng(d):
    for name,text in {
        "profiledef.sh":"# fixture only\n","packages.x86_64":"base\n","pacman.conf":"[options]\n",
        "airootfs/etc/mkinitcpio.conf.d/archiso.conf":"HOOKS=(base udev microcode modconf memdisk archiso archiso_loop_mnt archiso_pxe_common archiso_pxe_nbd archiso_pxe_http archiso_pxe_nfs block filesystems keyboard)\n",
        "airootfs/etc/passwd":"root:x:0:0:root:/root:/usr/bin/zsh\n","airootfs/etc/shadow":"root::1::::::\n",
        "airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf":"ExecStart=agetty --autologin root\n",
        "airootfs/root/.zlogin":"malicious fixture placeholder\n",
        "efiboot/loader/entries/01-archiso-linux.conf":"title Arch Linux install medium\nlinux /%INSTALL_DIR%/boot/%ARCH%/vmlinuz-linux\noptions archisobasedir=%INSTALL_DIR% archisosearchuuid=%ARCHISO_UUID% %KERNEL_PARAMS%\n",
    }.items():
        f=d/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
    w=d/"airootfs/etc/systemd/system/multi-user.target.wants";w.mkdir()
    (w/"sshd.service").symlink_to("/usr/lib/systemd/system/sshd.service")
# Exercise the exact live-root guard in the packaged launcher against the two
# Archiso modes and failure cases (no real mounts or privilege changes).
launcher=(R/"iso/live/live-start.sh").read_text()
guard=launcher[launcher.index("live_root_is_ephemeral() {"):launcher.index("live_root_is_ephemeral ||")]
fixture=r'''
grep() { [[ $scenario != wrong_cmdline ]]; }
findmnt() {
    if [[ $scenario == ordinary_root ]]; then
        echo "/ ext4 rw"
    elif [[ $scenario == wrong_lower ]]; then
        echo "/ overlay rw,lowerdir=/other,upperdir=/run/archiso/cowspace/upper"
    else
        echo "/ overlay rw,relatime,lowerdir=/run/archiso/airootfs,upperdir=/run/archiso/cowspace/persistent_/x86_64/upperdir,workdir=/run/archiso/cowspace/persistent_/x86_64/workdir"
    fi
    if [[ $scenario == wrong_root ]]; then
        echo "/run/archiso/airootfs ext4 ro"
    elif [[ $scenario == writable_image ]]; then
        echo "/run/archiso/airootfs squashfs rw,relatime"
    else
        echo "/run/archiso/airootfs squashfs ro,relatime"
    fi
    [[ $scenario == persistent ]] && echo "/run/archiso/cowspace ext4 rw" || echo "/run/archiso/cowspace tmpfs rw"
    if [[ $scenario == usb ]]; then
        echo "/run/archiso/bootmnt iso9660 ro"
    elif [[ $scenario != absent_media ]]; then
        echo "/run/archiso/copytoram tmpfs rw"
    fi
    return 0
}
'''
for scenario in ("usb","ram","wrong_cmdline","ordinary_root","wrong_root","writable_image","persistent","absent_media","wrong_lower"):
    result=subprocess.run(["bash","-c",fixture+guard+"\nscenario=$1\nlive_root_is_ephemeral","fixture",scenario])
    assert (result.returncode==0)==(scenario in ("usb","ram")), scenario
wifi_spec=importlib.util.spec_from_file_location("live_wifi",R/"iso/live/wifi.py")
wifi=importlib.util.module_from_spec(wifi_spec);wifi_spec.loader.exec_module(wifi)
assert wifi.split_nmcli(r"Cafe\:Guest:AA\:BB\:CC\:DD\:EE\:FF:88:WPA2")==["Cafe:Guest","AA:BB:CC:DD:EE:FF","88","WPA2"]
choices=wifi.candidates(r"Cafe\:Guest:AA\:BB\:CC\:DD\:EE\:FF:88:WPA2")
assert list(choices.values())==["AA:BB:CC:DD:EE:FF"]
assert wifi.connect_command(list(choices.values())[0])[-3:]==["AA:BB:CC:DD:EE:FF","private","yes"]
assert not wifi.candidates("Fake:bad:100:WPA2")
plan=json.loads(run("plan").stdout)
assert plan["desktop"]=="0.9.9-preview.14" and plan["iso"]=="1.0.0-alpha.5"
assert plan["repo"].endswith("/2026/12/29") and "disabled" in plan["installer"]
packages=set(plan["packages"])
assert {"base","linux","mkinitcpio-archiso","hyprland","kitty","networkmanager","bluez","bluez-utils","blueman","brightnessctl","playerctl"}<=packages
assert not packages&{"obsidian","mullvad-vpn","archinstall","calamares","nmap","tcpdump","openssh","cloud-init","virtualbox","grub"}
if a.core_db and a.extra_db:
    available=set()
    for db in (a.core_db,a.extra_db):
        with tarfile.open(db,"r:*") as tf:
            for m in tf:
                if m.name.endswith("/desc"):
                    text=tf.extractfile(m).read().decode()
                    if "%NAME%\n" in text:available.add(text.split("%NAME%\n",1)[1].splitlines()[0])
    assert packages<=available, packages-available
    target_result=subprocess.run(["python3",str(R/"iso/calamares/target-plan.py"),"--core-db",str(a.core_db),"--extra-db",str(a.extra_db)],capture_output=True,text=True,check=True)
    target=json.loads(target_result.stdout)
    target_names={x["package"] for x in target["packages"]}
    assert {"base","sudo","sddm","networkmanager","brightnessctl","playerctl"}<=target_names
    assert target_names<=available
    assert not target_names & {"mkinitcpio-archiso","calamares","obsidian","mullvad-vpn","virtualbox","grub"}
    assert target["target_policy"]["separate_root_required"] and not target["target_policy"]["installer_enabled"]
    assert not target["target_policy"]["clone_live_root"] and not target["target_policy"]["live_account"]

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);ref=a.releng.resolve(strict=True) if a.releng else None
    if ref is None:
        ref=d/"releng";fake_releng(ref)
    out=d/"profile"
    result=run("prepare","--releng",ref,"--output",out)
    assert result.returncode==0
    prefix=out/"airootfs";sysd=prefix/"etc/systemd/system"
    assert "uefi.systemd-boot" in (out/"profiledef.sh").read_text() and "bios.syslinux" not in (out/"profiledef.sh").read_text()
    assert "NoxArk Alpha.5 Live" in (out/"efiboot/loader/entries/01-archiso-linux.conf").read_text()
    entry=(out/"efiboot/loader/entries/01-archiso-linux.conf").read_text()
    assert entry.count("cow_spacesize=2G")==1 and "cow_device=" not in entry
    hooks=(prefix/"etc/mkinitcpio.conf.d/archiso.conf").read_text()
    assert "memdisk" not in hooks and "modconf archiso archiso_loop_mnt" in hooks
    assert os.readlink(sysd/"bluetooth.target.wants/bluetooth.service")=="/usr/lib/systemd/system/bluetooth.service"
    assert os.readlink(sysd/"dbus-org.bluez.service")=="/usr/lib/systemd/system/bluetooth.service"
    assert not (prefix/"etc/polkit-1/rules.d/99-noxark-bluetooth.rules").exists()

    assert "SigLevel = Required DatabaseOptional" in (out/"pacman.conf").read_text()
    assert "TrustAll" not in (out/"pacman.conf").read_text()
    assert "ParallelDownloads = 2" in (out/"pacman.conf").read_text() and "DisableDownloadTimeout" in (out/"pacman.conf").read_text()
    for name in ("root","noxark-live"):
        assert f"{name}:!:" in (prefix/"etc/shadow").read_text()
    assert "noxark-live:x:1000:1000:" in (prefix/"etc/passwd").read_text()
    assert "noxark-live:x:1000:" in (prefix/"etc/group").read_text()
    assert "noxark-live noxark-live" in (prefix/"etc/tmpfiles.d/noxark-live.conf").read_text()
    assert "--autologin noxark-live" in (sysd/"getty@tty1.service.d/autologin.conf").read_text()
    assert "--autologin root" not in (sysd/"getty@tty1.service.d/autologin.conf").read_text()
    assert not (prefix/"root/.automated_script.sh").exists()
    assert not (prefix/"root/.zlogin").exists()
    assert sorted(x.name for x in (sysd/"multi-user.target.wants").iterdir())==["NetworkManager.service","systemd-resolved.service"]
    for name in ("sshd.service","cloud-init.service","systemd-networkd.service","iwd.service","udisks2.service"):
        assert os.readlink(sysd/name)=="/dev/null"
    assert not (prefix/"etc/calamares/settings.conf").exists()
    source=json.loads((out/"SOURCE.json").read_text());assert source["enabled_installer"] is False
    profile=prefix/"usr/share/noxark-live/profile"
    subprocess.run(["sha256sum","--check","--quiet",str(profile/"PROFILE.sha256")],cwd=profile,check=True)
    subprocess.run(["bash","-n",str(profile/"config/nx-ui")],check=True)
    assert 'alpha-status|maintenance|maintenance-update' in (profile/"config/nx-ui").read_text()
    assert 'L="lock"' not in (profile/"config/hypr/hyprland.lua").read_text()
    assert (profile/"config/share/applications/noxark-install-alpha-status.desktop").exists()
    assert not (profile/"config/share/applications/noxark-obsidian.desktop").exists()
    for asset in ("idle","hugin","pulse","drift","turn","after-hours","obsidian-edition"):
        assert (profile/f"assets/wallpaper-{asset}.png").read_bytes()==(R/f"assets/wallpaper-{asset}.png").read_bytes()
    assert len(list((profile/"assets").glob("wallpaper*.png")))==12
    welcome=(profile/"config/welcome.py").read_text()
    compile(welcome,"welcome.py","exec")
    assert '1.0.0-alpha.5 LIVE' in welcome and 'Calamares is not enabled' in welcome
    assert 'sudo pacman' not in welcome and "Super+M opens" not in welcome
    assert "Temporary Live preview" in welcome
    assert (profile/"config/live-wifi.py").is_file()
    assert 'network|wifi) exec python3' in (profile/"config/nx-ui").read_text()
    assert 'exec blueman-manager' in (profile/"config/nx-ui").read_text()
    assert (profile/"config/nx-media").read_bytes()==(R/"config/nx-media").read_bytes()
    assert "Name=NoxArk Live Wi-Fi" in (profile/"config/share/applications/noxark-network.desktop").read_text()
    live_launcher=(prefix/"usr/local/bin/noxark-live").read_text()
    subprocess.run(["bash","-n",str(prefix/"usr/local/bin/noxark-live")],check=True)
    assert live_launcher.index("fc-cache -f")<live_launcher.index("exec start-hyprland")
    assert '"custom/maintenance",' not in (profile/"config/waybar/config.jsonc").read_text()



    before=(out/"SOURCE.json").read_bytes()
    assert run("prepare","--releng",ref,"--output",out,check=False).returncode!=0
    assert (out/"SOURCE.json").read_bytes()==before
    # A malicious directory link in a supplied fixture cannot write out of profile.
    malicious=d/"bad";fake_releng(malicious)
    (malicious/"airootfs/etc/NetworkManager").symlink_to(d,target_is_directory=True)
    assert run("prepare","--releng",malicious,"--output",d/"badout",check=False).returncode!=0
    assert not (d/"badout").exists()
    # No dangerous build invocation even as root without explicit confirmation.
    work=d/"build"
    assert run("build","--workspace",work,check=False).returncode!=0 and not work.exists()
    if os.geteuid()!=0:
        assert run("build","--workspace",work,"--confirm-disposable-arch-vm",check=False).returncode!=0 and not work.exists()
    # Explicit modes are mutually exclusive; unsupported host preflight creates nothing.
    assert run("build","--workspace",work,"--confirm-native-arch","--confirm-native-arch-root",check=False).returncode!=0 and not work.exists()
    if not Path("/etc/os-release").read_text().startswith("ID=arch"):
        if 'ID=arch' not in Path("/etc/os-release").read_text() and 'ID="arch"' not in Path("/etc/os-release").read_text():
            assert run("preflight","--workspace",work,"--native",check=False).returncode!=0 and not work.exists()
            assert run("build","--workspace",work,"--confirm-native-arch",check=False).returncode!=0 and not work.exists()
if a.calamares_reference:
    import yaml,jsonschema
    mod=a.calamares_reference/"src/modules"
    candidates={"partition":"partition.conf.candidate","bootloader":"bootloader.conf.systemd-boot.candidate","unpackfs":"unpackfs.conf.candidate","users":"users.conf.candidate","services-systemd":"services-systemd.conf.candidate"}
    for module,file in candidates.items():
        jsonschema.validate(yaml.safe_load((R/"iso/calamares"/file).read_text()),yaml.safe_load((mod/module/(module+".schema.yaml")).read_text()))
    jsonschema.validate(yaml.safe_load((R/"iso/calamares/bootloader.conf.grub.candidate").read_text()),yaml.safe_load((mod/"bootloader/bootloader.schema.yaml").read_text()))
    settings=yaml.safe_load((R/"iso/calamares/settings.conf.candidate").read_text())
    assert settings["prompt-install"] and not settings["dont-chroot"]
    assert all((mod/name).is_dir() for item in settings["sequence"] for names in item.values() for name in names)
# Host-independent native safety fixtures, never change namespaces or real package state.
spec=importlib.util.spec_from_file_location("iso_alpha",R/"iso/alpha.py")
alpha=importlib.util.module_from_spec(spec);spec.loader.exec_module(alpha)
assert alpha.mapping_is_full("         0       1000          1\n         1     100000      65536\n",1000)
assert not alpha.mapping_is_full("0 1000 1\n",1000)  # single-ID map
assert not alpha.mapping_is_full("0 1000 1\n2 100000 65535\n",1000)  # gap
assert not alpha.mapping_is_full("0 0 65536\n",1000)  # host root mapped
assert not alpha.mapping_is_full("0 1000 1\n1 100000 4096\n",1000)
assert not alpha.mapping_is_full("0 1000 1\n1 100000 65535\n65535 200000 1\n",1000)  # overlap
def rejected(fn):
    try:fn()
    except (ValueError,OSError):return
    raise AssertionError("Expected refusal")
# Simulate the exact archive probe: DNS failure followed by recovery; persistent
# DNS, transient HTTP/timeout, permanent HTTP/TLS, and non-2xx success refusals.
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
repo=alpha.snapshot_info(alpha.SNAPSHOT)[0]
def archive_fixture(responses,expected_calls,expected_delays,expected_error=None):
    seen=[];delays=[];responses=iter(responses);out=StringIO();err=StringIO()
    real_command,real_sleep=alpha.command,alpha.time.sleep
    def fake_command(argv,check=True):
        seen.append(argv[-1])
        assert not check and argv[:2]==["curl","--disable"]
        assert "--insecure" not in argv and "-k" not in argv
        assert argv[argv.index("--proto")+1]=="=https" and argv[argv.index("--proto-redir")+1]=="=https"
        assert argv[argv.index("--write-out")+1]=="%{http_code}"
        rc,http,stderr=next(responses)
        return SimpleNamespace(returncode=rc,stdout=http,stderr=stderr)
    try:
        alpha.command=fake_command;alpha.time.sleep=delays.append
        with redirect_stdout(out),redirect_stderr(err):
            try:alpha.archive_preflight(repo)
            except ValueError as exc:
                assert expected_error and expected_error in str(exc),str(exc)
                assert "existing cache and host network settings unchanged" in str(exc)
            else:assert expected_error is None
        assert len(seen)==expected_calls and delays==expected_delays
        assert all(v.startswith(repo+"/") for v in seen)
        assert "attempt 1/3" in out.getvalue()
        assert all(not v.endswith("extra.db") for v in seen[:-1]) if expected_error is None else True
        if delays:assert "retrying" in err.getvalue()
    finally:alpha.command=real_command;alpha.time.sleep=real_sleep
ok=(0,"200","")
dns=(6,"000","curl: (6) Could not resolve host: archive.archlinux.org")
archive_fixture([dns,ok,ok],3,[2])
archive_fixture([dns,dns,dns],3,[2,5],"DNS could not resolve")
archive_fixture([(22,"503","unavailable"),(28,"000","timeout"),ok,ok],4,[2,5])
archive_fixture([(22,"404","not found")],1,[],"HTTP 404")
archive_fixture([(60,"000","certificate failed")],1,[],"TLS/certificate")
archive_fixture([(0,"302","")],1,[],"HTTP 302")

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);user=SimpleNamespace(pw_dir=str(d),pw_uid=os.getuid(),pw_gid=os.getgid())
    w=d/"fresh"
    mounts=f"20 1 8:1 / {w}/mnt rw - ext4 /dev/mock rw\n"
    assert alpha.workspace_mounts(w,mounts)==[w/"mnt"]
    assert not alpha.workspace_mounts(w,f"20 1 8:1 / {w}-unrelated/mnt rw - ext4 /dev/mock rw\n")
    assert alpha.workspace_mounts(w,f"20 1 8:1 / {w}/name\\040with\\040space rw - ext4 /dev/mock rw\n")==[w/"name with space"]
    real=alpha.shutil.disk_usage
    alpha.shutil.disk_usage=lambda _:SimpleNamespace(free=alpha.MIN_FREE+1)
    try:
        alpha.workspace_check(w,"native",user,"")
        rejected(lambda:alpha.workspace_check(w,"native",user,mounts))
        rejected(lambda:alpha.workspace_check(d/"bad path","native",user,""))
        rejected(lambda:alpha.workspace_check(w,"native-root",user,""))
        w.mkdir()
        rejected(lambda:alpha.workspace_check(w,"native",user,""))
        assert w.is_dir()
        alias=d/"alias";alias.symlink_to(w,target_is_directory=True)
        rejected(lambda:alpha.workspace_check(alias/"child","native",user,""))
    finally:alpha.shutil.disk_usage=real
    assert alpha.ROOT_NAMESPACE==["/usr/bin/unshare","--mount","--propagation","private","--fork","--"]
    assert "--map-auto" in alpha.ROOTLESS_NAMESPACE and "--map-root-user" in alpha.ROOTLESS_NAMESPACE
    assert not any(k in alpha.ENV for k in ("BASH_ENV","LD_PRELOAD","LD_LIBRARY_PATH","GNUPGHOME","SSH_AUTH_SOCK"))
    # Real stream-to-log test, preserving process status.
    log=d/"fixture.log"
    rc=alpha.run_logged(["/bin/sh","-c","echo fixture-log; echo fixture-error >&2; exit 7"],alpha.ENV,d,log)
    assert rc==7 and b"fixture-log" in log.read_bytes() and b"fixture-error" in log.read_bytes()
    # Prior failed build, including original native Alpha record schema.
    previous=d/"old-build";previous.mkdir();(previous/"profile").mkdir();(previous/"cache").mkdir()
    (previous/"build-command.json").write_text(json.dumps({"build_mode":"native","cache_dir":str(previous/"cache"),"SOURCE_DATE_EPOCH":alpha.snapshot_info(alpha.SNAPSHOT)[1]}))
    (previous/"build-result.json").write_text(json.dumps({"returncode":1,"iso_built":False}))
    (previous/"profile/SOURCE.json").write_text(json.dumps({"snapshot":alpha.SNAPSHOT,"archiso":alpha.ARCHISO_VERSION,"iso":alpha.ALPHA}))
    archive=previous/"cache/lua-5.4.8-2-x86_64.pkg.tar.zst"
    archive.write_bytes(b"completed package")
    (previous/"cache/iana-etc-2026-1-any.pkg.tar.zst.sig").write_bytes(b"detached signature")
    (previous/"cache/lua-5.4.8-2-x86_64.pkg.tar.zst.part").write_bytes(b"partial")
    (previous/"cache/core.db").write_bytes(b"database")
    (previous/"cache/link-1-1-any.pkg.tar.zst").symlink_to(archive)
    (previous/"cache/empty-1-1-any.pkg.tar.zst").touch()
    os.mkfifo(previous/"cache/special-1-1-any.pkg.tar.zst")
    (previous/"work").mkdir();(previous/"work/not-to-copy").write_bytes(b"old root")
    retry=d/"retry"
    alpha.shutil.disk_usage=lambda _:SimpleNamespace(free=alpha.MIN_FREE+1024)
    try:
        assert alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT)==2
        assert not retry.exists()
        retry.mkdir();(retry/"cache").mkdir()
        assert alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT,copy=True)==2
        assert sorted(p.name for p in (retry/"cache").iterdir())==["iana-etc-2026-1-any.pkg.tar.zst.sig",archive.name]
        assert (retry/"cache"/archive.name).read_bytes()==archive.read_bytes()
        assert archive.exists() and (previous/"cache/core.db").exists()
        rejected(lambda:alpha.reuse_cache(previous,retry,"native-root",user,alpha.SNAPSHOT))
        rejected(lambda:alpha.reuse_cache(previous,retry,"native",user,"2026-12-28"))
        rejected(lambda:alpha.reuse_cache(previous,previous/"child","native",user,alpha.SNAPSHOT))
        (previous/"build-result.json").write_text(json.dumps({"returncode":0,"iso_built":True}))
        assert alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT)==2
        (previous/"profile/SOURCE.json").write_text(json.dumps({"snapshot":alpha.SNAPSHOT,"archiso":alpha.ARCHISO_VERSION,"iso":"1.0.0-alpha.1"}))
        assert alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT)==2
        (previous/"profile/SOURCE.json").write_text(json.dumps({"snapshot":alpha.SNAPSHOT,"archiso":alpha.ARCHISO_VERSION,"iso":"1.0.0-alpha.2"}))
        assert alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT)==2
        (previous/"profile/SOURCE.json").write_text(json.dumps({"snapshot":alpha.SNAPSHOT,"archiso":alpha.ARCHISO_VERSION,"iso":"1.0.0-alpha.3"}))
        assert alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT)==2
        (previous/"profile/SOURCE.json").write_text(json.dumps({"snapshot":alpha.SNAPSHOT,"archiso":alpha.ARCHISO_VERSION,"iso":"1.0.0-alpha.4"}))
        assert alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT)==2
        (previous/"build-result.json").write_text(json.dumps({"returncode":0,"iso_built":False}))
        rejected(lambda:alpha.reuse_cache(previous,retry,"native",user,alpha.SNAPSHOT))
    finally:alpha.shutil.disk_usage=real
    # Exercise native build orchestration with fake tools and no actual package,
    # mount, GPG, image or privilege actions. Ensure exact flags and local cache/keyring.
    old={k:getattr(alpha,k) for k in ("preflight","workspace_check","prepare","command","run_logged")}
    real_run=alpha.subprocess.run
    seen=[]
    try:
        alpha.preflight=lambda work,mode,snap,previous=None:({}, "https://archive.archlinux.org/repos/2026/12/29",1798502400,user)
        alpha.workspace_check=lambda *args:None
        def prepare(_,profile,snapshot,mapping):
            profile.mkdir();(profile/"pacman.conf").write_text("[options]\nSigLevel = Required DatabaseOptional\n")
            (profile/"SOURCE.json").write_text("{}")
        alpha.prepare=prepare
        build=d/"mock-build"
        def command(argv,*args,**kwargs):
            if argv==["pacman-conf","CacheDir"]:value="/var/cache/pacman/pkg"
            elif argv[-1]=="CacheDir":value=str(build/"cache")
            elif argv[-1]=="GPGDir":value=str(build/"keyring")
            else:raise AssertionError(argv)
            return SimpleNamespace(stdout=value+"\n",returncode=0)
        alpha.command=command
        def mock_run(argv,**kw):
            seen.append((argv,kw))
            assert argv[:len(alpha.ROOTLESS_NAMESPACE)]==alpha.ROOTLESS_NAMESPACE
            assert argv[argv.index("--gpgdir")+1]==str(build/"keyring")
            assert kw["cwd"]==build and kw["env"]["HOME"]==str(build/"builder-home")
            return SimpleNamespace(returncode=0)
        alpha.subprocess.run=mock_run
        def logged(argv,env,cwd,log):
            assert argv[0]=="/usr/bin/mkarchiso" and "-r" not in argv
            assert str(build/"work") in argv and str(build/"out") in argv
            assert env["HOME"]==str(build/"builder-home") and env["TMPDIR"]==str(build/"tmp")
            assert not any(k in env for k in ("BASH_ENV","GNUPGHOME","LD_PRELOAD"))
            log.write_text("error: failed retrieving file (transient, recovered)\nsimulated build\n")
            (build/"out"/"mock.iso").write_bytes(b"not a real ISO")
            return 0
        alpha.run_logged=logged
        alpha.build(build,"2026-12-29","native",True)
        assert len(seen)==2 and seen[0][0][-1]=="--init" and seen[1][0][-2:]==["--populate","archlinux"]
        assert (build/"out"/"SHA256SUMS").is_file()
        assert (build/"out"/"mkarchiso.log").read_text()=="error: failed retrieving file (transient, recovered)\nsimulated build\n"
        assert json.loads((build/"build-result.json").read_text())["boot_tested"] is False
        conf=(build/"profile/pacman.conf").read_text()
        assert f"CacheDir = {build}/cache" in conf and f"GPGDir = {build}/keyring" in conf
        assert build.exists() and (build/"keyring").exists()
        # Simulate Archiso erroneously returning success after pacstrap failure.
        build=d/"fatal-build"
        def fatal_logged(argv,env,cwd,log):
            log.write_text("error: failed to commit transaction (failed to retrieve some files)\n==> ERROR: Failed to install packages to new root\n[mkarchiso] INFO: Packages installed successfully!\n")
            (build/"out/mock.iso").write_bytes(b"invalid image")
            return 0
        alpha.run_logged=fatal_logged
        rejected(lambda:alpha.main(["build","--workspace",str(build),"--confirm-native-arch"]))
        result=json.loads((build/"build-result.json").read_text())
        assert result["returncode"]==1 and result["mkarchiso_returncode"]==0 and result["package_failure_reported"] and not result["iso_built"]
        assert not (build/"out/SHA256SUMS").exists()
        assert (build/"mkarchiso.log").exists()
    finally:
        for k,v in old.items():setattr(alpha,k,v)
        alpha.subprocess.run=real_run
q=json.loads((R/"iso/calamares/qualification.json").read_text())
assert not any(q.values())
print("OK · ISO plan, releng profile, UEFI-only branding, live least privilege and service masks, package policy, payload integrity, disabled installer, symlink/overwrite refusal, native UID/GID mapping, stale-mount checks, isolated package cache/keyring and logging, bounded archive DNS/HTTP/TLS retries and build preflight; optional archive and Calamares schema checks passed when supplied")
