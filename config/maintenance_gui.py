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
        root.pack_start(label("Maintenance center · Super + M · no automatic changes", "subtitle"),False,False,0)
        self.notice = label("Local checks. Online checks are optional.", "muted")
        root.pack_start(self.notice,False,False,0)
        notebook = Gtk.Notebook()
        root.pack_start(notebook,True,True,0)
        self.pages={}
        self.labels={}
        for name in ("Status","Updates","Recovery","Security"):
            scroller=Gtk.ScrolledWindow()
            scroller.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
            page=box(13); page.set_border_width(16); scroller.add(page)
            notebook.append_page(scroller, Gtk.Label(label=name))
            self.pages[name]=page
        self.section("Status","System and storage","system")
        self.pages["Status"].pack_start(button("Refresh local diagnostics", self.refresh),False,False,0)
        self.section("Updates","Package checks","updates")
        self.check_button=button("Check updates and advisories now",self.query,True)
        self.pages["Updates"].pack_start(self.check_button,False,False,0)
        row=Gtk.Box(spacing=12)
        row.pack_start(label("Daily checks while Waybar is open (opt-in)"),True,True,0)
        self.switch=Gtk.Switch(); self.switch.set_active(core.automatic())
        self.switch.connect("notify::active", self.toggle)
        row.pack_end(self.switch,False,False,0)
        self.pages["Updates"].pack_start(row,False,False,0)
        self.pages["Updates"].pack_start(label("This check uses a temporary pacman database. It does not download or install packages.", "muted"),False,False,0)
        self.pages["Updates"].pack_start(button("Review and start full system update…",lambda:self.launch("maintenance-update")),False,False,0)
        self.pages["Updates"].pack_start(button("Read official Arch news",lambda:self.open_link("https://archlinux.org/news/")),False,False,0)
        self.section("Recovery","Snapshots and backups","recovery")
        for text,action in (("Open NoxArk Snapshots","snapshots"),("Check SMART health / firmware…","maintenance-health"),("View local maintenance logs","maintenance-logs")):
            self.pages["Recovery"].pack_start(button(text,lambda a=action:self.launch(a)),False,False,0)
        self.pages["Recovery"].pack_start(label("A snapshot does not protect against disk failure. Configure Restic or an independent encrypted backup separately. No automatic restore or deletion.","muted"),False,False,0)
        self.section("Security","Advisories and services","security")
        self.pages["Security"].pack_start(button("Authentication diagnostics…",lambda:self.launch("auth")),False,False,0)
        self.pages["Security"].pack_start(button("Open NoxArk Firewall",lambda:self.launch("firewall")),False,False,0)
        self.pages["Security"].pack_start(button("Open Mullvad",lambda:self.launch("vpn")),False,False,0)
        self.pages["Security"].pack_start(button("Official Arch security tracker",lambda:self.open_link("https://security.archlinux.org/")),False,False,0)
        self.local={}
        self.refresh()
        GLib.timeout_add_seconds(20,self.refresh_cache)
    def section(self, page,title, key):
        frame=box(8); frame.get_style_context().add_class("card")
        frame.pack_start(label(title,"caption"),False,False,0)
        content=label("Checking…"); content.set_selectable(True)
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
        prefix="Last checked: "+when+("  ·  stale" if stale else "")
        local=self.local
        if local:
            fs=local["fstype"]; failed=local["failed"] or "No failed units in this check"
            self.labels["system"].set_text(f"Kernel: {local['kernel']}\nRoot: {fs}  ·  Free: {local['free']} GiB\n/boot mount: {local['boot']}\n\n{failed[:2500]}")
            self.labels["recovery"].set_text(("Btrfs root: verify the Snapper root configuration before updating." if fs=="btrfs" else "Use a Timeshift mode compatible with your filesystem. Test a backup before updating.")+"\nBoot/EFI may be outside the snapshot. Keep independent client backups.")
        u=core.items(r,"updates"); a=core.items(r,"audit"); n=core.items(r,"news")
        self.labels["updates"].set_text(prefix+"\n"+("Check unavailable." if u is None else f"{len(u)} pending packages.\n"+"\n".join(u[:15])+("\n… full list in check logs." if len(u)>15 else ""))+"\n\nRecent Arch news:\n"+("\n".join(n[:5]) if n is not None else "No data; check the news before updating."))
        sv="\n".join(f"{k}: {v}" for k,v in local.get("services",{}).items())
        self.labels["security"].set_text(prefix+"\n"+("No tracker data." if a is None else f"{len(a)} packages flagged by the tracker.\n"+"\n".join(a[:18]))+"\nThis does not prove the absence of vulnerabilities.\n\n"+sv+"\nVPN: daemon status does not prove traffic protection.")
        return True
    def query(self):
        self.check_button.set_sensitive(False); self.notice.set_text("Checking mirrors and official sources…")
        def work():
            try: rc=core.check()
            except (OSError, ValueError): rc=1
            GLib.idle_add(self.query_done,rc)
        threading.Thread(target=work,daemon=True).start()
    def query_done(self,rc):
        self.check_button.set_sensitive(True)
        self.notice.set_text({0:"Check complete. No packages installed.",1:"Incomplete check: review unavailable data.",3:"A check is already running."}.get(rc,"Check unavailable."))
        self.refresh_cache(); return False
    def toggle(self, switch, *_):
        try:
            core.atomic("automatic.json",bool(switch.get_active()))
            self.notice.set_text("Daily checks enabled during the session." if switch.get_active() else "Daily checks disabled.")
        except OSError:
            self.notice.set_text("Could not save the preference.")
    def launch(self, action):
        try: subprocess.Popen([str(CFG/"nx-ui"),action])
        except OSError: self.notice.set_text("Could not open this feature.")
    def open_link(self,url):
        try: subprocess.Popen(["xdg-open",url],start_new_session=True)
        except OSError: self.notice.set_text("Could not open the link.")

if __name__=="__main__":
    window=Maintenance()
    window.show_all()
    Gtk.main()
