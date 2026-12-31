#!/usr/bin/env python3
import importlib.machinery
import importlib.util
import contextlib
from pathlib import Path
import tempfile
import os
import time
import json
loader=importlib.machinery.SourceFileLoader("nx_net",str(Path(__file__).resolve().parents[1]/"config/nx-net"))
spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec)
loader.exec_module(m)
r=("wg0","10.12.0.2");v=("connected",["wg0"],False)
assert m.result(r,v)["class"]=="unverified"
assert m.result(r,v,("203.0.113.5",True,10))["class"]=="verified"
assert m.result(r,v,("203.0.113.5",False,10))["class"]=="not-mullvad"
assert m.result(("wlan0","192.168.1.10"),("disconnected",[],False))["class"]=="local"
assert m.result(("", ""),("unknown",[],False))["class"]=="offline"
assert "203.0.113.5" not in json.dumps(m.result(r,v,("203.0.113.5",True,10),True))
assert m.response_data('{"ip":"203.0.113.5","mullvad_exit_ip":true}')==("203.0.113.5",True)
assert m.response_data('{"ip":"bad","mullvad_exit_ip":true}') is None
assert m.response_data('{"ip":"203.0.113.5","mullvad_exit_ip":"true"}') is None
with tempfile.TemporaryDirectory() as td:
    os.environ["XDG_RUNTIME_DIR"]=td
    key=m.fingerprint(r,v)
    p=m.cache_path()
    p.write_text(json.dumps({"key":key,"time":time.monotonic(),"ip":"203.0.113.5","mullvad":True}))
    assert m.cache_read(key)[:2]==("203.0.113.5",True)
    assert m.cache_read(m.fingerprint(r,("disconnected",[],False))) is None
    p.write_text(json.dumps({"key":key,"time":time.monotonic()-100,"ip":"203.0.113.5","mullvad":True}))
    assert m.cache_read(key) is None
m.run=lambda args,timeout=3: 'Powered: yes' if args[-1]=='show' else 'Device 00:00:00:00:00:01 ejemplo'
assert m.bt()["text"]=="BT 1"
with tempfile.TemporaryDirectory() as td:
    os.environ["XDG_STATE_HOME"]=td
    os.environ["XDG_RUNTIME_DIR"]=td
    state=Path(td)/"noxark";state.mkdir()
    assert not m.privacy_hidden()
    (state/"profile").write_text("teaching\n")
    assert m.privacy_hidden() # migration only, not a profile selector
    assert m.set_privacy(False,signal=False)==0 and not m.privacy_hidden()
    assert m.set_privacy(True,signal=False)==0 and m.privacy_hidden()
    assert m.privacy_indicator()["class"]=="hidden"
    assert m.check()==0 # hidden never fetches external IP
    assert "10.12.0.2" not in json.dumps(m.result(r,v,hidden=True))
    assert "wg0" not in json.dumps(m.result(r,v,hidden=True))
    assert m.set_privacy(False,signal=False)==0 and not m.privacy_hidden()
    assert (state/"profile").read_text()=="teaching\n" # leave rollback data alone

print("OK · VPN estado local, verificación separada, caché invalidada, IP privada, Bluetooth simulado")
