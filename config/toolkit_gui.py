#!/usr/bin/env python3
"""Inventory and voluntary installation of the existing DarkArc modules, no tools executed."""
from pathlib import Path
import subprocess
import threading
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,Gdk,GLib
CFG=Path(__file__).resolve().parent
GROUPS={
    "audit30":"Audit30 · 30 herramientas esenciales",
    "audit70":"Audit70 · 70 herramientas adicionales",
    "darkarc-network":"Red y análisis de tráfico",
    "darkarc-audit":"Auditoría autorizada",
    "darkarc-wireless":"Redes inalámbricas propias/laboratorio",
    "darkarc-forensics":"Análisis forense",
}
def read_manifest(path):
    entries=[]
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):continue
        suite,category,repo,pkg,version=line.split("\t")
        if suite not in ("audit30","audit70") or category not in ("network","audit","wireless","forensics") or repo not in ("core","extra"):
            raise ValueError("Inventario no válido")
        entries.append((suite,category,pkg))
    return entries
def select(entries,group):
    if group not in GROUPS:raise ValueError("Módulo no válido")
    return sorted({p for s,c,p in entries if s==group or "darkarc-"+c==group})
def installed():
    try:
        r=subprocess.run(["pacman","-Qq"],capture_output=True,text=True,timeout=12)
        return set(r.stdout.splitlines()) if r.returncode==0 else None
    except (OSError,subprocess.SubprocessError):return None
def button(label,callback):
    b=Gtk.Button(label=label);b.connect("clicked",lambda *_:callback());return b
class Toolkit(Gtk.Window):
    def __init__(self):
        super().__init__(title="NoxArk Toolkits")
        self.set_default_size(760,590);self.set_size_request(520,400);self.connect("destroy",Gtk.main_quit)
        self.entries=read_manifest(CFG/"toolkit.tsv");self.installed=None
        css=Gtk.CssProvider();css.load_from_path(str(CFG/"maintenance.css"))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);box.set_border_width(18);self.add(box)
        head=Gtk.Label(label="NOXARK / TOOLKITS",xalign=0);head.get_style_context().add_class("title");box.pack_start(head,False,False,0)
        sub=Gtk.Label(label="100 herramientas DarkArc · módulos de instalación voluntaria",xalign=0);sub.get_style_context().add_class("subtitle");sub.set_line_wrap(True);box.pack_start(sub,False,False,0)
        self.combo=Gtk.ComboBoxText()
        for k,v in GROUPS.items():self.combo.append(k,v)
        self.combo.set_active(0);self.combo.connect("changed",lambda *_:self.populate());box.pack_start(self.combo,False,False,0)
        self.summary=Gtk.Label(xalign=0);box.pack_start(self.summary,False,False,0)
        self.list=Gtk.ListStore(str,str)
        tree=Gtk.TreeView(model=self.list)
        for idx,title in enumerate(("Paquete","Estado")):
            tree.append_column(Gtk.TreeViewColumn(title,Gtk.CellRendererText(),text=idx))
        scroll=Gtk.ScrolledWindow();scroll.add(tree);box.pack_start(scroll,True,True,0)
        row=Gtk.Box(spacing=8)
        row.pack_start(button("Actualizar inventario",self.refresh),True,True,0)
        row.pack_start(button("Consultar plan",lambda:self.launch("plan")),True,True,0)
        row.pack_start(button("Instalar módulo…",lambda:self.launch("install")),True,True,0)
        box.pack_start(row,False,False,0)
        warn=Gtk.Label(label="Solo para sistemas propios o con autorización. Instalar no ejecuta escaneos ni ataques. Las aplicaciones gráficas aparecen en Wofi; las demás son de terminal.",xalign=0);warn.set_line_wrap(True);warn.get_style_context().add_class("muted");box.pack_start(warn,False,False,0)
        self.populate();self.refresh()
    def populate(self):
        group=self.combo.get_active_id()
        if not group:return
        pkgs=select(self.entries,group);self.list.clear()
        for pkg in pkgs:
            self.list.append((pkg,"Sin comprobar" if self.installed is None else "Instalado" if pkg in self.installed else "Pendiente"))
        self.summary.set_text(f"{len(pkgs)} paquetes" if self.installed is None else f"{sum(p in self.installed for p in pkgs)} de {len(pkgs)} instalados")
    def refresh(self):
        def work():GLib.idle_add(self.done,installed())
        threading.Thread(target=work,daemon=True).start()
    def done(self,values):self.installed=values;self.populate();return False
    def launch(self,action):
        group=self.combo.get_active_id()
        if group in GROUPS and action in ("plan","install"):
            try:subprocess.Popen([str(CFG/"nx-ui"),"toolkit-"+action,group])
            except OSError:self.summary.set_text("No se pudo abrir la terminal.")
if __name__=="__main__":
    app=Toolkit();app.show_all();Gtk.main()
