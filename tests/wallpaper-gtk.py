#!/usr/bin/env python3
"""Parse all previews and CSS with native GTK3. Display-specific test when available."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"config"))
from wallpaper_gui import Gtk, GdkPixbuf, CATALOG, Gallery, configure_style
for _, file, _ in CATALOG.values():
    pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(root/"assets"/file),230,128,True)
    assert pix.get_width() <= 230 and pix.get_height() <= 128
provider=Gtk.CssProvider()
provider.load_from_path(str(root/"config/wallpaper.css"))
ok,_=Gtk.init_check(None)
if ok:
    configure_style()
    gallery=Gallery()
    gallery.show_all()
    assert list(gallery.cards)==list(CATALOG) and len(CATALOG)==12 and len(gallery.target_buttons)==3
    gallery.select_target(None,"locker")
    assert gallery.target=="locker"
    gallery.destroy()
    print("OK · Native GTK gallery rendered, 12 previews, 3 targets, CSS")
else:
    print("OK · GTK CSS and 12 GdkPixbuf previews parsed; display not available")
