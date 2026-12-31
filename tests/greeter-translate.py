import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("translation",root/"greeter/translate-installed.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
new=(root/"greeter/noxark/Main.qml").read_bytes()
meta=(root/"greeter/noxark/metadata.desktop").read_bytes()
# Model an older independently customized theme without touching the host.
old=new
for a,b in mod.STRINGS.items():old=old.replace((' "'+b+'"').encode(),(' "'+a+'"').encode())
old=old.replace(b'font.pixelSize: 28',b'font.pixelSize: 31')+b'\n// local customization\n'
oldmeta=meta.replace(mod.NEW_DESC,mod.OLD_DESC)
out,changes=mod.translate(old,oldmeta)
assert changes and b'font.pixelSize: 31' in out['Main.qml'] and b'// local customization' in out['Main.qml']
assert b'sddm.login(username.text.trim(), secret, session.currentIndex)' in out['Main.qml']
assert out['Main.qml'].count(b'Password')>=2
with TemporaryDirectory() as t:
    path=Path(t);theme=path/'usr/share/sddm/themes/noxark';theme.mkdir(parents=True);(path/'var/lib').mkdir(parents=True)
    (theme/'Main.qml').write_bytes(old);(theme/'metadata.desktop').write_bytes(oldmeta)
    mod.perform(path,'apply',lambda _:False)
    assert (theme/'Main.qml').read_bytes()==old
    mod.perform(path,'apply',lambda _:True)
    assert (theme/'Main.qml').read_bytes()==out['Main.qml']
    mod.perform(path,'restore',lambda _:True)
    assert (theme/'Main.qml').read_bytes()==old and (theme/'metadata.desktop').read_bytes()==oldmeta
    (theme/'metadata.desktop').write_bytes(b'Name=Foreign theme\n')
    try:mod.perform(path,'apply',lambda _:True)
    except ValueError:pass
    else:raise AssertionError("Foreign theme accepted")
print("OK · customized greeter preserved, only known labels translated, cancellation, restoration, foreign theme refused")
