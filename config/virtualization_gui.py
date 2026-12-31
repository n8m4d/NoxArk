#!/usr/bin/env python3
"""Local VM host diagnostics and explicitly confirmed setup, never auto-start a guest."""
from pathlib import Path
import os
import subprocess
import threading
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,Gdk,GLib
CFG=Path(__file__).resolve().parent
STORE=Path(os.environ.get("XDG_DATA_HOME",str(Path.home()/".local/share")))/"noxark"
def label(s,style=None):
    w=Gtk.Label(label=s,xalign=0);w.set_line_wrap(True)
    if style:w.get_style_context().add_class(style)
    return w
def button(s,cb):
    b=Gtk.Button(label=s);b.connect("clicked",lambda *_:cb());return b
class Virtualization(Gtk.Window):
    def __init__(self):
        super().__init__(title="NoxArk Virtualization");self.set_default_size(810,620);self.set_size_request(560,440);self.connect("destroy",Gtk.main_quit)
        css=Gtk.CssProvider();css.load_from_path(str(CFG/"maintenance.css"))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=11);box.set_border_width(18);self.add(box)
        box.pack_start(label("NOXARK / VIRTUALIZATION","title"),False,False,0)
        box.pack_start(label("Máquinas virtuales · laboratorio local · no ejecutar hipervisores simultáneamente","subtitle"),False,False,0)
        tabs=Gtk.Notebook();box.pack_start(tabs,True,True,0)
        self.status=label("Consultando…");self.status.set_selectable(True)
        for title in ("Diagnóstico","VirtualBox"):
            scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
            page=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);page.set_border_width(14);scroll.add(page);tabs.append_page(scroll,Gtk.Label(label=title))
            if title=="Diagnóstico":
                page.pack_start(self.status,False,False,0)
                page.pack_start(button("Actualizar diagnóstico",self.refresh),False,False,0)
            elif title=="VirtualBox":
                page.pack_start(label("Instalación desde Core/Extra con DKMS, headers del kernel instalado y Guest Additions ISO.","caption"),False,False,0)
                for title,action in (("Consultar plan","vbox-plan"),("Instalar VirtualBox y dependencias…","vbox-install"),("Habilitar acceso USB opcional…","vbox-usb")):
                    page.pack_start(button(title,lambda a=action:self.term(a)),False,False,0)
                page.pack_start(button("Abrir VirtualBox",lambda:self.launch("virtualbox")),False,False,0)
                page.pack_start(label("Reinicia tras instalar o actualizar kernel. No se instala Extension Pack propietario; no se habilita vboxweb ni se cambia Secure Boot.","muted"),False,False,0)
        self.notice=label("Las instalaciones y servicios piden confirmación. No se crean ni arrancan máquinas virtuales.","muted");box.pack_start(self.notice,False,False,0)
        self.refresh()
    def refresh(self):
        def work():
            try:
                r=subprocess.run([str(STORE/"noxarkctl"),"virtualization-status"],capture_output=True,text=True,timeout=30)
                out=r.stdout if r.returncode==0 else "Diagnóstico incompleto. Comprueba el controlador NoxArk."
            except (OSError,subprocess.SubprocessError):out="Controlador no disponible."
            GLib.idle_add(self.done,out)
        threading.Thread(target=work,daemon=True).start()
    def done(self,out):self.status.set_text(out[:5000]);return False
    def launch(self,action):
        if action != "virtualbox":return
        try:subprocess.Popen([str(CFG/"nx-ui"),action])
        except OSError:self.notice.set_text("No se pudo abrir el programa.")
    def term(self,action):
        try:subprocess.Popen([str(CFG/"nx-ui"),"virt-terminal",action])
        except OSError:self.notice.set_text("No se pudo abrir Kitty.")
if __name__=="__main__":
    app=Virtualization();app.show_all();Gtk.main()
