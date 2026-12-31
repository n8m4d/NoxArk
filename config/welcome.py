#!/usr/bin/env python3
"""Local bilingual welcome guide. Navigation only; no privileged actions."""
from pathlib import Path
import sys
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, Pango, GLib
import welcome_state as state
CFG = Path(__file__).resolve().parent

# Buttons only open existing interfaces, not package transactions or privileged commands.
SECTIONS = [
 ("Desktop & shortcuts", "Escritorio y atajos",
  "Super+A: graphical applications (live list) • Super+Q: Kitty • Super+E: Yazi • Super+F: Firefox • Super+C: close window.\nSuper+1–5: switch workspaces; Super+Shift+1–5: move a window. Swipe horizontally with three fingers; natural touchpad scrolling. Super+W: wallpaper; Super+L: lock; Super+X: session menu.\nSuper+Shift+Q opens the emergency terminal. Keyboard layout: NoxArk Keyboard (US International by default). Choose folders and backgrounds for each screen from NoxArk Wallpapers; sign-in changes use graphical administrator authentication.",
  "Super+A: aplicaciones gráficas (lista actualizada) • Super+Q: Kitty • Super+E: Yazi • Super+F: Firefox • Super+C: cerrar ventana.\nSuper+1–5: cambiar escritorio; Super+Shift+1–5: mover ventana. Desliza tres dedos horizontalmente; desplazamiento natural del panel táctil. Super+W: fondo; Super+L: bloquear; Super+X: sesión.\nSuper+Shift+Q abre la terminal de emergencia. Cambia la distribución con NoxArk Keyboard (US International por defecto). Elige carpetas y fondos de cada pantalla con NoxArk Wallpapers; el inicio de sesión pide autenticación gráfica de administrador.",
  [('keyboard','Keyboard','Teclado'),('wallpapers','Wallpapers','Fondos')]),
 ("Packages & toolkits", "Paquetes y herramientas",
  "Search: pacman -Ss NAME. Inspect: pacman -Si NAME. Install from official repositories with sudo pacman -Syu --needed NAME after checking Arch news, backup and proposed changes. \nNever use pacman -Sy alone or partial upgrades. \nNoxArk Toolkits lists optional DarkArc modules; review the plan, then confirm installation in Kitty. Only assess authorized systems.",
  "Busca: pacman -Ss NOMBRE. Consulta: pacman -Si NOMBRE. Instala desde repositorios oficiales con sudo pacman -Syu --needed NOMBRE tras revisar noticias de Arch, respaldo y cambios propuestos. \nNunca uses pacman -Sy por separado ni actualizaciones parciales. \nNoxArk Toolkits muestra módulos opcionales DarkArc: revisa el plan y confirma en Kitty. Audita solo sistemas autorizados.",
  [('toolkit','Open Toolkits','Abrir Toolkits'),('term','Open terminal','Abrir terminal')]),
 ("Updates & hardware", "Actualizaciones y hardware",
  "Super+M opens Maintenance. Check package updates and advisories, read Arch news, confirm recovery and a complete update. \nDaily checks are optional; no unattended privileged updates. \nReview .pacnew files, reboot after saving work and verify kernel, services, VPN and VM drivers. SMART and firmware queries do not install firmware.",
  "Super+M abre Maintenance. Consulta paquetes y alertas, lee noticias de Arch, confirma recuperación y una actualización completa. \nLa revisión diaria es opcional; no hay actualizaciones privilegiadas desatendidas. \nRevisa .pacnew, reinicia tras guardar y verifica kernel, servicios, VPN y controladores de VM. Las consultas SMART y firmware no instalan firmware.",
  [('maintenance','Open Maintenance','Abrir Maintenance')]),
 ("Snapshots & backups", "Snapshots y respaldos",
  "On Btrfs: use Snapper and Btrfs Assistant. On an appropriate non-Btrfs filesystem: use Timeshift. \nCheck configuration and create a test snapshot before updates; test recovery from a spare disk or VM. \nRoot snapshots may exclude /home and /boot/EFI. Store independent encrypted backups of client evidence. No automatic restoration or deletion.",
  "Con Btrfs: usa Snapper y Btrfs Assistant. En un sistema de archivos no Btrfs compatible: usa Timeshift. \nVerifica configuración y crea una instantánea de prueba antes de actualizar; comprueba la recuperación en un disco de prueba o VM. \nLos snapshots raíz pueden excluir /home y /boot/EFI. Conserva respaldos cifrados independientes de evidencias. No hay restauración ni borrado automáticos.",
  [('snapshots','Open Snapshots','Abrir Snapshots'),('guard','Open Guard','Abrir Guard')]),
 ("Network & privacy", "Red y privacidad",
  "NetworkManager manages connections; Bluetooth and Mullvad are optional services. Firewall opens firewall-config or an explicit activation prompt. \nSuper+P or the eye in Waybar hides IP addresses; it does not make traffic anonymous. VPN status and a verified public exit IP are not proof of leak-free traffic. \nGuard isolates files for low-risk tasks, not malware analysis.",
  "NetworkManager gestiona conexiones; Bluetooth y Mullvad son servicios opcionales. Firewall abre firewall-config o una confirmación de activación. \nSuper+P o el ojo de Waybar oculta las IP; no anonimiza el tráfico. El estado VPN y una IP pública verificada no prueban ausencia de fugas. \nGuard aísla archivos para tareas de riesgo bajo, no análisis de malware.",
  [('network','Network','Red'),('firewall','Firewall','Cortafuegos'),('guard','Guard','Guard')]),
 ("Work & lab", "Trabajo y laboratorio",
  "Print: region capture; Super+Print: full capture; save manually in Swappy. Super+Shift+R opens OBS for manual recording. \nOpen Evidence below; find Obsidian, CherryTree and Code - OSS in Wofi. \nVirtualBox is optional via NoxArk Virtualization. Reboot after DKMS/kernel changes; verify modules before booting a VM. VMware is not included.",
  "Print: captura de región; Super+Print: captura completa; guarda manualmente en Swappy. Super+Shift+R abre OBS para grabar manualmente. \nAbre Evidencias aquí; busca Obsidian, CherryTree y Code - OSS en Wofi. \nVirtualBox es opcional desde NoxArk Virtualization. Reinicia tras cambios DKMS/kernel y verifica módulos antes de arrancar una VM. VMware no está incluido.",
  [('evidencias','Evidence','Evidencias'),('obsidian','Obsidian','Obsidian'),('virtualization','Virtualization','Virtualización')]),
]
ALLOWED = {a for _,_,_,_,buttons in SECTIONS for a,_,_ in buttons}

# Keep section labels short in the navigation, and names clear in the detail panel.
NAV = (("Desktop","Escritorio"),("Packages","Paquetes"),("Maintenance","Mantenimiento"),
       ("Recovery","Recuperación"),("Network","Red y privacidad"),("Work & lab","Trabajo y lab"))

def make_label(text, style=None, wrap=True):
    w=Gtk.Label(label=text,xalign=0)
    if wrap:
        w.set_line_wrap(True)
        w.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        w.set_max_width_chars(75)
    if style:w.get_style_context().add_class(style)
    return w

def vbox(spacing=0):return Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=spacing)

def button(text, handler, style=None):
    b=Gtk.Button(label=text)
    if style:b.get_style_context().add_class(style)
    b.connect("clicked",handler)
    return b

class Welcome(Gtk.Window):
    def __init__(self):
        super().__init__(title="NoxArk Welcome")
        self.set_name("noxark-welcome");self.set_default_size(970,610)
        self.set_size_request(640,430);self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("destroy",Gtk.main_quit)
        self.lang=0;self.index=0;self.saving=False
        css=Gtk.CssProvider();css.load_from_path(str(CFG/"welcome.css"))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        outer=vbox(12);outer.set_border_width(18);self.add(outer)
        hero=Gtk.Box(spacing=16);hero.get_style_context().add_class("hero");hero.set_border_width(12)
        outer.pack_start(hero,False,False,0)
        try:
            pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(CFG.parent/"assets/NoxArk.png"),76,76,True)
            hero.pack_start(Gtk.Image.new_from_pixbuf(pix),False,False,0)
        except GLib.Error:
            pass
        headline=vbox(4);hero.pack_start(headline,True,True,0)
        self.eyebrow=make_label("NOXARK   /   START HERE","eyebrow")
        self.title=make_label("Welcome to NoxArk","headline")
        self.intro=make_label("Your cybersecurity workstation","subline")
        for item in (self.eyebrow,self.title,self.intro):headline.pack_start(item,False,False,0)
        language=vbox(9);hero.pack_end(language,False,False,0)
        version=(CFG.parent/"VERSION").read_text().strip()
        language.pack_start(make_label(version,"version",False),False,False,0)
        langs=Gtk.Box(spacing=4)
        self.lang_buttons=[]
        for code,name in ((0,"EN"),(1,"ES")):
            b=button(name,lambda _,c=code:self.set_language(c),"lang")
            b.set_tooltip_text("English" if not code else "Español")
            langs.pack_start(b,True,True,0);self.lang_buttons.append(b)
        language.pack_start(langs,False,False,0)

        columns=Gtk.Box(spacing=14);outer.pack_start(columns,True,True,0)
        nav_scroll=Gtk.ScrolledWindow();nav_scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        nav_scroll.set_size_request(204,-1)
        side=vbox(5);side.set_border_width(7);side.get_style_context().add_class("sidebar")
        self.contents_heading=make_label("EXPLORE","eyebrow");side.pack_start(self.contents_heading,False,False,5)
        self.nav_buttons=[]
        for idx in range(len(SECTIONS)):
            b=button("",lambda _,i=idx:self.select(i),"nav")
            b.set_alignment(0.0,0.5);b.set_relief(Gtk.ReliefStyle.NONE)
            self.nav_buttons.append(b);side.pack_start(b,False,False,0)
        nav_scroll.add(side);columns.pack_start(nav_scroll,False,False,0)

        detail=Gtk.ScrolledWindow();detail.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        columns.pack_start(detail,True,True,0)
        self.panel=vbox(14);self.panel.set_border_width(20);self.panel.get_style_context().add_class("panel")
        detail.add(self.panel);self.detail=detail

        footer=vbox(3);footer.get_style_context().add_class("footer");outer.pack_end(footer,False,False,0)
        row=Gtk.Box(spacing=10);footer.pack_start(row,False,False,0)
        self.no_start=Gtk.CheckButton(label="Don't show at startup")
        self.no_start.set_active(state.hidden());self.no_start.connect("toggled",self.toggle_start)
        row.pack_start(self.no_start,True,True,0)
        self.prev=button("Back",lambda _:self.select(max(0,self.index-1)),"secondary")
        self.next=button("Next",lambda _:self.select(min(len(SECTIONS)-1,self.index+1)),"secondary")
        self.close=button("Close",lambda _:self.destroy(),"primary")
        for b in (self.prev,self.next,self.close):row.pack_start(b,False,False,0)
        self.status=make_label("","footnote");footer.pack_start(self.status,False,False,0)
        self.set_language(0)

    def msg(self,en,es):return es if self.lang else en
    def base_status(self):
        return self.msg("Open again anytime: Super+A → NoxArk Welcome. Buttons open apps; changes need confirmation there.",
                        "Ábrelo cuando quieras: Super+A → NoxArk Welcome. Los botones abren apps; confirma los cambios allí.")
    def set_language(self,lang):
        self.lang=lang
        self.set_title(self.msg("NoxArk Welcome","NoxArk Bienvenida"))
        self.eyebrow.set_text(self.msg("NOXARK   /   START HERE","NOXARK   /   COMIENZA AQUÍ"))
        self.title.set_text(self.msg("Welcome to NoxArk","Bienvenido a NoxArk"))
        self.intro.set_text(self.msg("Your cybersecurity workstation","Tu estación de ciberseguridad"))
        self.contents_heading.set_text(self.msg("EXPLORE","EXPLORA"))
        self.prev.set_label(self.msg("Back","Atrás"));self.next.set_label(self.msg("Next","Siguiente"));self.close.set_label(self.msg("Close","Cerrar"))
        self.no_start.set_label(self.msg("Don't show at startup","No mostrar al iniciar"))
        for idx,b in enumerate(self.lang_buttons):
            ctx=b.get_style_context()
            (ctx.add_class if idx==lang else ctx.remove_class)("active")
        for idx,b in enumerate(self.nav_buttons):b.set_label(f"{idx+1:02d}  {NAV[idx][lang]}")
        self.status.set_text(self.base_status())
        self.select(self.index)
    def select(self,index):
        self.index=index
        for i,b in enumerate(self.nav_buttons):
            ctx=b.get_style_context()
            (ctx.add_class if i==index else ctx.remove_class)("active")
        for child in self.panel.get_children():self.panel.remove(child)
        en,es,body_en,body_es,actions=SECTIONS[index]
        self.panel.pack_start(make_label(self.msg(f"GUIDE  {index+1:02d} / 06",f"GUÍA  {index+1:02d} / 06"),"eyebrow"),False,False,0)
        self.panel.pack_start(make_label(self.msg(en,es),"section-title"),False,False,0)
        for paragraph in self.msg(body_en,body_es).splitlines():
            para=make_label(paragraph.strip(),"body-text")
            para.set_selectable(True);self.panel.pack_start(para,False,False,0)
        self.panel.pack_start(make_label(self.msg("QUICK ACCESS","ACCESOS DIRECTOS"),"access-label"),False,False,2)
        links=Gtk.FlowBox();links.set_selection_mode(Gtk.SelectionMode.NONE)
        links.set_column_spacing(6);links.set_row_spacing(6);links.set_max_children_per_line(3)
        for action,en,es in actions:
            b=button(self.msg(en,es),lambda _,a=action:self.launch(a),"quick")
            links.add(b)
        self.panel.pack_start(links,False,False,0);self.panel.show_all()
        self.detail.get_vadjustment().set_value(0)
        self.prev.set_sensitive(index>0);self.next.set_sensitive(index<len(SECTIONS)-1)
    def toggle_start(self,widget):
        if self.saving:return
        requested=widget.get_active()
        try:
            state.set_hidden(requested)
            self.status.set_text(self.msg("Startup preference saved. ","Preferencia de inicio guardada. ")+self.base_status())
        except OSError:
            self.saving=True
            widget.set_active(state.hidden())
            self.saving=False
            self.status.set_text(self.msg("Could not save preference. Please check your user state directory.","No se pudo guardar. Revisa el directorio de estado del usuario."))
    def launch(self,action):
        if action in ALLOWED:
            try:subprocess.Popen([str(CFG/"nx-ui"),action])
            except OSError:self.status.set_text(self.msg("Could not open this feature.","No se pudo abrir esta función."))

def main():
    args=sys.argv[1:]
    if args not in ([],["--first"]):return 2
    # Preview.6 used a seen-once marker, not an opt-out. Do not treat it as consent.
    if args==["--first"] and state.hidden():return 0
    ok,_=Gtk.init_check()
    if not ok:return 1
    window=Welcome();window.show_all();Gtk.main()
    return 0
if __name__=="__main__":sys.exit(main())
