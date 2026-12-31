import ast, re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
source=(root/"config/welcome.py").read_text()
tree=ast.parse(source)
rows=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="SECTIONS"))
assert len(rows)==6
for en,es,body_en,body_es,buttons in rows:
    assert en!=es and len(body_en)>100 and len(body_es)>100
    for action,*labels in buttons:
        assert action in {"keyboard","wallpapers","toolkit","term","maintenance","snapshots","guard","network","firewall","evidencias","obsidian","virtualization"}
        assert all(labels)
assert 'Exec=nx-ui welcome' in (root/'config/share/applications/noxark-welcome.desktop').read_text()
assert 'welcome-first' in (root/'config/hypr/hyprland.lua').read_text()
assert '--first' in (root/'config/nx-ui').read_text()
assert 'ID=arch' in (root/'docs/welcome.md').read_text()
print("OK · six bilingual sections, fixed navigation and first-run entry")
