"""Real GIO enumeration + Wofi IPC stand-in via Super+A's nx-ui entrypoint."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    t = Path(temp)
    bins = t/'bin'; bins.mkdir()
    local = t/'local/applications'; local.mkdir(parents=True)
    system = t/'system/applications'; system.mkdir(parents=True)
    state = t/'state'; state.mkdir()
    marker = t/'launched'; log = t/'rows'
    tool = bins/'sample-gui'
    tool.write_text('#!/bin/sh\nprintf "%s" "$1" > "$LAUNCH_MARKER"\n')
    tool.chmod(0o700)
    (bins/'python3').symlink_to(sys.executable)
    (bins/'nx-ui').symlink_to(root/'config/nx-ui')
    for n in ('yazi','code','obs','nm-connection-editor'):
        (bins/n).symlink_to(tool)
    kitty = bins/'kitty'
    kitty.write_text('#!/bin/sh\nprintf "%s\n" "$@" > "$LAUNCH_MARKER"\n')
    kitty.chmod(0o700)
    def entry(dest, name, text, extra=''):
        (dest/name).write_text('[Desktop Entry]\nType=Application\nName='+text+'\nExec=sample-gui selected\nIcon=application-x-executable\n'+extra+'\n')
    entry(system,'alpha.desktop','Alpha GUI')
    entry(system,'cli.desktop','Command Line','Terminal=true')
    entry(system,'hidden.desktop','Hidden','NoDisplay=true')
    entry(system,'removed.desktop','Removed','TryExec=nonexistent-noxark-test-123')
    entry(system,'override.desktop','Original GUI')
    entry(local,'override.desktop','User Hidden','Hidden=true')
    entry(system,'other-desktop.desktop','Different DE','OnlyShowIn=GNOME;')
    entry(system,'yazi.desktop','Yazi GUI wrapper')
    env = dict(os.environ, PATH=f'{bins}:{os.environ["PATH"]}', NOXARK_HOME=str(root),
        XDG_DATA_HOME=str(local.parent), XDG_DATA_DIRS=str(system.parent),
        XDG_STATE_HOME=str(state), XDG_CURRENT_DESKTOP='Hyprland',
        LAUNCH_MARKER=str(marker), MENU_ROWS=str(log), HOME=str(t))
    def listing():
        return subprocess.check_output(['bash',str(root/'config/nx-ui'),'menu','--list'],env=env,text=True)
    first = listing()
    assert 'alpha.desktop\tAlpha GUI' in first, first
    for absent in ('cli.desktop','hidden.desktop','removed.desktop','override.desktop','other-desktop.desktop','noxark-evidencias.desktop'):
        assert absent not in first, (absent,first)
    assert 'noxark-welcome.desktop' in first and 'kitty.desktop' in first
    assert 'yazi.desktop\tYazi File Manager' in first
    entry(local,'beta.desktop','Beta GUI')
    assert 'beta.desktop\tBeta GUI' in listing()
    (local/'beta.desktop').unlink()
    assert 'beta.desktop' not in listing()
    wofi = bins/'wofi'
    wofi.write_text('#!/bin/sh\ncat > "$MENU_ROWS"\necho "$MENU_INDEX"\n')
    wofi.chmod(0o700)
    index = next(i for i,line in enumerate(first.splitlines()) if line.startswith('alpha.desktop\t'))
    subprocess.run(['bash',str(root/'config/nx-ui'),'menu'], env=dict(env,MENU_INDEX=str(index)), check=True)
    import time
    for _ in range(40):
        if marker.exists(): break
        time.sleep(.025)
    assert marker.read_text()=='selected'
    marker.unlink()
    yazi_index = next(i for i,line in enumerate(first.splitlines()) if line.startswith('yazi.desktop\t'))
    subprocess.run(['bash',str(root/'config/nx-ui'),'menu'],env=dict(env,MENU_INDEX=str(yazi_index)),check=True)
    for _ in range(40):
        if marker.exists(): break
        time.sleep(.025)
    args = marker.read_text().splitlines()
    assert '--class' in args and 'noxark-yazi' in args and 'yazi' in args and '--config' in args, args
    marker.unlink()
    subprocess.run(['bash',str(root/'config/nx-ui'),'menu'],env=dict(env,MENU_INDEX='100000000'),check=True)
    assert not marker.exists()
    assert 'Command Line' not in log.read_text() and 'Alpha GUI' in log.read_text()
print('OK · dynamic new/remove GUI, XDG overrides, missing executables, terminal filter, Yazi via Kitty and indexed launch through nx-ui')
