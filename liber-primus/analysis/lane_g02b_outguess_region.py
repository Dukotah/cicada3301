#!/usr/bin/env python3
"""G-02b: which image region carries the 1417-byte shared prefix?

The blank control cannot settle it: on a blank page outguess's capacity check fails
(58152 > 16875), so the extraction never runs.  Instead hold everything fixed and move
the noise around:

  ctl_reenc     page 0 re-encoded at q=92 with no change at all -- necessary control:
                if re-encoding alone kills the prefix, the region tests say nothing.
  A_noise_text  page 0 with the rune region replaced by noise, margins/header untouched.
  B_noise_marg  page 0 with everything OUTSIDE the rune region replaced by noise, runes
                untouched.

If the prefix is a function of the identical blank margins, A keeps it and B loses it.
If it is a function of the runes, the reverse.  Both outcomes are informative; neither
requires Ghostscript.
"""
import hashlib
import os
import random
import subprocess

from PIL import Image

OG = "/tmp/og/outguess/outguess"
D = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/g02"
Q = 92


def sha(b, n=None):
    return hashlib.sha256(b[:n] if n else b).hexdigest()[:12]


def run(path, tag):
    out = os.path.join(D, tag + ".out")
    if os.path.exists(out):
        os.remove(out)
    r = subprocess.run([OG, "-r", path, out], capture_output=True, text=True)
    hdr = ""
    for line in r.stderr.splitlines():
        if "Steg retrieve" in line or "too long" in line:
            hdr += line.strip() + " | "
    b = open(out, "rb").read() if os.path.exists(out) else None
    return tag, b, hdr


def main():
    src = os.path.join(D, "0.jpg")
    im = Image.open(src).convert("RGB")
    W, H = im.size
    g = im.convert("L")
    # bounding box of ink (dark pixels), so the margin region is defined by the page itself
    px = g.load()
    x0, y0, x1, y1 = W, H, -1, -1
    for y in range(0, H, 4):
        for x in range(0, W, 4):
            if px[x, y] < 100:
                x0 = min(x0, x); x1 = max(x1, x)
                y0 = min(y0, y); y1 = max(y1, y)
    print("ink bbox (sampled): x %d..%d  y %d..%d  of %dx%d" % (x0, x1, y0, y1, W, H))
    rng = random.Random(3301)

    # necessary control: pure re-encode
    p = os.path.join(D, "ctl_reenc.jpg")
    im.save(p, "JPEG", quality=Q, subsampling=2)

    # A: noise inside the ink bbox, margins untouched
    a = im.copy()
    pa = a.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v = rng.randrange(256)
            pa[x, y] = (v, v, v)
    pA = os.path.join(D, "A_noise_text.jpg")
    a.save(pA, "JPEG", quality=Q, subsampling=2)

    # B: noise outside the ink bbox, runes untouched
    b = im.copy()
    pb = b.load()
    for y in range(H):
        outside_y = y < y0 or y > y1
        for x in range(W):
            if outside_y or x < x0 or x > x1:
                v = rng.randrange(256)
                pb[x, y] = (v, v, v)
    pB = os.path.join(D, "B_noise_marg.jpg")
    b.save(pB, "JPEG", quality=Q, subsampling=2)

    print("== outguess -r")
    res = {}
    for tag, path in (("page0", src), ("ctl_reenc", p), ("A_noise_text", pA), ("B_noise_marg", pB)):
        t, blob, hdr = run(path, tag)
        res[tag] = blob
        print("  %-13s %-10s %s" % (tag, "EMPTY" if blob is None else "%d B sha %s" % (len(blob), sha(blob)), hdr))
        print("                 %s" % ("" if blob is None else "first 32 bytes hex %s" % blob[:32].hex()))
    print("== shared leading bytes with page 0")
    ref = res["page0"]
    for k, v in res.items():
        if v is None or k == "page0":
            continue
        n = 0
        for x, y in zip(ref, v):
            if x != y:
                break
            n += 1
        print("  %-13s %d" % (k, n))


if __name__ == "__main__":
    main()
