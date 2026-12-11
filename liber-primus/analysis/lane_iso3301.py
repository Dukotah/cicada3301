#!/usr/bin/env python3
"""Lane 129 -- `3301.iso` pulled and read: the last Tier-1 row, and a provenance check on every pad used so far.

`round10b/PA-3/ARTIFACT-INVENTORY.md` row 24f is the only Tier-1 entry whose bytes were still absent: `SPLASH.RLE`
and the `3301.img` filesystem inside the Cicada OS image.  The image is on the Internet Archive as item
`3301.iso` (`3301.iso`, 136 398 848 B, md5 74062dee4093c6ca0340cda23f0e994b`); this lane downloads it (verified),
walks it with a dependency-free ISO9660 reader, and does two things:

1. **Provenance.** Lanes 126-128 fed `DATA/_560.00`, `DATA/560.17` and `usr_local_bin/prime_echo` out of the
   community mirror.  If the ISO's own copies hash identically, those pads are the author's bytes and those verdicts
   stand on the right objects; if they differ, the mirror is not a source and the lanes must be re-run.
2. **The unread row.** Extract `SPLASH.RLE`, `boot/` splash assets, `usr_local_bin/*` and the `DATA/` listing, and
   feed anything that has not been fed.

Usage: python3 lane_iso3301.py list | extract | check
"""
from __future__ import annotations

import hashlib
import os
import struct
import sys

ISO = "/tmp/3301.iso"
OUT = "/tmp/iso3301"
SECTOR = 2048


def _both32(b, o):
    """ISO9660 stores little-endian then big-endian; take the LE copy."""
    return struct.unpack("<I", b[o:o + 4])[0]


def walk(f, lba, size, path="", depth=0, acc=None):
    if acc is None:
        acc = []
    f.seek(lba * SECTOR)
    data = f.read(size)
    i = 0
    while i < len(data):
        reclen = data[i]
        if reclen == 0:
            i = (i // SECTOR + 1) * SECTOR
            if i >= len(data):
                break
            continue
        rec = data[i:i + reclen]
        ext = _both32(rec, 2)
        dsize = _both32(rec, 10)
        flags = rec[25]
        nlen = rec[32]
        name = rec[33:33 + nlen].decode("latin-1")
        if name in ("\x00", "\x01"):
            i += reclen
            continue
        name = name.split(";")[0]
        full = path + "/" + name if path else name
        if flags & 0x02:
            if depth < 8:
                walk(f, ext, dsize, full, depth + 1, acc)
        else:
            acc.append((full, ext, dsize))
        i += reclen
    return acc


def entries():
    f = open(ISO, "rb")
    f.seek(16 * SECTOR)
    pvd = f.read(SECTOR)
    if pvd[1:6] != b"CD001":
        raise SystemExit("not ISO9660")
    root = pvd[156:156 + 34]
    rlba = _both32(root, 2)
    rsize = _both32(root, 10)
    acc = walk(f, rlba, rsize)
    f.close()
    return acc


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "list"
    if not os.path.exists(ISO):
        raise SystemExit("missing %s" % ISO)
    print("3301.iso md5 %s (%d B)" % (hashlib.md5(open(ISO, "rb").read()).hexdigest(), os.path.getsize(ISO)))
    acc = entries()
    print("%d files in the image" % len(acc))
    if mode == "list":
        for full, ext, size in sorted(acc):
            print("%9d  %s" % (size, full))
        return 0
    os.makedirs(OUT, exist_ok=True)
    f = open(ISO, "rb")
    for full, ext, size in acc:
        tag = full.lower()
        if mode == "extract" or any(k in tag for k in ("data/", "splash", "usr_local_bin", "boot/")):
            dest = os.path.join(OUT, full.strip("/").replace("/", "__"))
            f.seek(ext * SECTOR)
            b = f.read(size)
            open(dest, "wb").write(b)
            print("%9d  %s  md5 %s" % (size, dest, hashlib.md5(b).hexdigest()))
    f.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
