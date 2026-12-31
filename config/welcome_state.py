"""Private user preference for auto-opening Welcome. No legacy seen-marker migration."""
from pathlib import Path
import os
import stat

def preference_path():
    return Path(os.environ.get("XDG_STATE_HOME", str(Path.home()/".local/state")))/"noxark"/"welcome-hide-on-start"

def _safe_dir(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.geteuid() or info.st_mode&0o022:
        raise OSError("Unexpected Welcome preference directory")

def hidden(path=None):
    path=Path(path) if path is not None else preference_path()
    try:
        info=path.parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.geteuid() or info.st_mode&0o022: return False
        f=path.lstat()
        if not stat.S_ISREG(f.st_mode) or f.st_uid!=os.geteuid() or f.st_mode&0o077 or f.st_size!=9: return False
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as stream:
            return stream.read(10)==b"disabled\n"
    except OSError:
        return False

def set_hidden(value,path=None):
    path=Path(path) if path is not None else preference_path()
    _safe_dir(path.parent)
    if path.exists() or path.is_symlink():
        if not hidden(path):raise OSError("Unexpected Welcome preference file")
        if not value:path.unlink()
        return
    if value:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        try:
            with os.fdopen(fd,"wb") as stream: stream.write(b"disabled\n")
        except OSError:
            path.unlink(missing_ok=True)
            raise
