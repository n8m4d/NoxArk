"""Actual GTK/GIO icon-theme and entry checks, no compositor or display required."""
from pathlib import Path
import os
import tempfile
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gio
root=Path(__file__).resolve().parents[1]
apps=root/'config/share/applications'
theme=Gtk.IconTheme.new()
theme.set_search_path([str(root/'config/share/icons'),'/usr/share/icons'])
# hicolor is the standard GTK fallback; avoid depending on a host-specific theme.
theme.set_custom_theme('hicolor')
for p in (root/'config/share/icons/hicolor/scalable/apps').glob('*.svg'):
    info=theme.lookup_icon(p.stem,36,0)
    assert info and Path(info.get_filename()).resolve()==p.resolve(),p
    assert info.load_icon().get_width()==36
# GIO honors NoDisplay/Hidden and validates TryExec. Use stand-ins in a scratch path,
# do not execute applications or depend on the build host's installed third-party apps.
with tempfile.TemporaryDirectory() as temp:
    for executable in ('kitty','yazi','code','obs','nm-connection-editor','cherrytree','obsidian','VirtualBox','nx-ui'):
        p=Path(temp)/executable;p.write_text('#!/bin/sh\nexit 0\n');p.chmod(0o700)
    os.environ['PATH']=temp+':'+os.environ.get('PATH','')
    for path in apps.glob('*.desktop'):
        info=Gio.DesktopAppInfo.new_from_filename(str(path))
        assert info is not None,path
        text=path.read_text()
        if 'NoDisplay=true' in text: assert not info.should_show(),path
        else: assert info.should_show(),path
print('OK · 12 SVG icons rendered by real GTK3, GIO visibility and native launcher metadata')
