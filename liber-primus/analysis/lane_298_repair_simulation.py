"""Lane 298 (second attempt): repair noise versus key recovery, on a long plaintext.

The first run used page 14's 93 runes, in which only three positions could ever repeat, so
every repair rate from 0.5 to 1.0 gave the same three repairs and the experiment said
nothing.  This run uses every plaintext this project can actually read - the book's
cleartext pages, the two recovered koan pages and the AN END page, about 2 500 runes - so
the number of would-be repeats is large enough for the repair rate to mean something.

For each q the long plaintext is encrypted with a 13-rune key, repaired at rate q, and put
through the calibrated search with the length fixed at 13.  Reported per q: how many repairs
happened, how many key slots were recovered, what fraction of the plaintext came back, and
whether the long-word certificate fires.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode, greedy_decode, render  # noqa: E402
from lane_295_word_certificate import longcov  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402

Q = [0.0, 0.25, 0.5, 0.775, 1.0]
RESTARTS = 8
SWEEPS = 2
L = 13
CLEARTEXT = [4, 9, 10, 11, 12, 15, 73]


def known_plaintext(LOG):
    pages = m277.parse_master()
    IDX = m277.IDX
    seq = []
    for n in CLEARTEXT:
        seq += [IDX[ch] for ch in pages[n - 1]]
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    for n in ("13", "14"):
        seq += [m277.IDX[ch] for ch in deep["pages"][n]["best_text"]
                if ch in m277.IDX]
    seq += [IDX[ch] for ch in pages[71]] if False else []
    return seq


def repair(c, q, rng):
    out = [int(c[0])]
    repaired = 0
    for x in c[1:]:
        x = int(x)
        if x == out[-1] and rng.rand() < q:
            x = (out[-1] + 1 + int(rng.randint(28))) % 29
            repaired += 1
        out.append(x)
    return np.array(out, dtype=np.int32), repaired


def search(c, LOG, rng):
    best = (-1e9, None, None)
    for _ in range(RESTARTS):
        key = [int(rng.randint(29)) for _ in range(L)]
        s = greedy_decode(c, key, LOG)[0]
        for _ in range(SWEEPS):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy_decode(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        sdp, path = dp_decode(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, list(key), path)
    return best


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    seq = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=L)]
    encoded = [(seq[i] + key_true[i % L]) % 29 for i in range(len(seq))]
    out = {"plain_len": len(seq), "key": key_true, "restarts": RESTARTS, "sweeps": SWEEPS,
           "runs": {}}
    for q in Q:
        rng = np.random.RandomState(4242)
        cq, repaired = repair(encoded, q, rng)
        s, key, path = search(cq, LOG, rng)
        overlap = sum(1 for a, b in zip(path, seq) if a == b) / len(seq)
        text = render(path[:70])
        cov, w = longcov(text, lex)
        out["runs"]["%.3f" % q] = {"repaired": repaired,
                                   "repaired_share": round(repaired / len(seq), 4),
                                   "score": round(s, 4),
                                   "key_slots_right": sum(1 for a, b in zip(key, key_true) if a == b),
                                   "plaintext_overlap": round(overlap, 3),
                                   "longcov": round(cov, 3), "long_words": w[:8],
                                   "text": text}
        print(q, out["runs"]["%.3f" % q], flush=True)
    o = out["runs"]
    out["recovery_dies_by"] = next((q for q in Q if o["%.3f" % q]["plaintext_overlap"] < 0.6), None)
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_298_repair_simulation.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
