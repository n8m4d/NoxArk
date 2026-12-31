#!/usr/bin/env python3
"""Local bilingual first-run guide. Navigation only; no privileged actions."""
import os
from pathlib import Path
import sys
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk
CFG = Path(__file__).resolve().parent

# Buttons only open existing interfaces, not package transactions or privileged commands.
SECTIONS = [
 ("Desktop & shortcuts", "Escritorio y atajos",
  "Super+A: Wofi applications • Super+Q: Kitty • Super+E: Yazi • Super+F: Firefox • Super+C: close window.\nSuper+1–5: switch workspaces; Super+Shift+1–5: move a window. Swipe horizontally with three fingers; natural touchpad scrolling. Super+W: wallpaper; Super+L: lock; Super+X: session menu.\nSuper+Shift+Q opens the emergency terminal. Keyboard layout: NoxArk Keyboard from Wofi (US International by default).",
  "Super+A: aplicaciones Wofi • Super+Q: Kitty • Super+E: Yazi • Super+F: Firefox • Super+C: cerrar ventana.\nSuper+1–5: cambiar escritorio; Super+Shift+1–5: mover ventana. Desliza tres dedos horizontalmente; desplazamiento natural del panel táctil. Super+W: fondo; Super+L: bloquear; Super+X: sesión.\nSuper+Shift+Q abre la terminal de emergencia. Cambia la distribución con NoxArk Keyboard desde Wofi (US International por defecto).",
  [('keyboard','Keyboard','Teclado')]),
 ("Packages & toolkits", "Paquetes y herramientas",
  "Search: pacman -Ss NAME. Inspect: pacman -Si NAME. Install from official repositories with sudo pacman -Syu --needed NAME after checking Arch news, backup and proposed changes. Never use pacman -Sy alone or partial upgrades. NoxArk Toolkits lists optional DarkArc modules; review the plan, then confirm installation in Kitty. Only assess authorized systems.",
  "Busca: pacman -Ss NOMBRE. Consulta: pacman -Si NOMBRE. Instala desde repositorios oficiales con sudo pacman -Syu --needed NOMBRE tras revisar noticias de Arch, respaldo y cambios propuestos. Nunca uses pacman -Sy por separado ni actualizaciones parciales. NoxArk Toolkits muestra módulos opcionales DarkArc: revisa el plan y confirma en Kitty. Audita solo sistemas autorizados.",
  [('toolkit','Open Toolkits','Abrir Toolkits'),('term','Open terminal','Abrir terminal')]),
 ("Updates & hardware", "Actualizaciones y hardware",
  "Super+M opens Maintenance. Check package updates and advisories, read Arch news, confirm recovery and a complete update. Daily checks are optional; no unattended privileged updates. Review .pacnew files, reboot after saving work and verify kernel, services, VPN and VM drivers. SMART and firmware queries do not install firmware.",
  "Super+M abre Maintenance. Consulta paquetes y alertas, lee noticias de Arch, confirma recuperación y una actualización completa. La revisión diaria es opcional; no hay actualizaciones privilegiadas desatendidas. Revisa .pacnew, reinicia tras guardar y verifica kernel, servicios, VPN y controladores de VM. Las consultas SMART y firmware no instalan firmware.",
  [('maintenance','Open Maintenance','Abrir Maintenance')]),
 ("Snapshots & backups", "Snapshots y respaldos",
  "On Btrfs: use Snapper and Btrfs Assistant. On an appropriate non-Btrfs filesystem: use Timeshift. Check configuration and create a test snapshot before updates; test recovery from a spare disk or VM. Root snapshots may exclude /home and /boot/EFI. Store independent encrypted backups of client evidence. No automatic restoration or deletion.",
  "Con Btrfs: usa Snapper y Btrfs Assistant. En un sistema de archivos no Btrfs compatible: usa Timeshift. Verifica configuración y crea una instantánea de prueba antes de actualizar; comprueba la recuperación en un disco de prueba o VM. Los snapshots raíz pueden excluir /home y /boot/EFI. Conserva respaldos cifrados independientes de evidencias. No hay restauración ni borrado automáticos.",
  [('snapshots','Open Snapshots','Abrir Snapshots'),('guard','Open Guard','Abrir Guard')]),
 ("Network & privacy", "Red y privacidad",
  "NetworkManager manages connections; Bluetooth and Mullvad are optional services. Firewall opens firewall-config or an explicit activation prompt. Super+P or the eye in Waybar hides IP addresses; it does not make traffic anonymous. VPN status and a verified public exit IP are not proof of leak-free traffic. Guard isolates files for low-risk tasks, not malware analysis.",
  "NetworkManager gestiona conexiones; Bluetooth y Mullvad son servicios opcionales. Firewall abre firewall-config o una confirmación de activación. Super+P o el ojo de Waybar oculta las IP; no anonimiza el tráfico. El estado VPN y una IP pública verificada no prueban ausencia de fugas. Guard aísla archivos para tareas de riesgo bajo, no análisis de malware.",
  [('network','Network','Red'),('firewall','Firewall','Cortafuegos'),('guard','Guard','Guard')]),
 ("Work & lab", "Trabajo y laboratorio",
  "Print: region capture; Super+Print: full capture; save manually in Swappy. Super+Shift+R opens OBS for manual recording. Find Evidence, Obsidian, CherryTree and Code - OSS in Wofi. VirtualBox is optional via NoxArk Virtualization. Reboot after DKMS/kernel changes; verify modules before booting a VM. VMware is not included.",
  "Print: captura de región; Super+Print: captura completa; guarda manualmente en Swappy. Super+Shift+R abre OBS para grabar manualmente. Busca Evidence, Obsidian, CherryTree y Code - OSS en Wofi. VirtualBox es opcional desde NoxArk Virtualization. Reinicia tras cambios DKMS/kernel y verifica módulos antes de arrancar una VM. VMware no está incluido.",
  [('evidencias','Evidence','Evidencias'),('obsidian','Obsidian','Obsidian'),('virtualization','Virtualization','Virtualización')]),
]
ALLOWED = {a for _,_,_,_,buttons in SECTIONS for a,_,_ in buttons}

def first_marker():
    return Path(os.environ.get("XDG_STATE_HOME", Path.home()/".local/state"))/"noxark"/"welcome-seen-v1"

def mark_seen():
    path=first_marker()
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if path.parent.is_symlink(): return
        fd=os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
        os.close(fd)
    except OSError:
        pass

def label(text, style=None):
    w=Gtk.Label(label=text,xalign=0)
    w.set_line_wrap(True)
    if style: w.get_style_context().add_class(style)
    return w

class Welcome(Gtk.Window):
    def __init__(self):
        super().__init__(title="NoxArk Welcome")
        self.set_default_size(840,610)
        self.set_size_request(520,400)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("destroy",Gtk.main_quit)
        css=Gtk.CssProvider(); css.load_from_path(str(CFG/"maintenance.css"))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12); self.outer.set_border_width(18); self.add(self.outer)
        head=Gtk.Box(spacing=10); self.outer.pack_start(head,False,False,0)
        self.title=label("NOXARK / WELCOME","title"); head.pack_start(self.title,True,True,0)
        for code, name in ((0,"English"),(1,"Español")):
            b=Gtk.Button(label=name); b.connect("clicked",lambda _,c=code:self.render(c)); head.pack_start(b,False,False,0)
        self.intro=label("","subtitle"); self.outer.pack_start(self.intro,False,False,0)
        self.sections=Gtk.Notebook(); self.sections.set_scrollable(True); self.outer.pack_start(self.sections,True,True,0)
        self.status=label("","muted"); self.outer.pack_start(self.status,False,False,0)
        self.close=Gtk.Button(label="Close"); self.close.connect("clicked",lambda _:self.destroy()); self.outer.pack_end(self.close,False,False,0)
        self.render(0)
    def render(self,lang):
        old=max(0,self.sections.get_current_page())
        while self.sections.get_n_pages(): self.sections.remove_page(0)
        self.title.set_text("NOXARK / BIENVENIDA" if lang else "NOXARK / WELCOME")
        self.set_title("NoxArk Bienvenida" if lang else "NoxArk Welcome")
        version=(CFG.parent/"VERSION").read_text().strip()
        self.intro.set_text(version+(" · Guía local · Reabre desde Super+A → NoxArk Welcome" if lang else " · Local guide · Reopen from Super+A → NoxArk Welcome"))
        self.close.set_label("Cerrar" if lang else "Close")
        self.status.set_text("Los botones solo abren interfaces; confirma los cambios allí." if lang else "Buttons open interfaces only; confirm changes there.")
        for row in SECTIONS:
            page=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16);page.set_border_width(18)
            page.pack_start(label(row[lang],"caption"),False,False,0)
            text=label(row[2+lang]);text.set_selectable(True);page.pack_start(text,False,False,0)
            buttons=Gtk.FlowBox();buttons.set_selection_mode(Gtk.SelectionMode.NONE);buttons.set_max_children_per_line(3)
            for action,en,es in row[4]:
                b=Gtk.Button(label=es if lang else en);b.connect("clicked",lambda _,a=action:self.launch(a));buttons.add(b)
            page.pack_start(buttons,False,False,0)
            scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);scroll.add(page)
            self.sections.append_page(scroll,Gtk.Label(label=row[lang]))
        self.sections.show_all(); self.sections.set_current_page(old)
    def launch(self,action):
        if action in ALLOWED:
            try: subprocess.Popen([str(CFG/"nx-ui"),action])
            except OSError: self.status.set_text("Could not open this feature / No se pudo abrir esta función.")

def main():
    if sys.argv[1:]==["--first"] and first_marker().exists(): return 0
    ok,_=Gtk.init_check()
    if not ok:return 1
    window=Welcome()
    window.connect("map-event",lambda *_:(mark_seen(),False)[1])
    window.show_all(); Gtk.main()
    return 0
if __name__=="__main__": sys.exit(main())
