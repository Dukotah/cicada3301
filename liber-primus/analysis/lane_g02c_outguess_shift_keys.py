#!/usr/bin/env python3
"""G-02c: shift the strokes by 1 px (whitespace and geometry unchanged), and try the
three passphrases that the 13-key sweep never covered.

If the 1417-byte prefix is carried by blank/inter-line coefficients, a 1-pixel stroke
shift must leave it intact.  If it is carried by stroke coefficients, it must break.
Either answer closes the "shared prefix = hidden payload" claim, because it says what
the prefix is a function of.
"""
import hashlib
import os
import subprocess

from PIL import Image

OG = "/tmp/og/outguess/outguess"
D = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/g02"
Q = 92
PASSES = ["33011033", "firfumferenfe", "pilgrim"]


def run(path, tag, key=None):
    out = os.path.join(D, tag + ".out")
    if os.path.exists(out):
        os.remove(out)
    cmd = [OG, "-r"] + (["-k", key] if key else []) + [path, out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    b = open(out, "rb").read() if os.path.exists(out) else None
    hdr = [l.strip() for l in r.stderr.splitlines() if "Steg retrieve" in l or "too long" in l]
    return b, " | ".join(hdr)


def main():
    src = os.path.join(D, "0.jpg")
    im = Image.open(src).convert("RGB")
    W, H = im.size
    x0, y0, x1, y1 = 60, 620, 2340, 2980
    reg = im.crop((x0, y0, x1 + 1, y1 + 1))
    sh = im.copy()
    sh.paste((255, 255, 255), (x0, y0, x1 + 2, y1 + 2))
    sh.paste(reg, (x0 + 1, y0))
    p = os.path.join(D, "D_shift1px.jpg")
    sh.save(p, "JPEG", quality=Q, subsampling=2)

    ref, refh = run(src, "p0again")
    print("page0        %s  %s" % ("EMPTY" if ref is None else "%d B" % len(ref), refh))
    got, h2 = run(p, "D_shift1px")
    print("D_shift1px   %s  %s" % ("EMPTY" if got is None else "%d B" % len(got), h2))
    if ref and got:
        n = 0
        for a, b in zip(ref, got):
            if a != b:
                break
            n += 1
        print("shared leading bytes: %d" % n)
    print("\n== passphrases never tried (13-key sweep stopped short of these)")
    for k in PASSES:
        for pg in ("0", "4", "26"):
            path = os.path.join(D, pg + ".jpg")
            b, hdr = run(path, "k_%s_%s" % (k, pg), key=k)
            tag = "EMPTY" if b is None else "%d B sha %s" % (len(b), hashlib.sha256(b).hexdigest()[:12])
            print("  page %-2s key %-16s %-22s %s" % (pg, k, tag, hdr))


if __name__ == "__main__":
    main()
