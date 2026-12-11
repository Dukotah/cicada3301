"""Split the two JPEG containers in the circulating page set and identify their members (no PIL needed)."""
import hashlib
import os

D = r"C:/Users/Admin/AppData/Local/Temp/rel"
OUT = r"C:/Users/Admin/AppData/Local/Temp/rel_members"
os.makedirs(OUT, exist_ok=True)


def members(b):
    out = []
    i = 0
    while True:
        s = b.find(b"\xff\xd8\xff", i)
        if s < 0:
            break
        e = b.find(b"\xff\xd9", s + 3)
        if e < 0:
            out.append((s, len(b)))
            break
        out.append((s, e + 2))
        i = e + 2
    return out


def dims(b):
    """Walk the marker segments to the frame header and read height/width."""
    i = 2
    n = len(b)
    while i < n - 1:
        if b[i] != 0xFF:
            i += 1
            continue
        m = b[i + 1]
        if m in (0xD8, 0xD9) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        if i + 4 > n:
            break
        ln = (b[i + 2] << 8) | b[i + 3]
        if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            if i + 9 <= n:
                h = (b[i + 5] << 8) | b[i + 6]
                w = (b[i + 7] << 8) | b[i + 8]
                comps = b[i + 9]
                return w, h, comps, hex(m)
            break
        i += 2 + ln
    return None


for name in ("0_loss_of_divinity_1.jpg", "0_wisdom.jpg"):
    p = os.path.join(D, name)
    b = open(p, "rb").read()
    ms = members(b)
    print(f"{name}: {len(b)} bytes, {len(ms)} members")
    for k, (s, e) in enumerate(ms):
        chunk = b[s:e]
        i = chunk.find(b"JFIF")
        jfif = chunk[i:i + 5] if i >= 0 else b""
        info = dims(chunk)
        print(f"   [{k}] {s:>9}..{e:<9} {e-s:>9} B  sha {hashlib.sha256(chunk).hexdigest()[:16]}"
              f"  dims {info}  {jfif!r}")
        open(os.path.join(OUT, f"{name.replace('.jpg','')}_m{k}.jpg"), "wb").write(chunk)
    gaps = [(ms[k + 1][0] - ms[k][1]) for k in range(len(ms) - 1)]
    print(f"   gaps between members: {gaps}")
