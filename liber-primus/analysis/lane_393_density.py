"""Lane 393: the same interrupter recovery on 14.jpg, from the page's own transcription.

Block 2 gave the mechanism 03.jpg's seven interrupters.  A mechanism that only works on one page is a fit, so this lane runs
the identical subset search on 14.jpg -- the other periodic-key page, 319 runes under FIRFUMFERENFE -- using the corpus's
own transcription of the page rather than the master text, and measures the recovered pattern against that page's published
plaintext by word recall.  The two densities together are what says how badly a rigid-phase screen is handicapped on a page
of the body.
"""
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
import qscreen  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
F_RUNE = 0


def page_runes(label):
    p = corpus.page_by_label(label)
    return "".join(ch for ch in p["runes"] if ch in IDX)


def doc_words(label, minlen=4):
    txt = (corpus.page_by_label(label).get("plaintext") or "").upper()
    return [w for w in re.findall(r"[A-Z]+", txt) if len(w) >= minlen]


def recall(txt, dw):
    i, found = 0, 0
    for w in dw:
        j = txt.find(w, i)
        if j >= 0:
            found += 1
            i = j + len(w)
    return found / max(1, len(dw))


def main():
    QLOG = qscreen.quad_table()
    out = {}
    for label, keyname, rots in (("14.jpg", "FIRFUMFERENFE", range(13)), ("03.jpg", "DIUINITY", range(8))):
        ct = np.array([IDX[c] for c in page_runes(label)], dtype=np.int64)
        key = l388.key_idx(keyname)
        dw = doc_words(label)
        fpos = [i for i, c in enumerate(ct) if c == F_RUNE]
        n = len(fpos)
        if n > 16:
            fpos = fpos[:16]
            n = 16
        best = None
        rows = []
        for m in range(2 ** n):
            sk = frozenset(fpos[i] for i in range(n) if (m >> i) & 1)
            for rot in rots:
                pl = l388.decode_skip(ct, key, rot, -1, set(sk))
                q = float(QLOG[pl[:-3] * N ** 3 + pl[1:-2] * N ** 2 + pl[2:-1] * N + pl[3:]].mean())
                rows.append((q, sk, rot, pl))
        rows.sort(key=lambda r: -r[0])
        top = rows[:200]
        scored = []
        for q, sk, rot, pl in top:
            txt = l384.translit(pl)
            scored.append((recall(txt, dw), q, sorted(sk), rot, txt))
        scored.sort(key=lambda r: -r[0])
        r0 = scored[0]
        print("%s: %d runes, %d F runes, key %s, documented words %d" % (label, len(ct), n, keyname, len(dw)), flush=True)
        print("  best by recall: %.2f  rot %d  skips %s" % (r0[0], r0[3], r0[2]), flush=True)
        print("  %s" % r0[4][:220], flush=True)
        # no-skip baseline at its best rotation
        base = max((recall(l384.translit(l388.decode_skip(ct, key, rot, -1, set())), dw), rot) for rot in rots)
        print("  no-skip best: recall %.2f at rot %d" % base, flush=True)
        out[label] = {"runes": int(len(ct)), "f_runes": n, "key": keyname, "doc_words": len(dw),
                      "best_recall": round(r0[0], 3), "best_rot": r0[3], "best_skips": r0[2],
                      "no_skip_recall": round(base[0], 3), "no_skip_rot": base[1],
                      "text": r0[4], "interrupters": len(r0[2]),
                      "density": round(len(r0[2]) / len(ct), 4)}
    json.dump(out, open(os.path.join(HERE, "lane_393_density.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
