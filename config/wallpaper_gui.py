#!/usr/bin/env python3
"""NoxArk Wallpapers: graphical gallery, directories and native admin prompt."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import threading

sys.dont_write_bytecode = True
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib
from wallpaper_manager import (CATALOG, HOME, HELPER, GREETER, MAX_GALLERY, get_choice, get_folder, set_folder, get_source,
                               current_name, cache_image, image_path, normalize, files_in, set_locker, greeter_choice,
                               greeter_change, set_state, save_source, regular_state, state_dir)

TARGETS = {
    "desktop": ("Desktop", "Applies immediately. Super + W rotates images in the active directory."),
    "locker": ("Lock screen", "Applies at your next lock, including idle and suspend. Uses a static image."),
    "greeter": ("Sign-in screen", "Applies to the installed NoxArk sign-in theme at next login. Administrator authentication is graphical."),
}
PAGE_SIZE=12

def styled(widget, name):
    widget.get_style_context().add_class(name)
    return widget

def label(text, name="muted"):
    item = styled(Gtk.Label(label=text, xalign=0), name)
    item.set_line_wrap(True)
    return item

def box(vertical=False, gap=8):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=gap)

def add(parent, child, expand=False):
    parent.pack_start(child, expand, True, 0)
    return child

def pixbuf(data):
    loader = GdkPixbuf.PixbufLoader.new_with_type("png")
    loader.write(data); loader.close()
    return loader.get_pixbuf()

class Gallery(Gtk.Window):
    def __init__(self):
        super().__init__(title="NoxArk Wallpapers")
        self.set_default_size(920, 740)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("destroy", Gtk.main_quit)
        self.connect("delete-event", self.on_delete)
        self.connect("key-press-event", self.on_key)
        self.target="desktop"; self.folder=get_folder(self.target); self.choice=None
        self.cards={}; self.target_buttons={}; self.entries=[]; self.page=0; self.generation=0
        self.syncing=False; self.busy=False
        outer=box(True, 10); outer.set_border_width(20); self.add(outer)
        header=add(outer,box(False,12))
        add(header,Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(HOME/"assets/NoxArk.png"),48,48,True)))
        headings=add(header,box(True,2),True)
        add(headings,label("NoxArk Wallpapers","title"))
        add(headings,label("Choose a source directory and a wallpaper for each surface."))
        self.badge=add(header,label("","badge"))
        add(outer,Gtk.Separator())
        tabs=add(outer,box(False,10))
        for key,(name,_) in TARGETS.items():
            button=add(tabs,styled(Gtk.ToggleButton(label=name),"target"),True)
            button.connect("clicked",self.select_target,key); self.target_buttons[key]=button
        self.desc=add(outer,label(""))
        self.current=add(outer,label("")); self.current.set_selectable(True)
        self.installed=add(outer,label("")); self.installed.set_selectable(True)
        row=add(outer,box(False,8))
        self.folder_text=add(row,label("","caption"),True); self.folder_text.set_selectable(True)
        self.browse=add(row,Gtk.Button(label="Choose folder…")); self.browse.connect("clicked",self.browse_folder)
        self.bundled=add(row,Gtk.Button(label="NoxArk collection")); self.bundled.connect("clicked",self.builtin_folder)
        self.reload=add(row,Gtk.Button(label="Refresh")); self.reload.connect("clicked",lambda *_:self.load_gallery())
        gallery_scroll=Gtk.ScrolledWindow(); gallery_scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        gallery_scroll.set_min_content_height(260); add(outer,gallery_scroll,True)
        self.grid=Gtk.Grid(column_homogeneous=True,column_spacing=10,row_spacing=10)
        gallery_scroll.add(self.grid)
        pages=add(outer,box(False,8))
        self.back=add(pages,Gtk.Button(label="‹ Previous")); self.back.connect("clicked",lambda *_:self.go_page(-1))
        self.page_label=add(pages,label(""),True)
        self.next=add(pages,Gtk.Button(label="Next ›")); self.next.connect("clicked",lambda *_:self.go_page(1))
        add(outer,Gtk.Separator())
        foot=add(outer,box(False,8))
        self.restore=add(foot,Gtk.Button(label="Restore original sign-in image")); self.restore.connect("clicked",lambda *_:self.apply_greeter("restore"))
        self.restore.set_no_show_all(True)
        add(foot,box(),True)
        self.close_button=add(foot,Gtk.Button(label="Close")); self.close_button.connect("clicked",lambda *_:self.close())
        self.apply=add(foot,styled(Gtk.Button(label="Apply wallpaper"),"primary"))
        self.apply.connect("clicked",self.apply_choice)
        self.status=add(outer,label(""))
        self.load_gallery()

    def on_delete(self,*_):
        return self.busy

    def on_key(self,_,event):
        if event.keyval==Gdk.KEY_Escape:
            if not self.busy: self.close()
            return True
        return False

    def saved(self):
        return greeter_choice() if self.target=="greeter" else get_choice(self.target)

    def message(self,text,error=False):
        self.status.set_text(text)
        ctx=self.status.get_style_context()
        (ctx.add_class if error else ctx.remove_class)("error")

    def refresh(self):
        self.syncing=True
        actual=self.saved()
        for key,button in self.target_buttons.items():
            button.set_active(key==self.target); button.set_sensitive(not self.busy)
        self.badge.set_text("Current · "+current_name(self.target,actual))
        self.desc.set_text(TARGETS[self.target][1])
        active_folder=get_folder(self.target)
        source_display = str(active_folder or HOME/"assets")
        if self.target == "greeter" and actual not in CATALOG:
            try:
                recorded = regular_state(state_dir()/"wallpaper-greeter",128)
            except (OSError,ValueError,UnicodeError):
                recorded = None
            if not actual or recorded != actual:
                source_display = "Unknown or externally changed (installed path shown below)"
        self.current.set_text("Source in use: "+source_display)
        if self.target=="greeter":
            location=str(GREETER)
        elif actual:
            try: location=str(image_path(actual))
            except (OSError,ValueError): location="Unavailable"
        else: location="Unavailable"
        self.installed.set_text("Active image: "+location)
        self.folder_text.set_text("Browsing: "+str(self.folder or HOME/"assets"))
        for key,(card,mark,_) in self.cards.items():
            card.set_active(key==self.choice); mark.set_text("●" if key==self.choice else "")
        greeter=self.target=="greeter"
        self.close_button.set_sensitive(not self.busy)
        self.restore.set_visible(greeter)
        self.restore.set_sensitive(greeter and actual is not None and not self.busy)
        self.apply.set_sensitive(not self.busy and self.choice in self.cards and self.cards[self.choice][0].get_sensitive() and (not greeter or actual is not None))
        for button in (self.browse,self.bundled,self.reload):
            button.set_sensitive(not self.busy)
        self.back.set_sensitive(not self.busy and self.page>0)
        self.next.set_sensitive(not self.busy and (self.page+1)*PAGE_SIZE<len(self.entries))
        self.syncing=False

    def load_gallery(self):
        try:
            if self.folder is None:
                self.entries=[(key,title,HOME/"assets"/file) for key,(title,file,_) in CATALOG.items()]
            else:
                self.entries=[(str(path),path.name,path) for path in files_in(self.folder)]
        except OSError as error:
            self.entries=[]; self.message("Folder unavailable: "+str(error),True)
        self.page=0
        actual=self.saved()
        source=get_source(self.target)
        self.choice=next((key for key,title,path in self.entries if key==actual or (self.folder and path.name==source)
                            or (self.target=="greeter" and self.folder is None and title==current_name(self.target,actual))),None)
        self.render_page()

    def render_page(self):
        self.generation+=1; generation=self.generation
        for child in self.grid.get_children(): self.grid.remove(child)
        self.cards={}
        page=self.entries[self.page*PAGE_SIZE:(self.page+1)*PAGE_SIZE]
        items=[]
        for i,(key,title,path) in enumerate(page):
            card=styled(Gtk.ToggleButton(),"card"); card.set_sensitive(False)
            card.get_accessible().set_name(title)
            content=box(True,6); card.add(content)
            preview=Gtk.Image.new_from_icon_name("image-loading",Gtk.IconSize.DIALOG)
            preview.set_size_request(190,112); add(content,preview)
            row=add(content,box())
            name=add(row,label(title,"name"),True); name.set_max_width_chars(22); name.set_tooltip_text(str(path))
            mark=add(row,label("","mark")); self.cards[key]=(card,mark,preview)
            card.connect("clicked",self.select_card,key)
            self.grid.attach(card,i%3,i//3,1,1)
            items.append((key,path))
        self.grid.show_all()
        self.page_label.set_text(f"{len(self.entries)} images  ·  Page {self.page+1}/{max(1,(len(self.entries)+PAGE_SIZE-1)//PAGE_SIZE)}")
        if not self.entries: self.message("No supported still images in this directory. Choose another folder.")
        elif len(self.entries)>=MAX_GALLERY: self.message("Gallery limited to 240 images. Use a smaller source folder.")
        else: self.message("Select an image and press Apply wallpaper.")
        self.refresh()
        # Built-in thumbnails are already trusted and scaled locally; custom image decoding runs off the GTK thread.
        if self.folder is None:
            for key,path in items:
                try: data=normalize(path,(220,120))
                except (OSError,ValueError) as error: data=None
                self.show_preview(generation,key,data)
        else:
            def previews():
                for key,path in items:
                    if generation!=self.generation: break
                    try: data=normalize(path,(220,120))
                    except (OSError,ValueError): data=None
                    GLib.idle_add(self.show_preview,generation,key,data)
            threading.Thread(target=previews,daemon=True).start()

    def show_preview(self,generation,key,data):
        if generation!=self.generation or key not in self.cards: return False
        card,_,preview=self.cards[key]
        if data:
            try:
                preview.set_from_pixbuf(pixbuf(data)); card.set_sensitive(True)
                if self.choice == key: self.refresh()
            except GLib.Error: data=None
        if not data:
            preview.set_from_icon_name("image-missing",Gtk.IconSize.DIALOG)
            if self.choice==key: self.choice=None; self.refresh()
        return False

    def go_page(self,delta):
        self.page+=delta; self.render_page()

    def select_target(self,_,key):
        if self.syncing or self.busy: return
        self.target=key; self.folder=get_folder(key); self.load_gallery()

    def select_card(self,_,key):
        if self.syncing or self.busy: return
        self.choice=key; self.refresh()

    def browse_folder(self,_):
        dialog=Gtk.FileChooserDialog(title="Choose wallpaper directory",parent=self,action=Gtk.FileChooserAction.SELECT_FOLDER)
        dialog.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Choose folder",Gtk.ResponseType.OK)
        if self.folder and self.folder.is_dir(): dialog.set_current_folder(str(self.folder))
        else: dialog.set_current_folder(str(Path.home()/"Pictures") if (Path.home()/"Pictures").is_dir() else str(Path.home()))
        if dialog.run()==Gtk.ResponseType.OK:
            folder=dialog.get_filename()
            if folder:
                self.folder=Path(folder).resolve(); self.load_gallery()
        dialog.destroy()

    def builtin_folder(self,_):
        self.folder=None; self.load_gallery()

    def selected(self):
        return next((item for item in self.entries if item[0]==self.choice),None)

    def execute(self,operation):
        self.busy=True; self.refresh(); self.message("Applying wallpaper…")
        def run():
            try: text=operation(); error=False
            except (OSError,ValueError,subprocess.SubprocessError) as exc: text=str(exc); error=True
            GLib.idle_add(self.finish,text,error)
        threading.Thread(target=run,daemon=True).start()

    def finish(self,text,error):
        self.busy=False; self.refresh(); self.message(text,error)
        return False

    def apply_choice(self,_):
        selected=self.selected()
        if not selected:return
        if self.target=="greeter":
            return self.apply_greeter("update")
        key,title,path=selected; target=self.target; folder=self.folder
        def apply():
            chosen=key if key in CATALOG else cache_image(path)
            source=path.name if folder is not None else ""
            if target=="locker": set_locker(chosen,source)
            else:
                subprocess.run([sys.executable,"-B",str(HOME/"config/wallpaper.py"),"wallpaper-select",chosen,source],
                               check=True,timeout=15,capture_output=True)
            set_folder(target,folder)
            return "Wallpaper saved." if target=="desktop" else "Lock screen wallpaper saved for your next lock."
        self.execute(apply)

    def apply_greeter(self,action):
        if self.busy:return
        selected=self.selected()
        if action=="update" and not selected:return
        bootstrap=not HELPER.exists()
        if bootstrap:
            dialog=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,
                      buttons=Gtk.ButtonsType.OK_CANCEL,text="Enable graphical sign-in wallpaper changes?")
            dialog.format_secondary_text("NoxArk installs a small administrator-owned helper. Authenticate in the graphical system prompt to install it, then authenticate to update the sign-in background. No terminal is opened.")
            accepted=dialog.run()==Gtk.ResponseType.OK; dialog.destroy()
            if not accepted:return
        folder=self.folder
        def apply():
            png=normalize(selected[2]) if action=="update" else None
            greeter_change(action,png,bootstrap)
            actual=greeter_choice()
            if action=="update":
                expected="custom-"+hashlib.sha256(png).hexdigest()
                if actual not in (expected,) and not (actual in CATALOG and CATALOG[actual][2]==hashlib.sha256(png).hexdigest()):
                    raise ValueError("The helper completed, but the new background could not be verified.")
                set_state("wallpaper-greeter",actual)
                save_source("greeter",selected[1])
                set_folder("greeter",folder)
                return "Sign-in wallpaper saved. No restart needed; see it at next sign-in."
            set_state("wallpaper-greeter","")
            save_source("greeter","")
            set_folder("greeter",None)
            return "Original sign-in image restored. No restart needed."
        self.execute(apply)

def configure_style():
    provider=Gtk.CssProvider()
    provider.load_from_path(str(HOME/"config/wallpaper.css"))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

if __name__=="__main__":
    ok,_=Gtk.init_check(None)
    if not ok:sys.exit("NoxArk Wallpapers requires a graphical session.")
    configure_style(); Gallery().show_all(); Gtk.main()
