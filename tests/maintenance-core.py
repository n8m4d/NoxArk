#!/usr/bin/env python3
"""No network, package DB changes, privilege or GUI."""
import importlib.util, json, os, pathlib, tempfile, time
from unittest.mock import patch
p=pathlib.Path(__file__).resolve().parents[1]/"config/maintenance_core.py"
spec=importlib.util.spec_from_file_location("maintenance_core",p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as tmp:
    m.STATE=pathlib.Path(tmp)/"noxark/maintenance"
    db=m.STATE/"testing"
    def fake(args, timeout=20, env=None):
        assert args==["checkupdates","--nocolor"] and env["CHECKUPDATES_DB"]==str(db)
        return 0,"bash 1 -> 2\nkitty 2 -> 3"
    with patch.object(m,"command",fake):
        assert m.query_updates(db)=={"ok":True,"items":["bash 1 -> 2","kitty 2 -> 3"]}
    for rc,out,ok in ((2,"",True),(1,"",False),(0,"",False),(0,"garbage",False)):
        with patch.object(m,"command",return_value=(rc,out)):
            assert m.query_updates(db)["ok"]==ok
    def feed(url,path):
        path.write_text('[{"name":"test"}]');return True
    m.state_dir()
    with patch.object(m,"fetch",feed),patch.object(m,"command",return_value=(0,"openssl\nopenssl\nfirefox")):
        assert m.query_audit(m.STATE/"audit")=={"ok":True,"items":["firefox","openssl"]}
    with patch.object(m,"fetch",return_value=False):
        assert not m.query_audit(m.STATE/"audit")["ok"]
    def news(url,path):
        path.write_text("<rss><channel><item><title>Test notice</title></item></channel></rss>");return True
    with patch.object(m,"fetch",news):
        assert m.query_news(m.STATE/"news")["items"]==["Test notice"]
    assert not m.automatic() and m.indicator(False)["class"]=="unknown"
    with patch.object(m,"query_updates",return_value={"ok":True,"items":["bash 1 -> 2"]}),patch.object(m,"query_audit",return_value={"ok":True,"items":[]}),patch.object(m,"query_news",return_value={"ok":True,"items":["Test"]}):
        assert m.check(auto=True)==0 and not (m.STATE/"results.json").exists()
        assert m.check()==0
        assert m.indicator(False)["class"]=="pending" and not m.due()
        assert (m.STATE/"results.json").stat().st_mode&0o777==0o600
    with m.lock():
        assert m.check()==3
    result=m.read("results.json"); result["audit"]={"ok":False,"items":[]}
    m.atomic("results.json",result)
    assert m.indicator(False)["class"]=="unknown"
    assert not m.due() and m.due(result["checked"]+7201)
    result["audit"]={"ok":True,"items":["openssl"]}; m.atomic("results.json",result)
    assert m.indicator(False)["class"]=="alert"
    result["checked"]=time.time()-m.DAY-10;result["audit"]["items"]=[];m.atomic("results.json",result)
    assert m.indicator(False)["class"]=="unknown"
    m.atomic("automatic.json",True)
    with patch.object(m.subprocess,"Popen") as launch:
        m.indicator();assert launch.call_count==1 and launch.call_args.args[0][-1]=="check-auto"
    (m.STATE.parent/"profile").write_text("teaching\n")
    with patch.object(m.subprocess,"Popen") as launch:
        assert m.indicator()["class"]=="private" and not launch.called
    (m.STATE.parent/"profile").unlink()
    m.atomic("automatic.json",False)
    assert not m.automatic()
    target=pathlib.Path(tmp)/"outside"; target.write_text("unknown")
    (m.STATE/"results.json").unlink()
    (m.STATE/"results.json").symlink_to(target)
    assert m.read("results.json",{})=={}
    m.atomic("results.json",result)
    assert target.read_text()=="unknown" and not (m.STATE/"results.json").is_symlink()
print("OK · Checkupdates aislado, fuentes oficiales simuladas, caché privada, errores, caducidad, opt-in y Clase")
