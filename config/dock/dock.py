import gi
gi.require_version("Gdk", "3.0")
import os
import subprocess
from pathlib import Path
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, GtkLayerShell as Layer, Gdk, GLib

icons = Path(os.environ["NOXARK_HOME"]) / "assets/icons"
items = [
 ("layout-grid","menu","Applications","#b78aff"),
 ("terminal","term","Kitty · Fastfetch","#00e5ff"),
 ("folder","files","Yazi","#ffc66b"),
 ("globe","web","Firefox","#66aaff"),
 ("code-xml","code","Code - OSS","#b78aff"),
 ("notebook-pen","notes","Notes","#67e9b4"),
 ("settings-2","audio","Audio","#93a1b9")]
win = Gtk.Window()
Layer.init_for_window(win)
Layer.set_layer(win, Layer.Layer.TOP)
Layer.set_anchor(win, Layer.Edge.BOTTOM, True)
Layer.set_exclusive_zone(win, -1)
win.set_visual(win.get_screen().get_rgba_visual())
box = Gtk.Box(spacing=9, name="dock")
wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
wrap.add(box)
strip = Gtk.Box()
strip.set_size_request(445, 5)
wrap.add(strip)
win.add(wrap)
css = """
window {background:transparent;}
#dock {background:rgba(9,12,20,.97);border:1px solid #343b50;border-radius:20px;padding:9px 13px;margin:0 0 14px;}
button {background-image:none;min-width:46px;min-height:46px;padding:0;border-radius:13px;box-shadow:none;}
tooltip {font-family:"CaskaydiaMono Nerd Font",monospace;font-size:14px;font-weight:600;color:#e6edf7;}
button:hover {border-color:#00e5ff;background-color:#163440;}
"""
for i,(icon,cmd,label,color) in enumerate(items):
    if i in (1,6):
        box.add(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
    btn = Gtk.Button(name=cmd)
    btn.set_tooltip_text(label)
    btn.set_image(Gtk.Image.new_from_file(str(icons/(icon+".svg"))))
    btn.connect("clicked", lambda _, action=cmd: subprocess.Popen(["nx-ui",action]))
    css += f"#{cmd} {{background-color:alpha({color},0.09);border:1px solid alpha({color},0.23);}}"
    box.add(btn)
provider = Gtk.CssProvider()
provider.load_from_data(css.encode())
Gtk.StyleContext.add_provider_for_screen(win.get_screen(),provider,600)
import json
hover = False
empty = True
def crossing(_, event):
    global hover
    if event.detail != Gdk.NotifyType.INFERIOR:
        hover = event.type == Gdk.EventType.ENTER_NOTIFY
        box.set_visible(hover or empty)
def refresh():
    global empty
    try:
        data = subprocess.check_output(["hyprctl","-j","activeworkspace"],timeout=0.4)
        empty = json.loads(data)["windows"] == 0
    except (OSError,ValueError,KeyError,subprocess.SubprocessError):
        empty = True
    box.set_visible(hover or empty)
    return True
win.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
win.connect("enter-notify-event",crossing)
win.connect("leave-notify-event",crossing)
win.set_resizable(False)
win.show_all()
GLib.timeout_add(800,refresh)
Gtk.main()
