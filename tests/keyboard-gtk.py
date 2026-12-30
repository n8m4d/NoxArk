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
        assert win.choice=='us-intl' and not mock.calls
        assert not win.apply.get_sensitive() and win.caps[48].get_style_context().has_class("dead")
        win.shift.clicked();assert win.caps[11].get_text()=="@" and not mock.calls
        win.shift.clicked();win.cards["us-intl"][0].clicked();assert win.cards["us-intl"][0].get_active()
        win.cards["latam"][0].clicked();assert not mock.calls
        assert win.caps[47].get_text()=="ñ" and win.apply.get_sensitive()
        win.apply.clicked();assert mock.calls==['latam'] and mock.value=='latam'
        win.cards["us-intl"][0].clicked();win.apply.clicked();assert mock.calls==['latam','us-intl']
        win.entry.set_text('é ñ @ \' ~ /');assert mock.value=='us-intl'
        # A second selection without Apply must not change the saved map.
        win.cards["es"][0].clicked();assert mock.value=='us-intl'
        win.cards["us-intl"][0].clicked()
        def blocked():
            raise ui.KeyboardError("Mapa personalizado")
        mock.current=blocked
        win.refresh()
        assert win.retry.get_visible() and not win.apply.get_sensitive()
        for ident in ui.CARDS:
            card=win.cards[ident][0]
            assert card.get_sensitive()
            card.clicked()
            assert win.choice==ident and win.caps[24].get_text()=="Q"
            assert not win.apply.get_sensitive() and win.status.get_text()=="Mapa personalizado"
        assert mock.calls==["latam","us-intl"]
        del mock.current
        win.retry.clicked()
        assert not win.retry.get_visible() and win.choice=="es" and win.apply.get_sensitive()
        win.cards["us-intl"][0].clicked()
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
