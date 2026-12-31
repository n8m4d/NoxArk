#!/usr/bin/env python3
"""Live graphical application launcher using XDG/GIO and Wofi's indexed dmenu."""
import os
from pathlib import Path
import re
import subprocess
import sys

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gio, GLib, Gtk

CONFIG = Path(__file__).resolve().parent
# NoxArk's wrappers launch a terminal themselves, so their desktop files must
# retain Terminal=false for external callers, but they are not graphical apps.
# Yazi is the explicit exception: its overlay launches it directly in Kitty.
TEXT_UI_IDS = {'noxark-evidencias.desktop', 'nvim.desktop',
               'vim.desktop', 'neovim.desktop', 'htop.desktop', 'btop.desktop'}


def graphical_apps():
    result = []
    for app in Gio.AppInfo.get_all():
        if not isinstance(app, Gio.DesktopAppInfo):
            continue
        if (app.get_id() in TEXT_UI_IDS or not app.should_show()
                or app.get_boolean('Terminal')
                or app.get_string('Type') != 'Application'):
            continue
        result.append(app)
    return sorted(result, key=lambda a: (a.get_display_name().casefold(), a.get_id()))


def label(app):
    # Wofi's image escape format uses colon separators. Never allow desktop
    # metadata to introduce additional escapes or rows; Pango markup is off.
    return ' '.join(app.get_display_name().split()).replace(':', '：')


def row(app, theme):
    if theme:
        icon = app.get_icon() or Gio.ThemedIcon.new('application-x-executable')
        info = theme.lookup_by_gicon(icon, 36, 0)
        if info is None:
            info = theme.lookup_icon('application-x-executable', 36, 0)
        if info:
            path = info.get_filename()
            if path and not any(c in path for c in ':\r\n'):
                return f'img:{path}:text:{label(app)}'
    return f'text:{label(app)}'


def choose(apps, theme):
    rows = '\n'.join(row(app, theme) for app in apps) + '\n'
    response = subprocess.run(['wofi', '--conf', str(CONFIG/'wofi/apps.conf'),
        '--style', str(CONFIG/'wofi/style.css'), '--width', '540', '--height', '480',
        '--show', 'dmenu', '--allow-images', '--prompt', 'Applications'],
        input=rows, text=True, stdout=subprocess.PIPE, check=False)
    if response.returncode != 0:
        return None
    selected = response.stdout.strip()
    if not re.fullmatch(r'[0-9]{1,10}', selected):
        return None
    index = int(selected)
    if index >= len(apps):
        return None
    return apps[index]


def main():
    # A new process and fresh desktop enumeration on every Super+A invocation.
    # No generated .desktop files, shell evaluation, cache, or background daemon.
    apps = graphical_apps()
    if sys.argv[1:] == ['--list']:
        for app in apps:
            print(f'{app.get_id()}\t{label(app)}')
        return 0
    if sys.argv[1:]:
        return 2
    if not apps:
        return 0
    initialized, _ = Gtk.init_check([])
    theme = Gtk.IconTheme.get_default() if initialized else None
    if theme:
        theme.prepend_search_path(str(CONFIG/'share/icons'))
    try:
        selected = choose(apps, theme)
        if selected is not None:
            # GIO parses Desktop Entry Exec field codes itself. No shell or
            # command construction from Wofi output or desktop display names.
            selected.launch([], None)
    except (OSError, GLib.Error) as error:
        print(f'NoxArk Applications: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
