#!/usr/bin/env python3
"""Rebuild the original vector-style NoxArk GRUB backdrop with Pillow and the repo logo."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
from math import exp
ROOT=Path(__file__).resolve().parents[1]
W,H=1920,1080
base=Image.new('RGB',(W,H))
px=base.load()
for y in range(H):
    for x in range(W):
        cyan=exp(-(((x-330)/660)**2+((y-360)/480)**2)*2)
        violet=exp(-(((x-1720)/560)**2+((y-940)/520)**2)*2)
        px[x,y]=(int(5+8*cyan+25*violet),int(8+25*cyan+4*violet),int(15+24*cyan+37*violet))
d=ImageDraw.Draw(base)
for x in range(0,W,60):
    d.line((x,0,x,H),fill=(17,24,36),width=1)
for y in range(0,H,60):
    d.line((0,y,W,y),fill=(17,24,36),width=1)
# Framing lines and cyan-violet edge details.
d.rectangle((40,40,W-41,H-41),outline=(33,43,63),width=2)
for x,y,sx,sy,col in [(40,40,1,1,(0,226,240)),(W-41,H-41,-1,-1,(160,80,248))]:
    d.line((x,y,x+90*sx,y),fill=col,width=4)
    d.line((x,y,x,y+90*sy),fill=col,width=4)
d.rounded_rectangle((920,196,1815,862),radius=26,fill=(8,12,23),outline=(49,57,79),width=2)
d.line((944,291,1790,291),fill=(50,63,82),width=2)
d.rounded_rectangle((944,228,953,260),radius=4,fill=(0,220,235))
# Preserve original logo artwork; lighten onto dark gradient instead of a black square.
logo=Image.open(ROOT/'assets/NoxArk.png').convert('RGB').resize((640,640),Image.Resampling.LANCZOS)
roi=base.crop((120,124,760,764))
base.paste(ImageChops.lighter(roi,logo),(120,124))
d=ImageDraw.Draw(base)
font='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
def t(x,y,s,size,color=(198,210,230),strong=False):d.text((x,y),s,fill=color,font=ImageFont.truetype(bold if strong else font,size))
t(125,80,'NOXARK  /  BOOT ENVIRONMENT',20,(0,228,238),True)
t(125,782,'RAVEN ECLIPSE',32,(224,234,247),True)
t(125,830,'SECURITY  ·  PRIVACY  ·  CONTROL',18,(167,177,202))
t(972,229,'SELECT BOOT ENTRY',28,(221,233,249),True)
t(972,895,'ARROW KEYS  /  ENTER TO BOOT',20,(167,177,202))
t(125,985,'ARCH-BASED SECURITY WORKSTATION',18,(160,171,192))
t(1540,985,'NOXARK  /  GRUB',18,(160,171,192))
base.save(ROOT/'grub/theme/background.png',optimize=True)
