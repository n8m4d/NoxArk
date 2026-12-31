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
        box.pack_start(label("Virtual machines · local lab · do not run hypervisors concurrently","subtitle"),False,False,0)
        tabs=Gtk.Notebook();box.pack_start(tabs,True,True,0)
        self.status=label("Checking…");self.status.set_selectable(True)
        for title in ("Diagnostics","VirtualBox"):
            scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
            page=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);page.set_border_width(14);scroll.add(page);tabs.append_page(scroll,Gtk.Label(label=title))
            if title=="Diagnostics":
                page.pack_start(self.status,False,False,0)
                page.pack_start(button("Refresh diagnostics",self.refresh),False,False,0)
            elif title=="VirtualBox":
                page.pack_start(label("Install from Core/Extra with DKMS, installed kernel headers and Guest Additions ISO.","caption"),False,False,0)
                for title,action in (("View installation plan","vbox-plan"),("Install VirtualBox and dependencies…","vbox-install"),("Enable optional USB access…","vbox-usb")):
                    page.pack_start(button(title,lambda a=action:self.term(a)),False,False,0)
                page.pack_start(button("Open VirtualBox",lambda:self.launch("virtualbox")),False,False,0)
                page.pack_start(label("Reboot after installing or updating the kernel. No proprietary Extension Pack, vboxweb activation or Secure Boot changes.","muted"),False,False,0)
        self.notice=label("Installation and services require confirmation. No virtual machines are created or started.","muted");box.pack_start(self.notice,False,False,0)
        self.refresh()
    def refresh(self):
        def work():
            try:
                r=subprocess.run([str(STORE/"noxarkctl"),"virtualization-status"],capture_output=True,text=True,timeout=30)
                out=r.stdout if r.returncode==0 else "Incomplete diagnostics. Check the NoxArk controller."
            except (OSError,subprocess.SubprocessError):out="Controller unavailable."
            GLib.idle_add(self.done,out)
        threading.Thread(target=work,daemon=True).start()
    def done(self,out):self.status.set_text(out[:5000]);return False
    def launch(self,action):
        if action != "virtualbox":return
        try:subprocess.Popen([str(CFG/"nx-ui"),action])
        except OSError:self.notice.set_text("Could not open the application.")
    def term(self,action):
        try:subprocess.Popen([str(CFG/"nx-ui"),"virt-terminal",action])
        except OSError:self.notice.set_text("Could not open Kitty.")
if __name__=="__main__":
    app=Virtualization();app.show_all();Gtk.main()
