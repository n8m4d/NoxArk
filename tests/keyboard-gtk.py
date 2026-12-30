#!/usr/bin/env python3
"""Actual GTK3 window on a disposable display, with mock compositor (no real keyboard change)."""
import importlib.machinery, importlib.util, os, pathlib, sys
from gi.repository import GLib
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'config'))
loader=importlib.machinery.SourceFileLoader('nx_keyboard_ui',str(root/'config/nx-keyboard'))
spec=importlib.util.spec_from_loader(loader.name,loader);ui=importlib.util.module_from_spec(spec);loader.exec_module(ui)
Gtk=ui.Gtk;Gdk=ui.Gdk
ok,_=Gtk.init_check(None);assert ok,'Virtual display required'
ui.configure_style()
class Mock:
    value='us-intl'
    calls=[]
    def current(self):return self.value
    def saved(self):return self.value
    def apply(self,name):self.calls.append(name);self.value=name;return name
mock=Mock(); win=ui.Keyboard(mock);win.show_all()
result=[]
def exercise():
    try:
        assert win.combo.get_active_id()=='us-intl' and not mock.calls
        win.combo.set_active_id('latam');assert not mock.calls
        win.apply.clicked();assert mock.calls==['latam'] and mock.value=='latam'
        win.combo.set_active_id('us-intl');win.apply.clicked();assert mock.calls==['latam','us-intl']
        win.entry.set_text('é ñ @ \' ~ /');assert mock.value=='us-intl'
        # A second selection without Apply must not change the saved map.
        win.combo.set_active_id('es');assert mock.value=='us-intl'
        win.combo.set_active_id('us-intl')
        if len(sys.argv)>1:
            while Gtk.events_pending(): Gtk.main_iteration()
            w,h=win.get_size();shot=Gdk.pixbuf_get_from_window(win.get_window(),0,0,w,h);assert shot is not None
            shot.savev(sys.argv[1],'png',[],[])
        result.append(True)
    except Exception as e:
        print(repr(e),file=sys.stderr);result.append(False)
    finally:win.destroy()
    return False
GLib.timeout_add(400,exercise);Gtk.main();assert result==[True]
print('OK · GTK3 real: ventana, selección sin cambio, Aplicar, regreso a US Intl y campo de prueba (compositor simulado)')
