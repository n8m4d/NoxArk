#!/usr/bin/env python3
import importlib.machinery,importlib.util
from pathlib import Path
import os,tempfile
loader=importlib.machinery.SourceFileLoader("nxsandbox",str(Path(__file__).resolve().parents[1]/"config/nx-sandbox"))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
with tempfile.TemporaryDirectory() as td:
    os.environ["XDG_DATA_HOME"]=td
    p=m.create("case-01");assert p.stat().st_mode & 0o777==0o700
    assert m.names()==["case-01"]
    try:m.create("../escape");raise AssertionError("name")
    except ValueError:pass
    (m.base()/"evil").symlink_to(Path(td))
    assert m.names()==["case-01"]
    try:m.open_workspace("evil");raise AssertionError("symlink")
    except OSError:pass
    source=Path(td)/"input.txt";source.write_text("synthetic")
    m.import_file("case-01",source)
    assert (p/"input.txt").read_text()=="synthetic"
    try:m.import_file("case-01",source);raise AssertionError("overwrite")
    except FileExistsError:pass
    fd=m.open_workspace("case-01")
    m.validate_tree(fd)
    (p/"link").symlink_to(source)
    try:m.validate_tree(fd);raise AssertionError("symlink tree")
    except ValueError:pass
    (p/"link").unlink()
    os.link(source,p/"hardlink")
    try:m.validate_tree(fd);raise AssertionError("hardlink tree")
    except ValueError:pass
    (p/"hardlink").unlink()
    os.close(fd)
    for readonly in [True,False]:
        args=m.args_for(4,readonly,5,6,["/usr/bin/bash"])
        assert "--unshare-net" in args and "--unshare-user" in args and "--clearenv" in args
        assert "--new-session" in args and "--disable-userns" in args and "--cap-drop" in args
        assert ("--ro-bind-fd" if readonly else "--bind-fd") in args
        assert "--share-net" not in args and "/home" not in args and "/run" not in args
print("OK · directorios privados, rechazo de enlaces/rutas, importación sin sobrescribir y argumentos aislados")
