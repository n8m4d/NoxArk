#!/usr/bin/env python3
"""Generate the original NoxArk menu icon collection. No external assets."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]
dest=root/'config/share/icons/hicolor/scalable/apps'
dest.mkdir(parents=True,exist_ok=True)
# Each icon uses a recognizable 1-color silhouette with a secondary violet detail.
icons={
'evidence':('<path d="M13 22h15l4 5h19v23H13z"/><path d="M13 29h38"/>','<path d="M25 35h16M25 42h12"/><path d="M43 15h6v10"/>'),
'firewall-setup':('<rect x="12" y="18" width="40" height="29" rx="3"/><path d="M12 28h40M12 37h40M25 18v10m15 0v9M25 37v10"/>','<path d="M33 11l5 6-5 6-5-6z" fill="#b78aff" stroke="none"/>'),
'guard':('<path d="M32 11l18 7v14c0 10-8 17-18 22-10-5-18-12-18-22V18z"/><rect x="25" y="30" width="14" height="12" rx="2"/>','<path d="M28 30v-4a4 4 0 018 0v4M32 35v3"/>'),
'keyboard':('<rect x="10" y="21" width="44" height="28" rx="5"/><path d="M16 28h3m5 0h3m5 0h3m5 0h3m5 0h1M16 35h3m5 0h3m5 0h3m5 0h3m5 0h1"/>','<path d="M21 42h22M27 13h10"/>'),
'maintenance':('<path d="M12 34a20 20 0 0140 0"/><path d="M32 34l13-12"/><circle cx="32" cy="34" r="4" fill="#36e1ed" stroke="none"/><path d="M13 43h38"/>','<path d="M20 49h24M14 34h5m26 0h5M32 15v5"/>'),
'screenshot':('<path d="M22 14h-8v8m28-8h8v8m0 20v8h-8m-28-8v8h8"/><rect x="22" y="24" width="20" height="16" rx="2"/>','<path d="M27 24l2-4h6l2 4"/><circle cx="32" cy="32" r="4"/>'),
'screenshot-full':('<rect x="11" y="15" width="42" height="30" rx="4"/><path d="M32 45v7m-10 0h20"/>','<path d="M24 23h16v13H24z"/><path d="M28 23l2-3h4l2 3"/><circle cx="32" cy="29.5" r="3"/>'),
'snapshots':('<path d="M15 20l17-8 17 8-17 8zM15 30l17 8 17-8M15 40l17 8 9-4"/>','<path d="M46 37a7 7 0 11-3 12m3-12v6h6"/>'),
'toolkits':('<rect x="11" y="22" width="42" height="29" rx="4"/><path d="M25 22v-7h14v7M11 33h42"/>','<rect x="27" y="29" width="10" height="9" rx="2"/><path d="M18 43h7m14 0h7"/>'),
'virtualization':('<path d="M16 19l16-8 16 8-16 9zM16 19v18l16 9 16-9V19M32 28v18"/>','<path d="M23 42v5l9 5 9-5v-5"/><path d="M32 13v8"/>'),
'wallpapers':('<rect x="11" y="15" width="42" height="34" rx="4"/><path d="M13 43l12-13 9 9 5-6 12 10"/>','<circle cx="40" cy="25" r="4"/><path d="M21 53h22"/>'),
'welcome':('<path d="M17 47V20l15-9 15 9v27l-15-9z"/><path d="M17 20l15 10 15-10M32 30v8"/>','<path d="M25 21l7-6 7 6"/><path d="M28 49l4 4 4-4"/>'),
}
for name,(main,secondary) in icons.items():
    content=f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
<title>NoxArk {name.replace('-', ' ').title()}</title>
<defs><linearGradient id="border" x1="0%" y1="0%" x2="100%" y2="100%"><stop stop-color="#29dfed"/><stop offset="1" stop-color="#9b61e5"/></linearGradient>
<linearGradient id="surface" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#172339"/><stop offset="1" stop-color="#0b101c"/></linearGradient></defs>
<rect x="3.5" y="3.5" width="57" height="57" rx="13" fill="url(#surface)" stroke="url(#border)" stroke-width="2.5"/>
<g fill="none" stroke="#54e5f2" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">{main}</g>
<g fill="none" stroke="#be98ff" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round">{secondary}</g>
</svg>'''
    (dest/f'noxark-{name}.svg').write_text(content+'\n')
