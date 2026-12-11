"""Decode stage07 and stage09 properly: strip the HTML comment / PGP armour, then hex-decode the body only."""
import binascii
import hashlib
import os
import re

T = r"C:/Users/Admin/AppData/Local/Temp/titan"
HEX = b"0123456789abcdefABCDEF"


def body(raw: bytes) -> bytes:
    # HTML comment form: "<!--761-->\nffd8ffe0..."
    m = re.match(rb"^<!--\d+-->\s*", raw)
    if m:
        return raw[m.end():]
    # PGP signed message: hex starts after the blank line following the armour header
    m = re.search(rb"-----BEGIN PGP SIGNED MESSAGE-----\r?\n(?:[^\r\n]*\r?\n)*\r?\n", raw)
    if m:
        end = raw.find(b"-----BEGIN PGP SIGNATURE-----")
        return raw[m.end():end if end > 0 else len(raw)]
    return raw


for name in ("stage07", "stage09"):
    raw = open(os.path.join(T, name + ".raw"), "rb").read()
    b = body(raw)
    h = bytes(c for c in b if c in HEX)
    print(f"{name}: raw {len(raw)} B, body {len(b)} B, hex chars {len(h)}, hex fraction {len(h)/max(1,len(b)):.4f}")
    if len(h) % 2:
        h = h[:-1]
    d = binascii.unhexlify(h)
    print(f"   decoded {len(d)} B magic {d[:4].hex()} sha {hashlib.sha256(d).hexdigest()[:16]}")
    print(f"   SOI {d.count(b'\xff\xd8\xff')}  EOI {d.count(b'\xff\xd9')}  ID3 {d.count(b'ID3')}")
    open(os.path.join(T, name + "_body.bin"), "wb").write(d)
    # member split if it is a JPEG container
    i, mem = 0, []
    while True:
        s = d.find(b"\xff\xd8\xff", i)
        if s < 0:
            break
        e = d.find(b"\xff\xd9", s + 3)
        if e < 0:
            mem.append((s, len(d)))
            break
        mem.append((s, e + 2))
        i = e + 2
    print(f"   members: {len(mem)}  first five {mem[:5]}  total covered {sum(e-s for s, e in mem)}/{len(d)}")
