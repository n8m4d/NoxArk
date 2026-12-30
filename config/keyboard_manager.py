"""NoxArk keyboard selection. Only changes Hyprland's two XKB options."""
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import time

LAYOUTS = {"us-intl": ("US International · acentos", "us", "intl"),
           "us": ("US estándar", "us", ""),
           "latam": ("Español latinoamericano", "latam", ""),
           "es": ("Español España", "es", "")}

class KeyboardError(RuntimeError):
    pass

def command(*args):
    try:
        result = subprocess.run(["hyprctl", *args], capture_output=True, text=True, timeout=4, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise KeyboardError("No se pudo consultar la sesión Hyprland.") from error
    if result.returncode:
        raise KeyboardError("Hyprland rechazó la solicitud.")
    return result.stdout.strip()

class Manager:
    def __init__(self, release=None, run=command):
        value = release or os.environ.get("NOXARK_HOME")
        if not value or os.geteuid() == 0:
            raise KeyboardError("Abre NoxArk Keyboard desde tu sesión de usuario.")
        self.release = Path(value).resolve(strict=True)
        self.store = self.release.parent
        self.path = self.release / "keyboard.override"
        self.run = run
        if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            raise KeyboardError("No hay sesión Hyprland activa.")
        self.active()

    def active(self):
        if not (self.store / "current").is_symlink() or (self.store / "current").resolve() != self.release:
            raise KeyboardError("El perfil activo cambió. Cierra y vuelve a iniciar la sesión antes de modificar el teclado.")
        if not (self.release / "managed.sha256").is_file():
            raise KeyboardError("No se reconoce el perfil NoxArk activo.")

    def option(self, key):
        raw = self.run("-j", "getoption", "input." + key)
        try:
            value = json.loads(raw)
            result = value["str"]
            if not isinstance(result, str): raise ValueError("invalid value")
            # Hyprland can expose the internal empty string sentinel via IPC.
            # Never infer emptiness from "set": false or ignore a real path.
            if key in ("kb_file", "kb_variant") and result == "[[EMPTY]]":
                return ""
            return result
        except (ValueError, KeyError, TypeError) as error:
            raise KeyboardError("Respuesta de configuración Hyprland no reconocida.") from error

    def current(self):
        if self.option("kb_file"):
            raise KeyboardError("Hay un mapa XKB personalizado. NoxArk Keyboard no lo reemplazará.")
        pair = self.option("kb_layout"), self.option("kb_variant")
        for name, (_, layout, variant) in LAYOUTS.items():
            if pair == (layout, variant): return name
        raise KeyboardError("La sesión utiliza un mapa personalizado o múltiple. No se modificará desde este selector.")

    def saved(self):
        try:
            meta = self.path.lstat()
        except FileNotFoundError:
            name = (self.release / "keyboard").read_text().strip()
        else:
            if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_size > 32:
                raise KeyboardError("Preferencia local inválida; no se sobrescribirá.")
            name = self.path.read_text().strip()
        if name not in LAYOUTS:
            raise KeyboardError("Preferencia de teclado inválida.")
        return name

    def switch(self, name):
        if name not in LAYOUTS:
            raise KeyboardError("Distribución no disponible.")
        _, layout, variant = LAYOUTS[name]
        # All values originate from the fixed whitelist, not input entered as code.
        result = self.run("eval", f'hl.config({{input={{kb_layout="{layout}",kb_variant="{variant}"}}}})')
        if result != "ok":
            raise KeyboardError("Hyprland no aceptó el mapa solicitado.")
        for _ in range(5):
            if self.current() == name: return
            time.sleep(0.1)
        raise KeyboardError("Hyprland no confirmó la distribución solicitada.")

    def persist(self, name):
        # Use a private regular temp file and atomic replace, outside managed paths.
        fd, temp = tempfile.mkstemp(prefix=".keyboard-", dir=self.release)
        try:
            with os.fdopen(fd, "w", encoding="utf8") as handle:
                handle.write(name + "\n")
                handle.flush(); os.fsync(handle.fileno())
            os.replace(temp, self.path)
        finally:
            Path(temp).unlink(missing_ok=True)

    def apply(self, name):
        if name not in LAYOUTS:
            raise KeyboardError("Distribución no disponible.")
        self.active()
        # Same lock as deployment; do not change an inactive release.
        fd = os.open(self.store / ".lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
                raise KeyboardError("Archivo de bloqueo del perfil inesperado.")
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error: raise KeyboardError("Otra operación NoxArk está en curso.") from error
            self.active()
            self.saved() # refuse surprising existing files/invalid preference
            previous = self.current()
            try:
                if previous != name: self.switch(name)
                self.persist(name)
            except (OSError, KeyboardError) as error:
                # A rejected eval can still have changed an option; check and restore previous map.
                try:
                    self.switch(previous)
                except KeyboardError as restore:
                    raise KeyboardError("No se pudo confirmar la restauración. No bloquees la pantalla; reinicia la sesión para recuperar el mapa guardado.") from restore
                raise KeyboardError("No se guardó el cambio; se conserva la distribución anterior.") from error
            return name
        finally:
            os.close(fd)
