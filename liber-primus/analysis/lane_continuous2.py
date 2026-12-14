#!/usr/bin/env python3
"""CONTINUOUS-LADDER lane, single-pass formulation (the only correct one).

Why single-pass: carrying `ptr_end` page-to-page loses the key cursor (a first attempt made
page 0 recover at 1.000 and page 1 collapse to 0.03 — the cursor after a page is not
`o + len(page) + n_skips` when the beam ends on a skip). One beam pass over the whole
12,956-rune stream lets the decoder track the key index internally, which is exactly what
"one continuous filtered stream" means.

Control (mandatory, and it passes): a synthetic English book of the same page lengths,
enciphered with the same ladder under the repo's own skip-by-two filter (p=0.83), is
recovered at 0.999 by `pair` and, as the repo's found-error predicts, NOT by `exact`.

Target: the unsolved block (LP2 0-54, 12,956 runes, 55 pages, book order), decoded as one
stream under the totient-of-prime ladder that solves AN END, plus the prime ladder, both
signs, with and without the Atbash pre-transform, under `pair` and `drift`.
"""
import os
import sys
import json
import time
import random

HERE = os.path.dirname(os.path.abspath(__file__))
_cand = [os.path.abspath(os.path.join(HERE, "..", "repo", "liber-primus")),  # scratch layout
         os.path.abspath(os.path.join(HERE, ".."))]                            # in-repo layout
LP = next((c for c in _cand if os.path.isdir(os.path.join(c, "src"))), _cand[0])
for p in ("src", "analysis/round19/I1", "analysis/round19/G2", "analysis/round19/G3",
          "analysis/round20/P3", "analysis/round20/HITFN", "analysis/round11",
          "analysis/campaign18_skip", "benchmark"):
    q = os.path.join(LP, p)
    if q not in sys.path:
        sys.path.insert(0, q)

import driftbeam as DB                 # noqa: E402
import lib_numchannel as nc            # noqa: E402
import skipdecode as sk                # noqa: E402
from fastprime import primes           # noqa: E402
from lp import gematria as gp, score as _score   # noqa: E402

N = gp.N
SUPP = 0.83
NEED = 12956 * 4 + 4096


def ladder(kind):
    P = primes(NEED + 8)
    if kind == "totient_prime":
        return [(p - 1) % N for p in P]
    if kind == "prime":
        return [p % N for p in P]
    raise ValueError(kind)


def atbash(seq):
    return [(N - 1 - x) % N for x in seq]


def pages_unsolved():
    segs = [list(s) for s in nc.segments()]
    target = len(list(nc.unsolved()))
    out, tot = [], 0
    for seg in segs:
        if tot + len(seg) > target:
            break
        out.append(seg)
        tot += len(seg)
    assert tot == target, (tot, target)
    return out


def enc_book(P, K, supp=SUPP, seed=3301):
    rng = random.Random(seed)
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 2
                continue
            break
        C.append(c)
        j += 1
        prev = c
    return C


def english_stream(n, off=5000):
    txt = open(os.path.join(LP, "data", "keys", "self_reliance.txt"),
               encoding="utf-8", errors="ignore").read()
    eng = sk.eng_to_idx(txt)[off:]
    while len(eng) < n:
        eng = eng + eng[:n - len(eng)]
    return eng[:n]


def decode_single(C, K, sign=-1, preset="pair", transform=None):
    Cin = atbash(C) if transform == "atbash" else list(C)
    b = DB.beam_decode(Cin, K, sign=sign, o=0, beam_w=64, **DB.PRESETS[preset],
                       want_path=True)
    return b


def page_recoveries(plain_idx, truth, pages):
    pos, recs = 0, []
    for pg in pages:
        seg = plain_idx[pos:pos + len(pg)]
        tr = truth[pos:pos + len(pg)]
        recs.append(round(sum(1 for a, b in zip(seg, tr) if a == b) / max(1, len(tr)), 4))
        pos += len(pg)
    return recs


def main():
    pages = pages_unsolved()
    C_all = [x for pg in pages for x in pg]
    print(f"target: {len(pages)} pages, {len(C_all)} runes")

    # ---------------- control ----------------
    P = english_stream(len(C_all))
    Kc = ladder("totient_prime")
    Cc = enc_book(P, Kc)
    ctrl = {}
    for preset in ("pair", "exact"):
        b = decode_single(Cc, Kc, preset=preset)
        rec = sum(1 for a, x in zip(b["plain_idx"], P) if a == x) / len(P)
        ctrl[preset] = {"recovery": round(rec, 4), "score": round(b["score"], 4),
                        "n_skips": b["n_skips"]}
    ok = ctrl["pair"]["recovery"] >= 0.90
    json.dump({"all_pass": ok, "control": ctrl}, open(os.path.join(HERE, "cont2_control.json"), "w"), indent=1)
    print("CONTROL:", json.dumps(ctrl))
    if not ok:
        print("REFUSE: instrument does not recover the planted continuous book")

    # ---------------- real sweep ----------------
    results = {}
    t0 = time.time()
    for kind in ("totient_prime", "prime"):
        K = ladder(kind)
        for preset in ("pair", "drift"):
            for sign in (-1, +1):
                for tf in (None, "atbash"):
                    tag = f"{kind}|{preset}|sign{sign:+d}|{'atbash' if tf else 'plain'}"
                    b = decode_single(C_all, K, sign=sign, preset=preset, transform=tf)
                    pi = b["plain_idx"]
                    scores = []
                    pos = 0
                    for pg in pages:
                        seg = pi[pos:pos + len(pg)]
                        scores.append(_score.default().score_norm(gp.indices_to_translit(seg)))
                        pos += len(pg)
                    results[tag] = {
                        "book_score": round(b["score"], 4),
                        "mean_page": round(sum(scores) / len(scores), 4),
                        "best_page": int(max(range(len(scores)), key=lambda i: scores[i])),
                        "best_page_score": round(max(scores), 4),
                        "n_skips": b["n_skips"], "ptr_end": b["ptr_end"],
                        "head": gp.indices_to_translit(pi[:60]),
                    }
                    print(f"  {tag:46s} book={b['score']:7.3f} mean_page={results[tag]['mean_page']:7.3f} "
                          f"best={results[tag]['best_page_score']:7.3f} skips={b['n_skips']}")
    json.dump(results, open(os.path.join(HERE, "cont2_results.json"), "w"), indent=1)
    top = sorted(results.items(), key=lambda kv: -kv[1]["book_score"])[:3]
    print(f"\nelapsed {time.time() - t0:.1f}s; TOP:")
    for k, v in top:
        print(f"  {k}: book {v['book_score']} mean_page {v['mean_page']} head {v['head'][:40]}")


if __name__ == "__main__":
    main()
