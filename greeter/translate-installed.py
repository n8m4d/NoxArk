#!/usr/bin/env python3
"""Translate only recognized visible strings in the installed NoxArk theme."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

STRINGS={
    "Verificando…":"Verifying…",
    "Verificando...":"Verifying...",
    "No se pudo iniciar sesión. Revisa tus datos.":"Sign-in failed. Check your credentials.",
    "Iniciando NoxArk…":"Starting NoxArk…",
    "Iniciando NoxArk...":"Starting NoxArk...",
    "O B S I D I A N  /  ACCESO":"O B S I D I A N  /  SIGN IN",
    "Usuario":"Username",
    "Contraseña":"Password",
    "Sesión":"Session",
    "Entrar":"Sign in",
}
OLD_DESC=b"Description=Acceso NoxArk con Nox-chan Raven Eclipse"
NEW_DESC=b"Description=NoxArk sign-in with Nox-chan Raven Eclipse"
FIELDS=("Main.qml","metadata.desktop")

def signature(data): return hashlib.sha256(data).hexdigest()
def translate(qml,metadata):
    source=qml.decode("utf-8")
    # Refuse a foreign theme. Do not evaluate QML, import it or run it as root.
    if not re.search(rb"(?m)^Name=NoxArk(?:\s|$)",metadata) or "sddm.login" not in source or "TextInput.Password" not in source:
        raise ValueError("Installed theme not recognized as a NoxArk sign-in theme.")
    replacements=[]
    pattern=re.compile(r'(\b(?:text|placeholderText|notice)\s*[:=]\s*(?:qsTr\(\s*)?")('+"|".join(re.escape(k) for k in STRINGS)+r')(")')
    def replace(match):
        old=match.group(2);replacements.append((old,STRINGS[old]))
        return match.group(1)+STRINGS[old]+match.group(3)
    result=pattern.sub(replace,source).encode("utf-8")
    # Replace only the exact known description line (preserve line endings).
    desc=re.sub(rb"(?m)^"+re.escape(OLD_DESC)+rb"(?=\r?$)",NEW_DESC,metadata)
    if desc!=metadata:replacements.append(("Theme description","English description"))
    return {"Main.qml":result,"metadata.desktop":desc},replacements

def read_regular(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=os.geteuid() or m.st_mode&0o022 or m.st_size>2*1024*1024:
        raise ValueError(f"Unexpected installed theme file: {path.name}")
    return path.read_bytes(),stat.S_IMODE(m.st_mode)

def atomic_write(path,data,mode):
    fd,tmp=tempfile.mkstemp(prefix=".noxark-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno());os.fchmod(f.fileno(),mode)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def check_directory(path):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.geteuid() or info.st_mode&0o022:
        raise ValueError(f"Unexpected directory: {path.name}")

def perform(root,action,confirm):
    theme=root/"usr/share/sddm/themes/noxark"
    state=root/"var/lib/noxark-greeter";active=state/"active.json"
    check_directory(theme)
    current={name:read_regular(theme/name) for name in FIELDS}
    if action=="apply":
        changed,replacements=translate(current["Main.qml"][0],current["metadata.desktop"][0])
        if not replacements:
            print("No recognized Spanish labels remain; no files changed.");return
        print("Preview of recognized text substitutions (all other content remains):")
        for old,new in sorted(set(replacements)):print(f"  {old} → {new}")
        if state.exists() or state.is_symlink():check_directory(state)
        if active.exists() or active.is_symlink():raise ValueError("A previous greeter translation backup is active. Restore it first.")
        if not confirm("Translate these labels and save backups? [y/N] "):return
        state.mkdir(mode=0o700,exist_ok=True);check_directory(state)
        if state.stat().st_mode&0o077:raise ValueError("Backup directory is not private.")
        backup=Path(tempfile.mkdtemp(prefix="original-",dir=state))
        record={"backup":backup.name,"after":{}}
        for name,(data,mode) in current.items():
            atomic_write(backup/name,data,0o600)
            record["after"][name]={"sha256":signature(changed[name]),"mode":mode}
        # Recheck the installed files before committing.
        if any(read_regular(theme/name)!=current[name] for name in FIELDS):
            raise ValueError("Installed theme changed during preview; nothing written.")
        atomic_write(active,json.dumps(record).encode(),0o600)
        written=[]
        try:
            for name in FIELDS:
                if changed[name]!=current[name][0]:
                    atomic_write(theme/name,changed[name],current[name][1]);written.append(name)
        except BaseException:
            for name in written:atomic_write(theme/name,*current[name])
            active.unlink()
            raise
        print(f"Known text translated. Backup: {backup}. No SDDM restart; check at your next login.")
    else:
        check_directory(state)
        if state.stat().st_mode&0o077:raise ValueError("Backup directory is not private.")
        record=json.loads(read_regular(active)[0])
        dirname=record["backup"]
        if not re.fullmatch(r"original-[A-Za-z0-9_]+",dirname):raise ValueError("Invalid backup reference.")
        backup=state/dirname;check_directory(backup)
        if any(signature(current[name][0])!=record["after"][name]["sha256"] for name in FIELDS):raise ValueError("Theme was changed after translation. Refusing to overwrite.")
        originals={name:(read_regular(backup/name)[0],record["after"][name]["mode"]) for name in FIELDS}
        if not confirm("Restore the original NoxArk theme text files? [y/N] "):return
        if any(read_regular(theme/name)!=current[name] for name in FIELDS):raise ValueError("Theme changed during preview.")
        written=[]
        try:
            for name in FIELDS:atomic_write(theme/name,*originals[name]);written.append(name)
        except BaseException:
            for name in written:atomic_write(theme/name,*current[name])
            raise
        active.unlink()
        print("Original theme restored. SDDM has not been restarted.")

if __name__=="__main__":
    if os.geteuid()!=0 or sys.argv[1:] not in (["apply"],["restore"]):
        sys.exit("Use bash greeter/update-english.sh [--restore] from a regular user.")
    if not os.isatty(0) or not os.isatty(1) or os.environ.get("SSH_CONNECTION"):sys.exit("Use a local interactive terminal.")
    try:perform(Path("/"),sys.argv[1],lambda prompt: input(prompt).strip().lower()=="y")
    except (OSError,ValueError,KeyError) as e:sys.exit(f"Greeter update stopped: {e}")
