"""Lane 429: read the pools with a different eye - the lexicon, not the quadgram.

Every page's sweep leaves four thousand keys chosen by a quadgram screen, and a quadgram screen can prefer a key that makes
twenty-two four-rune sequences look likely while producing text that is not words.  The orthogonal test is the one the map
already uses elsewhere: decode and count how much of the text the book's own lexicon covers.  A wrong decode covers almost
nothing; a right one covers a quarter of it, on the plant's scale.

So the pools are re-read lexically - the top eight hundred keys a page, at every rotation, since the screen reports a key
stream and not a phase - and the best coverage found is set against a baseline of random keys on the same page.
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
L = 6
IDX = l384.IDX
TOP = 800
BASELINE = 200


def keys_of(idx):
    return np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int32)


def best_coverage(ct, key, lex, rots=range(L)):
    best = (0.0, None, "")
    for rot in rots:
        pl = l388.decode_skip(ct, key, rot, -1, set())
        txt = l384.translit(pl)
        c = float(phrase_score(txt, lex)["covered"])
        if c > best[0]:
            best = (c, rot, txt[:80])
    return best


def main():
    lex = lexicon()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(429)
    out = {"top": TOP, "baseline": BASELINE, "pages": []}
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if not st.get("complete") or not st.get("pool"):
            continue
        page = st["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        base = [float(phrase_score(l384.translit(l388.decode_skip(ct, [int(x) for x in rng.integers(0, N, L)],
                                                                  0, -1, set())), lex)["covered"])
                for _ in range(BASELINE)]
        idx = [int(i) for i, _ in st["pool"][:TOP]]
        keys = keys_of(np.array(idx, dtype=np.int64))
        best = (0.0, None, None, "")
        for j in range(keys.shape[0]):
            c, rot, txt = best_coverage(ct, [int(x) for x in keys[j]], lex)
            if c > best[0]:
                best = (c, idx[j], rot, txt)
        rec = {"page": page, "len": int(len(ct)), "baseline_mean": round(float(np.mean(base)), 3),
               "baseline_max": round(float(np.max(base)), 3), "pool_best_cov": round(best[0], 3),
               "pool_best_key": l384.translit(np.array(np.unravel_index(best[1], (N,) * L))),
               "rot": best[2], "text": best[3]}
        out["pages"].append(rec)
        print("page %-4s len %-4d baseline %.3f (max %.3f)  pool best %.3f  key %-9s rot %s  %s"
              % (page, len(ct), rec["baseline_mean"], rec["baseline_max"], rec["pool_best_cov"],
                 rec["pool_best_key"], rec["rot"], rec["text"][:40]), flush=True)
    if out["pages"]:
        top = max(out["pages"], key=lambda r: r["pool_best_cov"])
        out["best"] = top
        print("\nbest lexical reading over the pools: page %s, coverage %.3f (plant reference 0.253, random about %.3f)"
              % (top["page"], top["pool_best_cov"], out["pages"][0]["baseline_mean"]), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_429_pool_lexical.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
