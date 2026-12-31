"""Local, unprivileged maintenance inventory and explicitly enabled online checks."""
import contextlib
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

DAY = 86400
STATE = Path(os.environ.get("XDG_STATE_HOME", str(Path.home()/".local/state")))/"noxark"/"maintenance"
MAX_BYTES = 12 * 1024 * 1024

def state_dir():
    if STATE.is_symlink() or STATE.parent.is_symlink():
        raise OSError("Directorio de estado inesperado")
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    if STATE.stat().st_uid != os.getuid():
        raise OSError("Propietario de estado inesperado")
    STATE.chmod(0o700)
    return STATE

def atomic(name, value):
    base = state_dir()
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=base, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(value, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, base/name)
    finally:
        tmp.unlink(missing_ok=True)

def read(name, default=None):
    try:
        p = STATE/name
        if p.is_symlink() or p.stat().st_size > MAX_BYTES:
            return default
        with p.open(encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default

@contextlib.contextmanager
def lock():
    fd = os.open(state_dir()/".lock", os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)

def command(args, timeout=20, env=None):
    try:
        p = subprocess.run(args, text=True, encoding="utf-8", errors="replace",
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env=env, timeout=timeout, check=False)
        if len(p.stdout) > MAX_BYTES:
            return 1, ""
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""

def fetch(url, path):
    code, _ = command(["curl", "--fail", "--silent", "--show-error", "--location",
                       "--proto", "=https", "--proto-redir", "=https",
                       "--max-redirs", "3", "--max-time", "30", "--max-filesize",
                       str(MAX_BYTES), "--output", str(path), url], 35)
    return code == 0 and path.is_file() and 0 < path.stat().st_size <= MAX_BYTES

def query_updates(db):
    env = dict(os.environ, CHECKUPDATES_DB=str(db), LC_ALL="C")
    code, out = command(["checkupdates", "--nocolor"], 120, env)
    lines = out.splitlines()
    if code == 2 and not lines:
        return {"ok": True, "items": []}
    if code == 0 and lines and all(re.fullmatch(r"[A-Za-z0-9@._+\-]+ \S+ -> \S+", x) for x in lines):
        return {"ok": True, "items": lines}
    return {"ok": False, "items": []}

def query_audit(path):
    if not fetch("https://security.archlinux.org/all.json", path):
        return {"ok": False, "items": []}
    try:
        data = json.loads(path.read_text())
        # An empty/invalid feed is not a clean audit.
        if not isinstance(data, list) or not data or not isinstance(data[0], dict):
            raise ValueError()
    except (ValueError, OSError):
        return {"ok": False, "items": []}
    code, out = command(["arch-audit", "--source", str(path), "--quiet", "--quiet", "--color", "never"], 45)
    lines = out.splitlines()
    if code == 0 and all(re.fullmatch(r"[A-Za-z0-9@._+\-]+", x) for x in lines):
        return {"ok": True, "items": sorted(set(lines))}
    return {"ok": False, "items": []}

def query_news(path):
    if not fetch("https://archlinux.org/feeds/news/", path):
        return {"ok": False, "items": []}
    try:
        raw = path.read_bytes()
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
            raise ValueError()
        root = ET.fromstring(raw)
        items = []
        for entry in root.findall("./channel/item")[:8]:
            title = " ".join((entry.findtext("title") or "").split())[:240]
            if title:
                items.append(title)
        return {"ok": bool(items), "items": items}
    except (ET.ParseError, OSError, ValueError):
        return {"ok": False, "items": []}

def automatic():
    return read("automatic.json") is True

def profiles_teaching():
    try:
        return (STATE.parent/"profile").read_text().strip() == "teaching"
    except OSError:
        return False

def due(now=None):
    last = read("results.json", {})
    if not isinstance(last, dict):
        last = {}
    t = last.get("checked", 0)
    if type(t) not in (int, float):
        t = 0
    # Failure permits retry after two hours, not continuously; success daily.
    period = DAY if all(isinstance(last.get(k), dict) and last[k].get("ok") is True
                        for k in ("updates", "audit", "news")) else 7200
    now = time.time() if now is None else now
    return t > now or now-t >= period

def check(auto=False):
    if os.geteuid() == 0:
        raise PermissionError("No ejecutar como root")
    try:
        with lock():
            if auto and (not automatic() or profiles_teaching() or not due()):
                return 0
            with tempfile.TemporaryDirectory(dir=state_dir(), prefix="query-") as tmp:
                p = Path(tmp)
                result = {"checked": time.time(), "updates": query_updates(p/"db"),
                          "audit": query_audit(p/"audit.json"), "news": query_news(p/"news.xml")}
            atomic("results.json", result)
            return 0 if all(result[k]["ok"] for k in ("updates", "audit", "news")) else 1
    except BlockingIOError:
        return 3

def describe_result():
    r = read("results.json", {})
    if not isinstance(r, dict):
        r = {}
    t = r.get("checked", 0)
    valid = type(t) in (float, int) and 0 < t <= time.time()+60
    when = datetime.datetime.fromtimestamp(t).strftime("%d/%m %H:%M") if valid else "Sin consulta"
    stale = not valid or time.time()-t > DAY
    return r, when, stale

def items(r, name):
    x = r.get(name)
    if not isinstance(x, dict) or x.get("ok") is not True or not isinstance(x.get("items"), list):
        return None
    return [v for v in x["items"] if isinstance(v, str)]

def indicator(spawn=True):
    if profiles_teaching():
        return {"text":"󰒓", "class":"private", "tooltip":"NoxArk Maintenance"}
    if spawn and automatic() and due():
        # Child locks and rechecks consent before network; no privileged action.
        try:
            subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "check-auto"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            pass
    r, when, stale = describe_result()
    a, u, n = (items(r,k) for k in ("audit","updates","news"))
    if a:
        text, color = "󰒓 !", "alert"
    elif stale or a is None or u is None or n is None:
        text, color = "󰒓 ?", "unknown"
    elif u:
        text, color = "󰒓 "+str(len(u)), "pending"
    else:
        text, color = "󰒓 ✓", "checked"
    return {"text":text, "class":color,
            "tooltip":f"Consulta: {when}"+(" (desactualizada)" if stale else "")+
            f"\nActualizaciones: {len(u) if u is not None else 'sin dato'}"+
            f"\nPaquetes señalados: {len(a) if a is not None else 'sin dato'}"+
            "\nNo es garantía de seguridad. Super+M"}

def local_status():
    disk = shutil.disk_usage("/")
    _, fs = command(["findmnt", "-n", "-o", "FSTYPE", "/"])
    _, boot = command(["findmnt", "-n", "-o", "TARGET", "--target", "/boot"])
    failed_rc, failed = command(["systemctl", "--failed", "--no-legend", "--no-pager"])
    services = {}
    for name in ("firewalld", "NetworkManager", "bluetooth", "mullvad-daemon"):
        rc, status = command(["systemctl", "is-active", name+".service"], 5)
        services[name] = status if status in ("active","inactive","failed","activating","deactivating") else "sin dato"
    _, version = command(["uname", "-r"])
    return {"free":disk.free//(1024**3), "fstype":fs or "sin dato", "boot":boot or "sin dato",
            "kernel":version or "sin dato", "failed":failed if failed_rc==0 else "consulta no disponible",
            "services":services}

def main():
    action = sys.argv[1] if len(sys.argv)==2 else ""
    if action == "indicator":
        print(json.dumps(indicator(), ensure_ascii=False))
        return 0
    if action in ("check", "check-auto"):
        return check(action=="check-auto")
    if action == "status":
        print(json.dumps(local_status(), ensure_ascii=False, indent=2))
        return 0
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
