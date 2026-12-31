#!/usr/bin/env python3
"""Live-only Wofi access to ordinary-user private NetworkManager connections."""
import os
import re
import subprocess
from pathlib import Path

CFG=Path(__file__).resolve().parent
BSSID=re.compile(r"(?i)^[0-9a-f]{2}(?::[0-9a-f]{2}){5}$")


def split_nmcli(row):
    """Decode nmcli terse-field escaping without interpreting shell or markup."""
    fields=[];field=[];escaped=False
    for char in row:
        if escaped:
            field.append(char);escaped=False
        elif char=="\\":
            escaped=True
        elif char==":":
            fields.append("".join(field));field=[]
        else:
            field.append(char)
    if escaped:return []
    return fields+["".join(field)]


def candidates(text):
    seen={}
    for line in text.splitlines():
        parts=split_nmcli(line)
        if len(parts)!=4:continue
        ssid,bssid,signal,security=parts
        if not ssid or not BSSID.fullmatch(bssid) or not signal.isdecimal():continue
        strength=int(signal)
        if not 0<=strength<=100:continue
        # Only render printable text; never evaluate network-controlled values.
        name="".join(c if c.isprintable() else "?" for c in ssid)
        sec="".join(c if c.isprintable() else "?" for c in security)
        label=f"{name}  |  {strength}%  |  {sec or 'Open'}  |  {bssid}"
        seen[bssid]=(strength,label)
    return {label:bssid for bssid,(strength,label) in sorted(seen.items(),key=lambda x:(-x[1][0],x[1][1]))}


def connect_command(bssid):
    if not BSSID.fullmatch(bssid):raise ValueError("Invalid access point")
    # The password is asked interactively by nmcli and is never in an argument or log.
    return ["/usr/bin/kitty","--hold","--config",str(CFG/"kitty/noxark.conf"),
            "--title","NoxArk Live Wi-Fi","/usr/bin/nmcli","--ask","device","wifi","connect",bssid,"private","yes"]


def main():
    if os.environ.get("NOXARK_LIVE")!="1" or os.getuid()!=1000:return 1
    try:
        listed=subprocess.run(["/usr/bin/nmcli","-t","-e","yes","-f","SSID,BSSID,SIGNAL,SECURITY",
                               "device","wifi","list","--rescan","auto"],capture_output=True,text=True,timeout=30,check=True)
        choices=candidates(listed.stdout)
        if not choices:
            subprocess.run(["notify-send","NoxArk Live Wi-Fi","No visible networks. Check the wireless switch and try again."],check=False)
            return 1
        menu=subprocess.run(["/usr/bin/wofi","--dmenu","--prompt","Connect to Wi-Fi (private)",
                             "--style",str(CFG/"wofi/style.css"),"--width","650","--height","440"],
                            input="\n".join(choices)+"\n",capture_output=True,text=True)
        if menu.returncode!=0:return 0
        selected=menu.stdout.rstrip("\n")
        if selected not in choices:return 0
        subprocess.Popen(connect_command(choices[selected]))
    except (OSError,subprocess.SubprocessError):
        subprocess.run(["notify-send","NoxArk Live Wi-Fi","Could not list networks. Try again or use nmcli."],check=False)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
