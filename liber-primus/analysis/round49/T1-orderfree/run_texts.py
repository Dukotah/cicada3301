"""R49-T1c: running-key texts under the order-free IoC recognizer.

Every candidate key text in data/keys (incl. armada18/19) plus kjv.txt and LP1 (solved plaintext and its cipher
runes), as rune indices via the validated English mapping (campaign18_skip/skipdecode.eng_to_idx), at EVERY offset,
decoded from the LP2 start and each of the 8 section starts, both signs, keyskip1, L=120. The standing keytext lanes
(R26-B: 33 texts, 4 offsets per text, 45 % of plan; Round 7 English-only) never covered every offset, and never
under an order- and alphabet-free recognizer.

    python run_texts.py            -> sweep_texts.json   (resumable: skips texts already done)
"""
import glob
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import r49lib as L          # noqa: E402
import t1lib as T           # noqa: E402

sys.path.insert(0, os.path.join(L.LP, "analysis", "campaign18_skip"))
import skipdecode as sk     # noqa: E402

L1 = 120
W = 8
TOPK = 40
OUT = os.path.join(HERE, "sweep_texts.json")


def text_list():
    D = os.path.join(L.LP, "data")
    fs = sorted(glob.glob(os.path.join(D, "keys", "*.txt")) + glob.glob(os.path.join(D, "keys", "armada18", "*.txt"))
                + glob.glob(os.path.join(D, "keys", "armada19", "*.txt")) + [os.path.join(D, "kjv.txt")])
    return fs


def text_key(path):
    if path == "LP1_PLAIN":
        sp = json.load(open(os.path.join(L.LP, "SOLVED-PAGES.json"), encoding="utf-8"))
        return np.concatenate([np.array(sk.eng_to_idx(p["plaintext_transliteration"]), np.int64)
                               for p in sp["pages"]])
    if path == "LP_ALL_CIPHER":
        P = L.pages()
        return np.concatenate(P[55:] + P[:55])
    t = open(path, encoding="utf-8", errors="ignore").read()
    return np.array(sk.eng_to_idx(t), dtype=np.int64)


def main():
    C = L.corpora()
    logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
    S = L.lp2_structure()
    ct = S["ct"]
    starts = S["sect_starts"]
    bins = np.linspace(0.5, 3.0, 251)
    state = json.load(open(OUT)) if os.path.exists(OUT) else dict(L=L1, W=W, starts=starts, bins=bins.tolist(),
                                                                  hist={}, rows=[])
    done = {r["family"] for r in state["rows"]}
    t0 = time.time()
    for path in ["LP1_PLAIN", "LP_ALL_CIPHER"] + text_list():
        name = os.path.relpath(path, L.LP).replace("\\", "/") if os.path.isabs(path) else path
        if name in done:
            continue
        key = np.ascontiguousarray(text_key(path))
        if len(key) < 5 * L1:
            continue
        offs = np.arange(len(key) - 4 * L1, dtype=np.int64)
        h = np.zeros(len(bins) - 1, np.int64)
        best = []
        v = np.zeros(len(offs))
        for st in starts:
            c = np.ascontiguousarray(ct[st:st + L1])
            for s in (-1, 1):
                T.sweep(c, key, offs, s, L1, W, logf, v)
                h += np.histogram(v, bins)[0]
                top = np.argpartition(-v, TOPK)[:TOPK]
                best.extend((float(v[t]), int(st), int(s), int(offs[t])) for t in top)
        best.sort(reverse=True)
        state["hist"][name] = h.tolist()
        state["rows"].append(dict(family=name, n_decodes=int(len(offs) * len(starts) * 2), top=best[:TOPK]))
        json.dump(state, open(OUT, "w"))
        print(name, len(key), "max", round(best[0][0], 3), best[0][1:], round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
