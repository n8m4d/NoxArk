"""Run on a disposable X/Wayland display. No real actions are launched."""
import os, sys, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'config'))
import welcome
from gi.repository import Gtk, GLib, Gdk
ok,_=Gtk.init_check();assert ok,'Virtual display required'
with tempfile.TemporaryDirectory() as t:
    os.environ['XDG_STATE_HOME']=t
    win=welcome.Welcome();win.show_all()
    failure=[]
    def exercise():
        try:
            assert not win.no_start.get_active()
            win.lang_buttons[1].clicked()
            assert win.title.get_text()=="Bienvenido a NoxArk"
            assert win.no_start.get_label()=="No mostrar al iniciar"
            win.nav_buttons[3].clicked();assert win.index==3
            win.lang_buttons[0].clicked();assert win.index==3
            assert win.no_start.get_label()=="Don't show at startup"
            win.no_start.set_active(True);assert welcome.state.hidden()
            win.no_start.set_active(False);assert not welcome.state.hidden()
            win.no_start.set_active(True);assert welcome.state.hidden()
            if len(sys.argv)>1:
                window=win.get_window();size=win.get_allocation()
                screenshot=Gdk.pixbuf_get_from_window(window,0,0,size.width,size.height)
                assert screenshot is not None
                screenshot.savev(sys.argv[1],"png",[],[])
        except BaseException as e:failure.append(e)
        win.destroy()
        return False
    GLib.timeout_add(200,exercise);Gtk.main()
    if failure:raise failure[0]
print("OK · Welcome rendered, language switch/navigation and opt-out toggled")
