#!/usr/bin/env python3
"""G-02: the outguess blank control.  Run in WSL (outguess at /tmp/og/outguess/outguess)."""
import hashlib
import os
import subprocess
import sys

from PIL import Image

OG = "/tmp/og/outguess/outguess"
D = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/g02"
W, H, Q = 2400, 3600, 92


def sha(b, n=None):
    return hashlib.sha256(b[:n] if n else b).hexdigest()[:12]


def extract(path, tag):
    out = os.path.join(D, tag + ".out")
    if os.path.exists(out):
        os.remove(out)
    r = subprocess.run([OG, "-r", path, out], capture_output=True, text=True)
    if not os.path.exists(out):
        return tag, None, r.stdout.strip()[:60] + r.stderr.strip()[:60]
    b = open(out, "rb").read()
    return tag, b, r.stdout.strip()[:60]


def controls():
    """Blank and noise controls at the released geometry, q=92, 4:2:0 like the colour pages."""
    specs = [
        ("ctl_white", "RGB", (255, 255, 255), 2),
        ("ctl_grey", "L", 128, None),
        ("ctl_black", "L", 0, None),
    ]
    made = []
    for tag, mode, fill, subs in specs:
        p = os.path.join(D, tag + ".jpg")
        im = Image.new(mode, (W, H), fill)
        kw = dict(quality=Q)
        if subs is not None:
            kw["subsampling"] = subs
        im.save(p, "JPEG", **kw)
        made.append((tag, p, os.path.getsize(p)))
    # a noise control: same geometry, maximally different coefficients
    import random
    rng = random.Random(3301)
    p = os.path.join(D, "ctl_noise.jpg")
    im = Image.new("L", (W, H))
    im.putdata(bytes(rng.randrange(256) for _ in range(W * H)))
    im.save(p, "JPEG", quality=Q)
    made.append(("ctl_noise", p, os.path.getsize(p)))
    return made


def main():
    res = {}
    print("== provenance gate")
    for n in ("0", "4", "26"):
        p = os.path.join(D, n + ".jpg")
        im = Image.open(p)
        print("  page %-3s %dx%d mode %s  bytes %d" % (n, im.width, im.height, im.mode,
                                                       os.path.getsize(p)))
    print("== controls")
    made = controls()
    for tag, p, sz in made:
        im = Image.open(p)
        print("  %-10s %dx%d mode %-4s bytes %d" % (tag, im.width, im.height, im.mode, sz))
    print("== outguess -r")
    for n in ("0", "4", "26"):
        tag, b, msg = extract(os.path.join(D, n + ".jpg"), "page" + n)
        res[tag] = b
        print("  %-10s %s" % (tag, "EMPTY (%s)" % msg if b is None else
                              "%d bytes  sha %s  sha[0:1417] %s" % (len(b), sha(b), sha(b, 1417))))
    for tag, p, sz in made:
        t, b, msg = extract(p, tag)
        res[t] = b
        print("  %-10s %s" % (t, "EMPTY (%s)" % msg if b is None else
                              "%d bytes  sha %s  sha[0:1417] %s" % (len(b), sha(b), sha(b, 1417))))
    print("== prefix equality")
    ref = res.get("page0")
    if ref:
        for k, v in res.items():
            if v is None or k == "page0":
                continue
            n = 0
            for a, bch in zip(ref, v):
                if a != bch:
                    break
                n += 1
            print("  page0 vs %-10s shared leading bytes %d" % (k, n))


if __name__ == "__main__":
    main()
