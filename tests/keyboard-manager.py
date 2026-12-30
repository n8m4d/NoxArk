#!/usr/bin/env python3
"""Test the full keyboard transaction with mock compositor, real private files and lock."""
import fcntl, json, os, pathlib, sys, tempfile
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'config'))
from keyboard_manager import Manager, KeyboardError, LAYOUTS

class Compositor:
    def __init__(self): self.layout='us';self.variant='intl'; self.file='';self.calls=[];self.failure=None
    def __call__(self,*args):
        if args[:2]==('-j','getoption'):
            key=args[2]; assert key in ('input.kb_layout','input.kb_variant','input.kb_file')
            result={'input.kb_layout':self.layout,'input.kb_variant':self.variant,'input.kb_file':self.file}[key]
            return json.dumps({'option':key,'str':result,'set':True})
        assert args[0]=='eval'
        self.calls.append(args[1]);self.layout,self.variant=next((v[1],v[2]) for v in LAYOUTS.values() if args[1]==f'hl.config({{input={{kb_layout="{v[1]}",kb_variant="{v[2]}"}}}})')
        if self.failure=='reject-once': self.failure=None; return 'error'
        return 'ok'

def rejects(action):
    try:action()
    except (KeyboardError,OSError):return
    raise AssertionError('operation unexpectedly succeeded')

with tempfile.TemporaryDirectory() as td:
    store=pathlib.Path(td);rel=store/'release';rel.mkdir();(store/'current').symlink_to(rel)
    (rel/'keyboard').write_text('us-intl\n');(rel/'managed.sha256').write_text('untouched')
    comp=Compositor()
    with patch.dict(os.environ,{'HYPRLAND_INSTANCE_SIGNATURE':'fake-session'}):
        mgr=Manager(rel,comp)
        assert mgr.current()==mgr.saved()=='us-intl'
        assert not mgr.path.exists() and not comp.calls # open and cancel without action
        comp.file="[[EMPTY]]"
        assert mgr.current()=="us-intl"
        comp.variant="[[EMPTY]]"
        assert mgr.current()=="us"
        comp.variant="intl"
        for value in ("/tmp/[[EMPTY]]", "custom.xkb", "null", "None", " "):
            comp.file=value
            rejects(lambda:mgr.apply("es"))
        assert not comp.calls and not mgr.path.exists()
        comp.file="[[EMPTY]]"
        for choice in ('us','latam','es','us-intl'):
            assert mgr.apply(choice)==choice and mgr.current()==mgr.saved()==choice and mgr.path.read_text()==choice+'\n'
            assert mgr.path.stat().st_mode&0o777==0o600
        assert (rel/'keyboard').read_text()=='us-intl\n' and (rel/'managed.sha256').read_text()=='untouched'
        rejects(lambda:mgr.apply('us;bad'))
        # Partial application rejected by eval: restores old map, preserves saved selection.
        comp.failure='reject-once';rejects(lambda:mgr.apply('latam'));assert mgr.current()==mgr.saved()=='us-intl'
        with patch.object(mgr,'persist',side_effect=OSError('synthetic failure')):
            rejects(lambda:mgr.apply('es'));assert mgr.current()==mgr.saved()=='us-intl'
        # Refuse custom/multiple layout, symlink replacement, concurrent deploy, inactive profile.
        comp.file='/custom/keymap';rejects(lambda:mgr.apply('es'));comp.file=''
        comp.layout='us,es';rejects(lambda:mgr.apply('es'));comp.layout='us'
        mgr.path.unlink();other=store/'do-not-touch';other.write_text('us-intl');mgr.path.symlink_to(other)
        rejects(lambda:mgr.apply('latam'));assert other.read_text()=='us-intl';mgr.path.unlink()
        fd=os.open(store/'.lock',os.O_RDWR);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:rejects(lambda:mgr.apply('es'))
        finally:os.close(fd)
        (store/'current').unlink();(store/'current').symlink_to(store/'another')
        rejects(lambda:mgr.apply('es'))
print('OK · Selector: apertura sin cambios, 4 mapas, persistencia 0600, rechazo, rollback tras fallo, bloqueo y aislamiento de perfil')
