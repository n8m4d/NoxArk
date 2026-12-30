#!/usr/bin/env python3
"""Actual libxkbcommon keymap and compose checks; no device access or OS changes."""
import ctypes as C
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config"))
from keyboard_view import keys, ROWS, WIDTH, SPECIAL, CARDS
from keyboard_manager import LAYOUTS
assert set(CARDS)==set(LAYOUTS)
assert all(sum(WIDTH.get(c,1) for c in row)==15 for row in ROWS)

from ctypes.util import find_library
L=C.CDLL(find_library('xkbcommon') or 'libxkbcommon.so.0')
class Names(C.Structure):
    _fields_=[(n,C.c_char_p) for n in ['rules','model','layout','variant','options']]
def fn(name,restype,argtypes):
    f=getattr(L,name);f.restype=restype;f.argtypes=argtypes;return f
ptr=C.c_void_p
ctx=fn('xkb_context_new',ptr,[C.c_int])(0)
assert ctx
new=fn('xkb_keymap_new_from_names',ptr,[ptr,C.POINTER(Names),C.c_int])
state_new=fn('xkb_state_new',ptr,[ptr]); key_sym=fn('xkb_state_key_get_one_sym',C.c_uint32,[ptr,C.c_uint32]); update=fn('xkb_state_update_key',C.c_int,[ptr,C.c_uint32,C.c_int])
getname=fn('xkb_keysym_get_name',C.c_int,[C.c_uint32,C.c_char_p,C.c_size_t]); state_free=fn('xkb_state_unref',None,[ptr]); keymap_free=fn('xkb_keymap_unref',None,[ptr]); context_free=fn('xkb_context_unref',None,[ptr])
ct=fn('xkb_compose_table_new_from_locale',ptr,[ptr,C.c_char_p,C.c_int])(ctx,b'C.UTF-8',0)
assert ct
compose_new=fn('xkb_compose_state_new',ptr,[ptr,C.c_int]);feed=fn('xkb_compose_state_feed',C.c_int,[ptr,C.c_uint32]);status=fn('xkb_compose_state_get_status',C.c_int,[ptr]);utf8=fn('xkb_compose_state_get_utf8',C.c_int,[ptr,C.c_char_p,C.c_size_t]);free_compose=fn('xkb_compose_state_unref',None,[ptr]);free_table=fn('xkb_compose_table_unref',None,[ptr])
def name(sym):
    buf=C.create_string_buffer(100); assert getname(sym,buf,len(buf))>0; return buf.value.decode()
def composed(a,b):
    state=compose_new(ct,0);assert state
    try:
        feed(state,a);assert status(state)==1
        feed(state,b);assert status(state)==2
        buf=C.create_string_buffer(32);utf8(state,buf,len(buf));return buf.value.decode('utf8')
    finally:free_compose(state)
try:
    for layout,variant in [('us','intl'),('us',''),('latam',''),('es','')]:
        keymap=new(ctx,C.byref(Names(b'evdev',b'pc105',layout.encode(),variant.encode(),b'')),0);assert keymap,(layout,variant)
        state=state_new(keymap);assert state
        try:
            ident = "us-intl" if variant else layout
            to_unicode = fn("xkb_keysym_to_utf32", C.c_uint32, [C.c_uint32])
            for shifted in (False, True):
                update(state,50,int(shifted))
                labels,dead=keys(ident,shifted)
                for row in ROWS:
                    for code in row:
                        if code in SPECIAL: continue
                        sym=key_sym(state,code)
                        assert (code in dead)==name(sym).startswith("dead_"),(ident,shifted,code)
                        if code not in dead:
                            assert chr(to_unicode(sym)).upper()==labels[code].upper(),(ident,shifted,code)
            update(state,50,0)
            if layout in ("latam","es"):
                update(state,108,1)
                assert name(key_sym(state,24 if layout=="latam" else 11))=="at"
                update(state,108,0)
            apostrophe=key_sym(state,48) # evdev KEY_APOSTROPHE + 8
            if (layout,variant)==('us','intl'):
                assert name(apostrophe)=='dead_acute',name(apostrophe)
                assert composed(apostrophe,key_sym(state,26))=='é' # KEY_E + 8
                assert composed(apostrophe,key_sym(state,65))=="'" # space
                update(state,50,1) # left shift pressed
                tilde=key_sym(state,49);update(state,50,0)
                assert name(tilde)=='dead_tilde',name(tilde)
                assert composed(tilde,key_sym(state,57))=='ñ'
            elif layout=='us': assert name(apostrophe)=='apostrophe'
        finally: state_free(state);keymap_free(keymap)
finally:free_table(ct);context_free(ctx)
print('OK · XKB real: US International (é, ñ, apóstrofo), US estándar, Latam y ES compilan')
