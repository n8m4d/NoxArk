"""Compact XKB reference. Base and Shift levels for the four shipped layouts."""
CARDS = {
    "us-intl": ("US International", "Acentos combinables"),
    "us": ("US estándar", "Símbolos directos"),
    "latam": ("Latinoamérica", "Español latinoamericano"),
    "es": ("España", "Español de España"),
}
# Reference rows use XKB positions, independent of physical ANSI/ISO key shapes.
US = ("`1234567890-=[];'\\,./", '~!@#$%^&*()_+{}:"|<>?')
SYMBOLS = {
    "us-intl": US, "us": US,
    "latam": ("|1234567890'¿´+ñ{},.-", '°!"#$%&/()=?¡¨*Ñ[];:_'),
    "es": ("º1234567890'¡`+ñ´ç,.-", 'ª!"·$%&/()=?¿^*Ñ¨Ç;:_'),
}
DEAD = {
    "us-intl": ({49,48}, {49,15,48}), "us": (set(),set()),
    "latam": ({34},{34}), "es": ({34,48},{34,48}),
}
HINTS = {
    "us-intl": "Combina ' + e → é    ·    ~ + n → ñ    ·    ' + espacio → '",
    "us": "Las comillas y la tilde se escriben directamente.",
    "latam": "Combina ´ + e → é    ·    Mayús + 2 → \"    ·    AltGr + Q → @",
    "es": "Combina ´ + e → é    ·    Mayús + 3 → ·    ·    AltGr + 2 → @",
}
ROWS = [
    [49,*range(10,22),22], [23,*range(24,36),51],
    [66,*range(38,49),36], [50,*range(52,62),62],
]
SPECIAL = {22:"⌫",23:"Tab",66:"Caps",36:"Enter",50:"Shift",62:"Shift"}
WIDTH = {22:2,23:2,66:2,36:2,50:2,62:3}

def keys(layout, shift=False):
    symbols = SYMBOLS[layout][int(shift)]
    labels = dict(zip([49,*range(10,22),34,35,47,48,51,59,60,61],symbols, strict=True))
    for start, letters in [(24,"QWERTYUIOP"),(38,"ASDFGHJKL"),(52,"ZXCVBNM")]:
        labels.update(enumerate(letters,start))
    labels.update(SPECIAL)
    return labels, DEAD[layout][int(shift)]
