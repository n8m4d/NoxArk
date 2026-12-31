#!/usr/bin/env python3
"""NoxArk wallpaper catalog, private persistent choices and safe image normalization."""
import hashlib
import io
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

CATALOG = {
    "obsidian": ("Obsidian", "wallpaper.png", "ec54d4cc5c3e3f07b1199b8b9496f291579f7bf52058fa36c928d75cffbea7c4"),
    "noxchan": ("Nox-chan", "wallpaper-noxchan.png", "f1260a3336df952bbfe62e287e58979b8162ebe7ec209b469df40c67379b937e"),
    "midnight": ("Midnight", "wallpaper-midnight.png", "1b11aa528a8b77c982a48951e42a9e08fadcfba40aa5dad192349c45db385698"),
    "skyline": ("Neon Skyline", "wallpaper-skyline.png", "3324a25000e13d3e6ab03cc68bc165d47117020160bdb7c61a11ac8b5411a090"),
    "eclipse": ("Raven Eclipse", "wallpaper-eclipse.png", "9bd5fe2f025cd06dec6160a260bc5b2c0acbc0b34354c79d7b60d3160a6dbe7d"),
    "idle": ("Nox-chan Idle V3", "wallpaper-idle.png", "77b6defe2deb8e052a45f9cc645173e52ffb04e995107ac3df0d69ae5049a50e"),
    "hugin": ("Hugin", "wallpaper-hugin.png", "8ba8d84939cf629f85fc49d378ee28de9fa142140cc5ceeaa058b8b22035875d"),
    "pulse": ("Pulse", "wallpaper-pulse.png", "6dc9860b8df95b392d48252c471593b29cbb9e01d9f3984e84530e99b13ac027"),
    "drift": ("Drift", "wallpaper-drift.png", "c489dae06186d08f0d92565694bb035426ca7ddfceb5fe79659bbaee0ef03e43"),
    "turn": ("Turn", "wallpaper-turn.png", "e7d4fddb2a1b9008d082eadeffc19288e652c594984738984c56a86c5c9efd06"),
    "after-hours": ("After Hours", "wallpaper-after-hours.png", "d6c7a28e0f1d5d3e052694d7e1dffb3bc433bacf8589431004b547569eddb9d2"),
    "obsidian-edition": ("Nox-chan Obsidian Edition V4", "wallpaper-obsidian-edition.png", "a4d96c6db9e44386261574cc8c6eac28af4ca464b05148d74e9c9d5d9625956a"),
}
GREETER = Path("/usr/share/sddm/themes/noxark/background.png")
HOME = Path(__file__).resolve().parent.parent
TARGETS = ("desktop", "locker", "greeter")
CUSTOM = re.compile(r"custom-[a-f0-9]{64}\Z")
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
MAX_FILE = 32 * 1024 * 1024
MAX_PIXELS = 24_000_000
MAX_NORMALIZED = 16 * 1024 * 1024
MAX_GALLERY = 240
MAX_CACHE = 512 * 1024 * 1024
HELPER = Path("/usr/local/libexec/noxark-greeter-wallpaper")

def state_dir():
    return Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state")) / "noxark"

def validate_target(target):
    if target not in TARGETS:
        raise ValueError("Unknown wallpaper surface.")

def safe_dir(path, create=False):
    if create:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
        raise ValueError("Unexpected preference directory.")
    return path

def read_file(path, limit=MAX_FILE, own=False):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
        st = os.fstat(handle.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit or (own and (st.st_uid != os.getuid() or st.st_mode & 0o022)):
            raise ValueError("Unexpected file: " + path.name)
        data = handle.read(limit + 1)
        if len(data) > limit:
            raise ValueError("File is too large: " + path.name)
        return data

def regular_state(path, size=4096):
    return read_file(path, size, own=True).decode("utf-8").rstrip("\n")

def atomic(path, data):
    safe_dir(path.parent, create=True)
    if path.exists() or path.is_symlink():
        read_file(path, own=True)
    fd, name = tempfile.mkstemp(prefix=".wallpaper.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data); handle.flush(); os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)

def set_state(name, text):
    atomic(state_dir()/name, (text + "\n").encode("utf-8"))

def get_folder(target):
    validate_target(target)
    try:
        value = regular_state(state_dir()/("wallpaper-folder-"+target))
        return Path(value) if value.startswith("/") and "\n" not in value else None
    except (OSError, ValueError, UnicodeError):
        return None

def set_folder(target, path):
    validate_target(target)
    if path is None:
        set_state("wallpaper-folder-"+target, "")
        return
    folder = Path(path).resolve(strict=True)
    if not folder.is_dir() or "\n" in str(folder) or len(str(folder).encode()) > 4000:
        raise ValueError("Choose an accessible image directory.")
    set_state("wallpaper-folder-"+target, str(folder))

def files_in(folder):
    """Bounded, non-recursive gallery; skip directories, symlinks, unsupported image names."""
    items=[]
    with os.scandir(folder) as entries:
        for item in entries:
            if ("\n" in item.name or "\r" in item.name
                or Path(item.name).suffix.lower() not in EXTENSIONS):
                continue
            if item.is_file(follow_symlinks=False):
                items.append(Path(item.path))
                if len(items) >= MAX_GALLERY:
                    break
    return sorted(items, key=lambda p: p.name.casefold())

def normalize(path, box=(1920, 1080)):
    """Decode only in unprivileged process, bounded source and pixel count, no metadata."""
    from PIL import Image, ImageOps
    raw = read_file(Path(path))
    try:
        source = Image.open(io.BytesIO(raw), formats=["PNG", "JPEG", "WEBP", "BMP"])
    except (Image.DecompressionBombError, SyntaxError) as error:
        raise ValueError("Image exceeds safe decoding limits or is malformed.") from error
    with source:
        if source.width < 1 or source.height < 1 or source.width * source.height > MAX_PIXELS or getattr(source, "n_frames", 1) != 1:
            raise ValueError("Choose a still image within 24 megapixels.")
        image = ImageOps.exif_transpose(source)
        image.thumbnail(box, Image.Resampling.LANCZOS)
        # Preserve visible transparency on dark canvas, but write canonical 8-bit RGB.
        rgba = image.convert("RGBA")
        fresh = Image.new("RGB", rgba.size, (9, 12, 20))
        fresh.paste(rgba.convert("RGB"), mask=rgba.getchannel("A"))
        out = io.BytesIO()
        fresh.save(out, format="PNG", compress_level=6)
    result = out.getvalue()
    if len(result) > MAX_NORMALIZED:
        raise ValueError("Normalized image is too large.")
    return result

def cache_dir():
    safe_dir(state_dir(), create=True)
    return safe_dir(state_dir()/"wallpaper-images", create=True)

def cache_image(path):
    png = normalize(path)
    key = "custom-"+hashlib.sha256(png).hexdigest()
    dest = cache_dir()/(key+".png")
    if dest.exists() or dest.is_symlink():
        if read_file(dest, own=True) != png:
            raise ValueError("Cached wallpaper differs from its integrity hash.")
    else:
        used = sum(p.stat().st_size for p in dest.parent.glob("custom-*.png") if p.is_file() and not p.is_symlink())
        if used + len(png) > MAX_CACHE:
            raise ValueError("Wallpaper cache reached 512 MiB. Keep only needed images in the private cache.")
        atomic(dest, png)
    return key

def image_path(key):
    if key in CATALOG:
        return HOME/"assets"/CATALOG[key][1]
    if not CUSTOM.fullmatch(key):
        raise ValueError("Unknown wallpaper.")
    # Never interpret arbitrary state as an image path.
    path = state_dir()/"wallpaper-images"/(key+".png")
    safe_dir(path.parent)
    data = read_file(path, own=True)
    if hashlib.sha256(data).hexdigest() != key.removeprefix("custom-"):
        raise ValueError("Cached wallpaper failed integrity verification.")
    return path

def get_choice(target):
    validate_target(target)
    default = "obsidian" if target == "desktop" else "eclipse"
    filename = "wallpaper" if target == "desktop" else "wallpaper-"+target
    try:
        value = regular_state(state_dir()/filename, 128)
        image_path(value)
        return value
    except (OSError, ValueError, UnicodeError):
        return default

def save_source(target, name):
    validate_target(target)
    if name and (Path(name).name != name or "\n" in name or "\r" in name or len(name.encode()) > 1024):
        raise ValueError("Invalid source name.")
    set_state("wallpaper-source-"+target, name)

def get_source(target):
    validate_target(target)
    try:
        value=regular_state(state_dir()/("wallpaper-source-"+target),1024)
        return value if Path(value).name == value and "\n" not in value and "\r" not in value else ""
    except (OSError, ValueError, UnicodeError):
        return ""

def current_name(target, key):
    if key in CATALOG:
        return CATALOG[key][0]
    if target == "greeter" and key:
        try:
            if regular_state(state_dir()/"wallpaper-greeter",128) != key:
                return "Custom wallpaper"
        except (OSError, ValueError, UnicodeError):
            return "Custom wallpaper"
    return get_source(target) or ("Custom wallpaper" if key else "Not detected")

def verified_greeter_helper(root):
    # Exact package source, validated against the release manifest and the installed root-owned file.
    for parent in (HELPER.parent.parent.parent, HELPER.parent.parent, HELPER.parent):
        st=parent.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:
            raise ValueError("Unsafe sign-in helper directory.")
    st=HELPER.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or stat.S_IMODE(st.st_mode)!=0o755 or st.st_nlink!=1:
        raise ValueError("Unsafe sign-in wallpaper helper; refusing to run it.")
    source=read_file(root/"greeter/wallpaper.py",256*1024)
    manifest=read_file(root/"SHA256SUMS",2*1024*1024).decode()
    matches=re.findall(r"(?m)^([a-fA-F0-9]{64}) [ *](?:\./)?greeter/wallpaper\.py$",manifest)
    if len(matches)!=1 or hashlib.sha256(source).hexdigest()!=matches[0].lower() or source!=read_file(HELPER,256*1024):
        raise ValueError("Installed sign-in wallpaper helper differs from this verified release. Administrator review is required.")

def greeter_change(action, png=None, bootstrap=False, runner=subprocess.run):
    """Run through existing GUI Polkit agent only, no terminal or text fallback."""
    if action not in ("update", "restore") or (action == "update" and not png):
        raise ValueError("Invalid greeter action.")
    def run(argv, data=None, timeout=180):
        result=runner(argv, input=data, capture_output=True, timeout=timeout)
        if result.returncode:
            if result.returncode in (126,127):
                raise ValueError("Authentication was cancelled or denied. The wallpaper was not changed.")
            message = (result.stderr or result.stdout or b"Authentication or update failed.").decode(errors="replace").strip()
            raise ValueError(message[:400])
    run(["bash", str(HOME/"config/nx-auth"), "ensure"], timeout=20)
    root = HOME/"control" if (HOME/"control/SHA256SUMS").is_file() else HOME
    if not HELPER.exists():
        if not bootstrap:
            raise ValueError("The sign-in wallpaper helper is not installed.")
        script = root/"greeter/wallpaper-bootstrap.py"
        if not script.is_file():
            raise ValueError("Update the NoxArk controller first.")
        run([sys.executable,"-B",str(script)])
    if not HELPER.exists():
        raise ValueError("The sign-in wallpaper helper is unavailable.")
    verified_greeter_helper(root)
    run(["/usr/bin/pkexec","--disable-internal-agent",str(HELPER),action],png if action=="update" else None)

def set_locker(choice, source=""):
    if not image_path(choice).is_file():
        raise ValueError("Wallpaper asset not found.")
    set_state("wallpaper-locker", choice)
    save_source("locker", source)

def greeter_choice():
    try:
        digest = hashlib.sha256(read_file(GREETER)).hexdigest()
    except (OSError, ValueError):
        return None
    return next((key for key, (_, _, known) in CATALOG.items() if digest == known), "custom-"+digest)

def locker_config(choice, custom_runtime=None):
    path = HOME / "config/hypr/hyprlock.conf"
    original = path.read_text()
    needle = "path = $NOXARK_HOME/assets/wallpaper-eclipse.png"
    asset = image_path(choice)
    if original.count(needle) != 1 or not asset.is_file():
        raise ValueError("Locker template or wallpaper unavailable.")
    if choice in CATALOG:
        value = "$NOXARK_HOME/assets/" + CATALOG[choice][1]
    elif custom_runtime and re.fullmatch(r"/[A-Za-z0-9_./-]+", str(custom_runtime)):
        value = str(custom_runtime)
    else:
        raise ValueError("No safe private runtime path for custom wallpaper.")
    return original.replace(needle, "path = " + value)

def run_locker():
    template = HOME / "config/hypr/hyprlock.conf"
    tmp = None
    try:
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        st = runtime.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError("Unsafe runtime directory.")
        choice=get_choice("locker")
        tmp = tempfile.TemporaryDirectory(prefix="noxark-lock-", dir=runtime)
        custom_runtime=Path(tmp.name)/"wallpaper.png"
        if choice not in CATALOG:
            custom_runtime.write_bytes(read_file(image_path(choice), own=True))
            custom_runtime.chmod(0o600)
        rendered = locker_config(choice, custom_runtime)
        path = Path(tmp.name) / "hyprlock.conf"
        path.write_text(rendered)
        path.chmod(0o600)
    except (OSError, KeyError, ValueError):
        if tmp:
            tmp.cleanup()
        os.execvp("hyprlock", ["hyprlock", "--config", str(template)])
    with tmp:
        env = os.environ.copy()
        env["NOXARK_HOME"] = str(HOME)
        return subprocess.call(["hyprlock", "--config", str(path)], env=env)

if __name__ == "__main__":
    if sys.argv[1:] != ["lock"]:
        sys.exit("Usage: wallpaper_manager.py lock")
    sys.exit(run_locker())
