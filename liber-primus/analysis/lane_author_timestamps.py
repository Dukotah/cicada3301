#!/usr/bin/env python3
"""Lane 131 -- the author's own machine timestamps, as seeds: the first seed class taken from her build, not guessed.

Every prior clock sweep in this project guessed a window ("the release minute +- a year").  Lane 130 unpacked the
Cicada OS initramfs and found something the corpus never had: **eight Unix timestamps recorded on the author's
machine while she assembled the ISO**.  They are not release times, they are file mtimes and one OpenPGP signature
creation time, and the clusters say what they are: the signature at 00:08:11, `message.txt.asc` at 00:08:46 and
`message.txt` at 00:08:57 on 2013-01-03 are one signing session; `tmp/wisdom` at 01:23:42 and `tmp/folly` at
01:25:10 are another.  Two build sessions an hour apart, on the day before the initramfs was packed.

    prime_echo mtime      2012-12-30T00:31:01Z
    cicada mtime          2013-01-02T12:02:16Z
    message.txt.asc       2013-01-03T00:08:46Z
    message.txt           2013-01-03T00:08:57Z
    tmp/wisdom            2013-01-03T01:23:42Z
    OpenPGP signature     2013-01-03T00:08:11Z   (key 7A35090F, from the signature packet in message.txt.asc)
    tmp/folly             2013-01-03T01:25:10Z
    initramfs gzip header 2013-01-04T04:18:33Z

A seed hypothesis needs a *state*, and a file mtime is the state of the machine's clock at the moment the author
wrote the file.  If any generator call in the puzzle took `time(NULL)` as its seed, these are the eight values it
could have taken, and they are prior-weighted far above an arbitrary second.

Families and conventions follow the existing clock lanes so the numbers are comparable: glibc `random()` TYPE_3
raw % 29; CPython `init_by_array`; `java.util.Random.nextLong`/`nextInt(29)`; MT19937 `init_genrand` % 29; `lrand48`
% 29; SHA-256 counter over the second.  The null for each family is 60 random seconds in the same era, scored the
same way, so each cell is judged against its own family at the same len(K).

Usage: python3 lane_author_timestamps.py [n] [nnull]
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
IMG = "/tmp/3301.img"
GZ = "/tmp/iso3301/BOOT__3301.IMG"

WANT = {
    "prime_echo mtime": ("usr/local/bin/prime_echo", None),
    "cicada mtime": ("usr/local/bin/cicada", None),
    "message.txt.asc mtime": ("usr/local/bin/message.txt.asc", None),
    "message.txt mtime": ("usr/local/bin/message.txt", None),
    "tmp/wisdom mtime": ("tmp/wisdom", None),
    "tmp/folly mtime": ("tmp/folly", None),
    "initramfs gzip header": (None, "gz"),
}


def stamps():
    """Read the eight author timestamps out of the artefacts rather than trusting this docstring."""
    import lane_3301img as L
    acc = {n: t for n, m, t, b in L.entries(open(IMG, "rb").read())}
    out = {}
    for label, (path, kind) in WANT.items():
        if path is not None:
            out[label] = acc[path]
    gz = open(GZ, "rb").read(8)
    out["initramfs gzip header"] = int.from_bytes(gz[4:8], "little")
    # OpenPGP signature creation time: the v4 signature packet carries it as 4 bytes after the hashed subpackets,
    # so read it from the armour rather than recomputing from the mtime that happens to be 13 s earlier.
    asc = [b for n, m, t, b in L.entries(open(IMG, "rb").read()) if n.endswith("message.txt.asc")][0]
    import base64
    txt = asc.decode("latin-1", "replace")
    sig = txt.split("-----BEGIN PGP SIGNATURE-----", 1)[1].split("-----END PGP SIGNATURE-----", 1)[0]
    keep = [l.strip() for l in sig.splitlines()
            if l.strip() and not l.startswith("Version:") and not l.strip().startswith("=")]
    body = base64.b64decode("".join(keep))
    # scan for the creation-time subpacket: header byte 0x05 (length 5), type 0x02, then a 4-byte time
    t = None
    for j in range(len(body) - 6):
        if body[j] == 0x05 and body[j + 1] == 0x02:
            cand = int.from_bytes(body[j + 2:j + 6], "big")
            if 1300000000 < cand < 1500000000:
                t = cand
                break
    out["OpenPGP signature"] = t
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    nnul = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    stamps_ = stamps()
    print("author timestamps (unix seconds, UTC):")
    for k, v in stamps_.items():
        print("   %-24s %d  %s" % (k, v, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(v))))
    if None in stamps_.values():
        raise SystemExit("failed to read a timestamp")

    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    from lane_clock_families import drand48_keys, mt_keys, sha256_keys
    from lane_clock_glibc_drift import glibc_raws_vec, java_raws_vec
    from lane_flags_readjudicate import streams_chain

    def glibc(s, m):
        return (glibc_raws_vec(s, m) % N).astype(np.int8)

    def java(s, m):
        return (java_raws_vec(s, m) % N).astype(np.int8)

    def cpyth(s, m):
        return streams_chain(np.asarray(s, dtype=np.uint32), m).astype(np.int8)

    fams = {"glibc": glibc, "cpyth": cpyth, "java": java, "mt": mt_keys,
            "drand48": drand48_keys, "sha256": sha256_keys}

    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    need = n + 1400
    rng = np.random.default_rng(3301)
    nullseeds = rng.integers(1341100800, 1420070400, size=nnul, dtype=np.int64)  # 2012-07-01 .. 2014-12-31
    rows, res = [], {}
    for fam, gen in fams.items():
        t0 = time.time()
        ns = [score_drift(C, gen(np.array([s]), need)[0], L2, supp=SUPP) for s in nullseeds]
        mu, sd = float(np.mean(ns)), float(np.std(ns))
        print("\n%s  null %d random era seconds: %.4f +- %.4f  (%.0f s)"
              % (fam, nnul, mu, sd, time.time() - t0))
        fam_best = None
        for label, sec in stamps_.items():
            sc = score_drift(C, gen(np.array([sec]), need)[0], L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            print("   %-24s %10d  %9.4f  z %+6.2f  %s"
                  % (label, sec, sc, z, "FLAG" if z > 5 else ""))
            rows.append({"family": fam, "label": label, "seed": int(sec), "score": float(sc), "z": float(z)})
            if fam_best is None or z > fam_best["z"]:
                fam_best = rows[-1]
        res[fam] = {"null_mean": mu, "null_sd": sd, "best": fam_best}
    best = max(rows, key=lambda r: r["z"])
    print("\nbest overall: %s / %s  z %+.2f -> %s"
          % (best["family"], best["label"], best["z"], "CANDIDATE" if best["z"] > 5 else "NUL"))
    json.dump({"n": n, "need": need, "nnull": nnul, "stamps": {k: int(v) for k, v in stamps_.items()},
               "families": res, "cells": rows}, open("author_timestamps.json", "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
