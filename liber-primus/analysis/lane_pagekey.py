#!/usr/bin/env python3
"""Lane 137 -- the key as a function of the page number, and the author's own signed bytes as a pad.

Two hypotheses that the project's sweeps structurally cannot see, because every sweep so far assumes one continuous
key stream starting at corpus position 0.

**(a) Per-page key.** Liber Primus is a *book*: 55 segments, each a page. A program that encrypts page by page --
`foreach page: srand(page_no); ...` -- produces a key stream that is a *concatenation of 55 independently seeded
blocks*, and no global seed sweep will ever generate it, because the seed changes at every page boundary. This lane
builds exactly that stream for four seed schedules (seed = page index; page*3301; the authenticated signature second
plus page; page index off the 2013 epoch), three families, and scores it at book length. The null is the same
construction with each page's seed drawn at random: same block structure, wrong seeds -- so the test measures "does
the page number drive the key", not "is this a stream".

**(b) The author's own signed bytes as a pad.** Lane 130 recovered `message.txt` (65 B) and `message.txt.asc`
(948 B, clearsigned) from the authenticated initramfs. These are the only bytes in the corpus that the author both
wrote *and* signed -- if any artefact is a pad, the one she carried inside her own operating system is the candidate
nobody has fed. Scored cycled at n = 3000 against 12 offsets of itself (lane 128's method), both reductions.

Usage: python3 lane_pagekey.py page [nnull] | message [nnull]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
SIG_SECOND = 1357171691     # the authenticated OpenPGP signature, lane 130
PAD = 26                    # drift slack per segment


def families():
    from lane_clock_families import mt_keys
    from lane_clock_glibc_drift import glibc_raws_vec
    from lane_flags_readjudicate import streams_chain

    def glibc(s, m):
        return (glibc_raws_vec(np.asarray(s, dtype=np.int64), m) % N).astype(np.int8)

    def mt(s, m):
        return mt_keys(np.asarray(s, dtype=np.int64), m)

    def cpyth(s, m):
        return streams_chain(np.asarray(s, dtype=np.uint32), m).astype(np.int8)

    return {"glibc": glibc, "mt": mt, "cpyth": cpyth}


def page_stream(gen, seeds, seglens):
    """Concatenate one PRNG block per segment, each `len + PAD` long, then trim to the needed width."""
    parts = [gen(np.array([int(s)]), L + PAD)[0] for s, L in zip(seeds, seglens)]
    return np.concatenate(parts)


def mode_page(nnul):
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    segs = [list(s) for s in lc.pages_unsolved()]
    seglens = [len(s) for s in segs]
    C = [r for seg in segs for r in seg]
    print("corpus %d runes in %d segments (min %d, max %d)" % (len(C), len(segs), min(seglens), max(seglens)))
    idx = np.arange(1, len(segs) + 1, dtype=np.int64)
    scheds = {
        "page": idx,
        "page*3301": idx * 3301,
        "sig+page": SIG_SECOND + idx,
        "2013epoch+page": 1356998400 + idx,
    }
    rng = np.random.default_rng(137)
    fams = families()
    print("%-8s %-16s %9s %9s %7s %6s" % ("family", "schedule", "score", "nullmu", "nullsd", "z"))
    out = []
    for fam, gen in fams.items():
        ns = []
        for _ in range(nnul):
            seeds = rng.integers(1, 2 ** 31 - 1, size=len(segs))
            ns.append(score_drift(C, page_stream(gen, seeds, seglens), L2, supp=SUPP))
        mu, sd = float(np.mean(ns)), float(np.std(ns))
        for name, seeds in scheds.items():
            sc = score_drift(C, page_stream(gen, seeds, seglens), L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            print("%-8s %-16s %9.4f %9.4f %7.4f %+6.2f  %s"
                  % (fam, name, sc, mu, sd, z, "FLAG" if z > 5 else "NUL"))
            out.append((fam, name, z))
            sys.stdout.flush()
    best = max(out, key=lambda r: r[2])
    print("best: %s / %s  z %+.2f -> %s" % (best[0], best[1], best[2],
                                            "CANDIDATE" if best[2] > 5 else "NUL"))
    return 0


def mode_message(nnul):
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    import base64
    import lane_3301img as L
    L2 = KB.model()
    n = 3000
    need = n + 1400
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    acc = {nm: b for nm, m, t, b in L.entries(open("/tmp/3301.img", "rb").read())}
    txt = acc["usr/local/bin/message.txt"]
    asc = acc["usr/local/bin/message.txt.asc"]
    raw = asc.split(b"-----BEGIN PGP SIGNATURE-----", 1)[1].split(b"-----END PGP SIGNATURE-----", 1)[0]
    keep = b"".join(l.strip() for l in raw.splitlines()
                    if l.strip() and not l.startswith(b"Version:") and not l.strip().startswith(b"="))
    packet = base64.b64decode(keep)
    files = {"message.txt": txt, "message.txt.asc": asc, "signature packet": packet}
    rng = np.random.default_rng(138)
    print("n=%d len(K)=%d" % (n, need))
    print("%-20s %-8s %8s %8s %7s %6s" % ("file", "reduction", "score", "nullmu", "nullsd", "z"))
    for label, b in files.items():
        a = np.frombuffer(b, dtype=np.uint8).astype(np.int64)
        for kind, red in (("mod29", lambda x: (x % N)), ("scale29", lambda x: ((x * N) >> 8))):
            seg = lambda off: np.tile(a[off:], int(np.ceil(need / float(len(a) - off))))[:need]
            base = rng.integers(0, max(1, len(a) // 4), size=nnul)
            ns = [score_drift(C, red(seg(int(o))).astype(np.int8), L2, supp=SUPP) for o in base]
            mu, sd = float(np.mean(ns)), float(np.std(ns))
            sc = score_drift(C, red(seg(0)).astype(np.int8), L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            print("%-20s %-8s %8.4f %8.4f %7.4f %+6.2f  %s"
                  % (label, kind, sc, mu, sd, z, "FLAG" if z > 5 else "NUL"))
            sys.stdout.flush()
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "message"
    nnul = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    return mode_page(nnul) if mode == "page" else mode_message(nnul)


if __name__ == "__main__":
    sys.exit(main())
