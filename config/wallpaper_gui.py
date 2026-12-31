#!/usr/bin/env python3
"""NoxArk Wallpapers: native GTK gallery and independent target choices."""
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib
from wallpaper_manager import CATALOG, HOME, get_choice, set_locker, greeter_choice

TARGETS = {
    "desktop": ("Desktop", "Applies immediately. Super + W cycles these same backgrounds."),
    "locker": ("Lock screen", "Saved for your next lock. Never captures your current desktop."),
    "greeter": ("Sign-in screen", "Changes the installed NoxArk SDDM background for all users, after administrator confirmation."),
}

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

class Gallery(Gtk.Window):
    def __init__(self):
        super().__init__(title="NoxArk Wallpapers")
        self.set_default_size(900, 680)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", self.on_key)
        self.target = "desktop"
        self.choice = get_choice(self.target)
        self.cards = {}
        self.syncing = False
        self.child = None
        scroll = Gtk.ScrolledWindow()
        self.add(scroll)
        page = box(True, 12)
        page.set_border_width(22)
        scroll.add(page)
        header = add(page, box(False, 12))
        add(header, Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(HOME/"assets/NoxArk.png"), 48, 48, True)))
        headings = add(header, box(True, 4), True)
        add(headings, label("NoxArk Wallpapers", "title"))
        add(headings, label("Personalize each surface independently · bundled collection"))
        self.badge = add(header, label("", "badge"))
        add(page, Gtk.Separator())
        target_row = add(page, box(False, 10))
        self.target_buttons = {}
        for key, (name, _) in TARGETS.items():
            button = add(target_row, styled(Gtk.ToggleButton(label=name), "target"), True)
            button.connect("clicked", self.select_target, key)
            self.target_buttons[key] = button
        self.desc = add(page, label(""))
        add(page, label("NOXARK COLLECTION", "caption"))
        grid = Gtk.Grid(column_homogeneous=True, column_spacing=12, row_spacing=12)
        add(page, grid, True)
        for i, (key, (name, filename, _)) in enumerate(CATALOG.items()):
            card = styled(Gtk.ToggleButton(), "card")
            card.get_accessible().set_name(name)
            content = box(True, 6)
            card.add(content)
            try:
                preview = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(HOME/"assets"/filename), 230, 128, True)
                add(content, Gtk.Image.new_from_pixbuf(preview))
            except GLib.Error:
                add(content, Gtk.Image.new_from_icon_name("image-missing", Gtk.IconSize.DIALOG))
                card.set_sensitive(False)
            row = add(content, box())
            add(row, label(name, "name"), True)
            mark = add(row, label("", "mark"))
            self.cards[key] = (card, mark)
            card.connect("clicked", self.select_card, key)
            grid.attach(card, i % 3, i // 3, 1, 1)
        add(page, Gtk.Separator())
        self.status = add(page, label(""))
        foot = add(page, box(False, 8))
        self.restore = add(foot, Gtk.Button(label="Restore original sign-in background"))
        self.restore.connect("clicked", lambda *_: self.apply_greeter("restore"))
        self.restore.set_no_show_all(True)
        spacer = add(foot, box(), True)
        add(foot, Gtk.Button(label="Close")).connect("clicked", lambda *_: self.destroy())
        self.apply = add(foot, styled(Gtk.Button(label="Apply and save"), "primary"))
        self.apply.connect("clicked", self.apply_choice)
        self.refresh()

    def on_key(self, _, event):
        if event.keyval == Gdk.KEY_Escape:
            self.destroy()
            return True
        return False

    def saved(self):
        return greeter_choice() if self.target == "greeter" else get_choice(self.target)

    def message(self, text, error=False):
        self.status.set_text(text)
        ctx = self.status.get_style_context()
        (ctx.add_class if error else ctx.remove_class)("error")

    def refresh(self):
        self.syncing = True
        actual = self.saved()
        for key, button in self.target_buttons.items():
            button.set_active(key == self.target)
        self.badge.set_text("Current · " + (CATALOG[actual][0] if actual in CATALOG else "Custom" if actual == "custom" else "Not detected"))
        self.desc.set_text(TARGETS[self.target][1])
        for key, (card, mark) in self.cards.items():
            card.set_active(key == self.choice)
            mark.set_text("●" if key == self.choice else "")
        greeter = self.target == "greeter"
        self.restore.set_visible(greeter)
        self.restore.set_sensitive(greeter and actual is not None and self.child is None)
        self.apply.set_label("Apply with administrator confirmation" if greeter else "Apply and save")
        self.apply.set_sensitive(self.child is None and self.choice in CATALOG and self.choice != actual and (not greeter or actual is not None))
        if greeter and actual is None:
            self.message("NoxArk SDDM background not detected or unreadable. Install the optional NoxArk greeter first.", True)
        else:
            self.message("Select an image, then apply it to the chosen surface.")
        self.syncing = False

    def select_target(self, _, key):
        if self.syncing:
            return
        self.target = key
        actual = self.saved()
        self.choice = actual if actual in CATALOG else "eclipse" if key == "greeter" else "obsidian"
        self.refresh()

    def select_card(self, _, key):
        if self.syncing:
            return
        self.choice = key
        self.refresh()

    def apply_choice(self, _):
        if self.choice not in CATALOG:
            return
        if self.target == "greeter":
            return self.apply_greeter(self.choice)
        try:
            if self.target == "locker":
                set_locker(self.choice)
            else:
                subprocess.run([sys.executable, "-B", str(HOME/"config/wallpaper.py"), "wallpaper-select", self.choice],
                               check=True, timeout=10, capture_output=True, text=True)
            self.refresh()
            self.message("Wallpaper saved." if self.target == "desktop" else "Lock screen wallpaper saved for your next lock.")
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.message(f"Wallpaper not changed: {error}", True)

    def apply_greeter(self, action):
        if self.child is not None:
            return
        root = HOME/"control" if (HOME/"control/SHA256SUMS").is_file() else HOME
        helper = root/"greeter/wallpaper.sh"
        if not helper.is_file():
            self.message("Update the NoxArk controller first.", True)
            return
        # Sudo stays in a normal local terminal, with visible explicit confirmation.
        try:
            self.child = subprocess.Popen(["kitty", "--hold", "--title", "NoxArk · Sign-in wallpaper",
                     "--config", str(HOME/"config/kitty/noxark.conf"), "bash", str(helper), action],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as error:
            self.message(str(error), True)
            return
        self.refresh()
        self.message("Confirm the change in Kitty; close its window when finished.")
        GLib.timeout_add(700, self.poll_greeter)

    def poll_greeter(self):
        if self.child.poll() is None:
            return True
        self.child = None
        self.refresh()
        self.message("Background status refreshed from the installed theme. No SDDM restart performed.")
        return False

def configure_style():
    provider = Gtk.CssProvider()
    provider.load_from_path(str(HOME/"config/wallpaper.css"))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

if __name__ == "__main__":
    ok, _ = Gtk.init_check(None)
    if not ok:
        sys.exit("NoxArk Wallpapers requires a graphical session.")
    configure_style()
    Gallery().show_all()
    Gtk.main()
