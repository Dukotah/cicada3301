#!/usr/bin/env python3
"""Lane 130 -- `BOOT/3301.IMG` is a gzip'd cpio initramfs: the Cicada OS userland, from the author's build.

Lane 129 pulled `3301.iso` and found the row the inventory called never-held.  `BOOT/3301.IMG` turns out not to be
an ext2 image but a **gzip stream whose header mtime is 2013-01-04 04:18:33**, wrapping an 8 324 608-byte newc cpio
archive.  That is the boot environment the author built: the scripts the ISO actually runs, which is the closest
thing in the corpus to "the program the puzzle was made with".

This lane unpacks it (pure Python; no cpio binary here), lists every entry with its recorded mtime, and flags the
files worth reading: shell scripts, anything under `tmp/` or `usr_local_bin/`, and any file whose name or content
mentions the puzzle's own vocabulary (rune, gematria, prime, 3301, pad, key).

Usage: python3 lane_3301img.py [list|extract]
"""
from __future__ import annotations

import os
import sys
import time

SRC = "/tmp/3301.img"
OUT = "/tmp/3301root"
INTEREST = ("rune", "gemat", "prime", "3301", "pad", "key", "cipher", "liber", "cica", "book")


def entries(data):
    i = 0
    while i + 110 <= len(data):
        if data[i:i + 6] not in (b"070701", b"070702"):
            break
        hdr = data[i + 6:i + 110]
        try:
            f = [int(hdr[j:j + 8], 16) for j in range(0, 104, 8)]
        except ValueError:
            break
        mode, uid, gid, nlink, mtime, filesize = f[1], f[2], f[3], f[4], f[5], f[6]
        namesize, check = f[11], f[12]  # newc: 11 = c_namesize
        name = data[i + 110:i + 110 + namesize - 1].decode("latin-1")
        start = i + 110 + namesize
        start = (start + 3) & ~3
        body = data[start:start + filesize]
        yield name, mode, mtime, body
        i = (start + filesize + 3) & ~3


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "list"
    data = open(SRC, "rb").read()
    acc = list(entries(data))
    files = [(n, m, t, b) for n, m, t, b in acc if not n.endswith("/") or len(b)]
    print("entries %d (%d non-empty)  archive %d B" % (len(acc), len(files), len(data)))
    if mode == "extract":
        os.makedirs(OUT, exist_ok=True)
    flagged = []
    for name, mode_, mtime, body in acc:
        if not body:
            continue
        if mode == "extract":
            dest = os.path.join(OUT, name.lstrip("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            open(dest, "wb").write(body)
            os.utime(dest, (mtime, mtime))
        text = b""
        if body[:2] == b"#!" or name.endswith((".sh", ".txt", ".cfg", ".conf")):
            text = body[:200000]
        low = name.lower()
        hit = [k for k in INTEREST if k in low or (text and k.encode() in text.lower())]
        if hit or name.startswith(("tmp/", "usr_local_bin/", "etc/init")):
            flagged.append((name, len(body), mtime, hit, body[:200]))
    for name, size, mtime, hit, head in flagged:
        print("%9d  %s  %s  %s" % (size, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(mtime)),
                                   name, ",".join(hit) or "-"))
        if head.startswith(b"#!") or b"3301" in head[:200]:
            for line in head.decode("latin-1", "replace").splitlines()[:6]:
                if all(32 <= ord(ch) < 127 for ch in line):
                    print("        | " + line[:150])
    return 0


if __name__ == "__main__":
    sys.exit(main())
