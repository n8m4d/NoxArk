#!/usr/bin/env python3
"""NoxArk Maintenance: GTK3 front end, no privileged operation without terminal consent."""
from pathlib import Path
import os
import subprocess
import threading
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
import maintenance_core as core

CFG = Path(__file__).resolve().parent

def label(text, style=None):
    item = Gtk.Label(label=text, xalign=0)
    item.set_line_wrap(True)
    if style:
        item.get_style_context().add_class(style)
    return item

def button(text, fn, primary=False):
    b = Gtk.Button(label=text)
    if primary:
        b.get_style_context().add_class("primary")
    b.connect("clicked", lambda *_: fn())
    return b

def box(spacing=10):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)

class Maintenance(Gtk.Window):
    def __init__(self):
        super().__init__(title="NoxArk Maintenance")
        self.set_default_size(790, 590)
        self.set_size_request(560, 430)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("destroy", Gtk.main_quit)
        provider = Gtk.CssProvider()
        provider.load_from_path(str(CFG/"maintenance.css"))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        root = box(12); root.set_border_width(18); self.add(root)
        root.pack_start(label("NOXARK  /  MAINTENANCE", "title"), False, False, 0)
        root.pack_start(label("Centro de mantenimiento · Super + M · sin cambios automáticos", "subtitle"),False,False,0)
        self.notice = label("Consultas locales. La revisión en línea es voluntaria.", "muted")
        root.pack_start(self.notice,False,False,0)
        notebook = Gtk.Notebook()
        root.pack_start(notebook,True,True,0)
        self.pages={}
        self.labels={}
        for name in ("Estado","Actualizaciones","Recuperación","Seguridad"):
            scroller=Gtk.ScrolledWindow()
            scroller.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
            page=box(13); page.set_border_width(16); scroller.add(page)
            notebook.append_page(scroller, Gtk.Label(label=name))
            self.pages[name]=page
        self.section("Estado","Sistema y almacenamiento","system")
        self.pages["Estado"].pack_start(button("Actualizar diagnóstico local", self.refresh),False,False,0)
        self.section("Actualizaciones","Consulta de paquetes","updates")
        self.check_button=button("Consultar actualizaciones y avisos ahora",self.query,True)
        self.pages["Actualizaciones"].pack_start(self.check_button,False,False,0)
        row=Gtk.Box(spacing=12)
        row.pack_start(label("Revisión diaria mientras Waybar esté abierta (opt-in)"),True,True,0)
        self.switch=Gtk.Switch(); self.switch.set_active(core.automatic())
        self.switch.connect("notify::active", self.toggle)
        row.pack_end(self.switch,False,False,0)
        self.pages["Actualizaciones"].pack_start(row,False,False,0)
        self.pages["Actualizaciones"].pack_start(label("La consulta utiliza una base temporal de pacman. No descarga ni instala paquetes.", "muted"),False,False,0)
        self.pages["Actualizaciones"].pack_start(button("Revisar e iniciar actualización completa…",lambda:self.launch("maintenance-update")),False,False,0)
        self.pages["Actualizaciones"].pack_start(button("Leer avisos oficiales de Arch",lambda:self.open_link("https://archlinux.org/news/")),False,False,0)
        self.section("Recuperación","Snapshots y respaldos","recovery")
        for text,action in (("Abrir NoxArk Snapshots","snapshots"),("Consultar salud SMART / firmware…","maintenance-health"),("Ver registros locales de mantenimiento","maintenance-logs")):
            self.pages["Recuperación"].pack_start(button(text,lambda a=action:self.launch(a)),False,False,0)
        self.pages["Recuperación"].pack_start(label("Un snapshot no protege contra pérdida del disco. Restic o una copia cifrada externa debe configurarse aparte. Nunca se restaura ni elimina automáticamente.","muted"),False,False,0)
        self.section("Seguridad","Avisos y servicios","security")
        self.pages["Seguridad"].pack_start(button("Diagnóstico de autenticación…",lambda:self.launch("auth")),False,False,0)
        self.pages["Seguridad"].pack_start(button("Abrir NoxArk Firewall",lambda:self.launch("firewall")),False,False,0)
        self.pages["Seguridad"].pack_start(button("Abrir Mullvad",lambda:self.launch("vpn")),False,False,0)
        self.pages["Seguridad"].pack_start(button("Rastreador oficial de Arch",lambda:self.open_link("https://security.archlinux.org/")),False,False,0)
        self.local={}
        self.refresh()
        GLib.timeout_add_seconds(20,self.refresh_cache)
    def section(self, page,title, key):
        frame=box(8); frame.get_style_context().add_class("card")
        frame.pack_start(label(title,"caption"),False,False,0)
        content=label("Consultando…"); content.set_selectable(True)
        frame.pack_start(content,False,False,0); self.labels[key]=content
        self.pages[page].pack_start(frame,False,False,0)
    def refresh(self):
        def work():
            try: result=core.local_status()
            except OSError: result={}
            GLib.idle_add(self.set_local,result)
        threading.Thread(target=work,daemon=True).start()
        self.refresh_cache()
    def set_local(self, status):
        self.local=status
        self.refresh_cache()
        return False
    def refresh_cache(self):
        r, when, stale=core.describe_result()
        prefix="Última consulta: "+when+("  ·  no vigente" if stale else "")
        local=self.local
        if local:
            fs=local["fstype"]; failed=local["failed"] or "Sin unidades fallidas en la consulta"
            self.labels["system"].set_text(f"Kernel: {local['kernel']}\nRaíz: {fs}  ·  Libre: {local['free']} GiB\nMontaje /boot: {local['boot']}\n\n{failed[:2500]}")
            self.labels["recovery"].set_text(("Raíz Btrfs: verifica la configuración root de Snapper antes de actualizar." if fs=="btrfs" else "Usa Timeshift en modo compatible con tu filesystem. Crea un respaldo de prueba antes de actualizar.")+"\nEl arranque/EFI puede estar fuera del snapshot. Las copias de clientes son independientes.")
        u=core.items(r,"updates"); a=core.items(r,"audit"); n=core.items(r,"news")
        self.labels["updates"].set_text(prefix+"\n"+("Consulta no disponible." if u is None else f"{len(u)} paquetes pendientes.\n"+"\n".join(u[:15])+("\n… lista completa en registros de consulta." if len(u)>15 else ""))+"\n\nAvisos recientes de Arch:\n"+("\n".join(n[:5]) if n is not None else "Sin datos; revisa noticias antes de actualizar."))
        sv="\n".join(f"{k}: {v}" for k,v in local.get("services",{}).items())
        self.labels["security"].set_text(prefix+"\n"+("Sin datos del rastreador." if a is None else f"{len(a)} paquetes señalados por el rastreador.\n"+"\n".join(a[:18]))+"\nNo demuestra ausencia de vulnerabilidades.\n\n"+sv+"\nVPN: estado del daemon no prueba protección del tráfico.")
        return True
    def query(self):
        self.check_button.set_sensitive(False); self.notice.set_text("Consultando mirrors y fuentes oficiales…")
        def work():
            try: rc=core.check()
            except (OSError, ValueError): rc=1
            GLib.idle_add(self.query_done,rc)
        threading.Thread(target=work,daemon=True).start()
    def query_done(self,rc):
        self.check_button.set_sensitive(True)
        self.notice.set_text({0:"Consulta completada. No se instalaron paquetes.",1:"Consulta incompleta: revisa datos sin disponibilidad.",3:"Ya hay una consulta en curso."}.get(rc,"Consulta no disponible."))
        self.refresh_cache(); return False
    def toggle(self, switch, *_):
        try:
            core.atomic("automatic.json",bool(switch.get_active()))
            self.notice.set_text("Revisión diaria habilitada durante la sesión." if switch.get_active() else "Revisión diaria desactivada.")
        except OSError:
            self.notice.set_text("No se pudo guardar la preferencia.")
    def launch(self, action):
        try: subprocess.Popen([str(CFG/"nx-ui"),action])
        except OSError: self.notice.set_text("No se pudo abrir esta función.")
    def open_link(self,url):
        try: subprocess.Popen(["xdg-open",url],start_new_session=True)
        except OSError: self.notice.set_text("No se pudo abrir el enlace.")

if __name__=="__main__":
    window=Maintenance()
    window.show_all()
    Gtk.main()
