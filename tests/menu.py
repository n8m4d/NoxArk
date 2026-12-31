from pathlib import Path
import configparser
import os
import re
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
d=root/'config/share/applications'
def data(path):
    c=configparser.ConfigParser(interpolation=None);c.optionxform=str;c.read(path);return c["Desktop Entry"]
native={
'kitty.desktop':('Kitty','kitty','nx-ui term'),
'yazi.desktop':('Yazi File Manager','yazi','nx-ui files %f'),
'code-oss.desktop':('Code - OSS','com.visualstudio.code.oss','nx-ui code %F'),
'com.obsproject.Studio.desktop':('OBS Studio','com.obsproject.Studio','nx-ui recording'),
'nm-connection-editor.desktop':('Advanced Network Configuration','preferences-system-network','nx-ui network'),
}
for path,(name,icon,cmd) in native.items():
    e=data(d/path);assert (e['Name'],e['Icon'],e['Exec'])==(name,icon,cmd)
legacy={'noxark-code.desktop','noxark-recording.desktop','noxark-network.desktop','noxark-obsidian.desktop','noxark-cherrytree.desktop','noxark-virtualbox.desktop'}
for path in legacy:
    e=data(d/path);assert e['Hidden']=='true' and e['NoDisplay']=='true' and 'NoxArk' not in e['Name']
icons=[]
for path in d.glob('*.desktop'):
    e=data(path)
    if path.name in native or path.name in legacy:continue
    assert e['Name'].startswith('NoxArk ') or e['Name']=='Firewall Setup'
    assert e['Icon'].startswith('noxark-')
    icon=root/'config/share/icons/hicolor/scalable/apps'/(e['Icon']+'.svg')
    assert icon.is_file()
    tree=ET.parse(icon);assert tree.getroot().tag.endswith('svg')
    assert not re.search(r'\b(?:href|script|foreignObject)\b',icon.read_text())
    icons.append(e['Icon'])
assert len(icons)==len(set(icons))==11
conf=(root/'config/wofi/apps.conf').read_text()
assert 'allow_images=true' in conf and 'image_size=36' in conf and 'cache_file=/dev/null' in conf and 'no_custom_entry=true' in conf
ui=(root/'config/nx-ui').read_text()
assert 'exec wofi --conf "$c/wofi/apps.conf"' in ui and '--show drun --allow-images' in ui
assert 'code) shift; exec bash "$c/nx-code" "$@"' in ui
print("OK · 5 native launchers, 6 retired aliases, 11 unique SVG icons and independent Wofi config")
