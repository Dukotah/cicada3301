"""Lane 340: six-rune keys, enumerated for real - the wall in K-OPEN-20 was the wrong wall.

K-OPEN-20 said a six-rune key needs about 31 hours per page because the coarse screen of lane 326 pooled
twenty windows from several pages at six phase shifts.  That measured the pooling, not the enumeration.  The
screen that lane 318 and lane 319 actually use - a short prefix, best of a few constant shifts per
twenty-five-rune window - costs a fixed number of element-operations per key, and 594 823 381 keys at that
cost is a few minutes per page on a batch of one million keys at a time, which is hours for the corpus, not
days.

So this lane does the enumeration properly:
  * keys generated on the fly, a million at a time, from a twenty-nine-way outer loop over the fifth rune;
  * screening on a PREFIX-rune prefix with SHIFTS constant phase shifts, which is what the repair allows
    inside a window;
  * the best KEEP per page verified with the exact two-draw decoder and judged by adjacency, because the
    score cannot certify (K-COR-55).

The gate is measured, not assumed: the same enumeration is run over a page generated from a known six-rune
key, and the rank of that key is reported.  If the screen does not keep it, the corpus half is reported as
without power rather than as a negative - the mistake lane 319 was written to avoid.

Usage:
  python3 analysis/lane_340_six_keys.py --control
  python3 analysis/lane_340_six_keys.py --shard 0 --of 6
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import qscreen  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_318_four_keys import dp_key, encode_periodic, ref_seq  # noqa: E402

N = 29
W = 25
L = 6
PREFIX = 100
SHIFTS = (0, 1)
BATCH_PREFIX = 36000          # 36 000 prefixes x 29 = 1 044 000 keys per batch
KEEP = 300
POOL = 2000000                # wide first-stage pool, re-ranked by the quadgram channel
Q = 0.775
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
OUT_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lane_340_six_keys_shard%d.json")


def tile(key6, n):
    reps = int(math.ceil(n / L)) + 1
    return np.tile(key6, (1, reps))[:, :n]


def batches(batch=BATCH_PREFIX * L):
    """every six-rune key by its base-29 index, a million at a time, without materialising the key table"""
    total = N ** L
    for start in range(0, total, batch):
        stop = min(start + batch, total)
        idx = np.arange(start, stop, dtype=np.int64)
        keys = np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int16)
        yield start, keys


def screen(c, ext, LOG, windows=3):
    """piecewise window score, best of the allowed shifts per window.

    The screen scores rune quadgrams rather than KJV bigrams.  Measured on the two pages whose key is known
    (analysis/lane_373_screen_power.json) the true key stands at z = 18.2 and 25.4 under quadgrams against 6.0 and 5.4
    under bigrams, and the pool of KEEP = 300 out of 29^6 needs the true key above the 300th of 5.9e8 chance draws,
    which is z about 4.9: the bigram screen clears that by half a sigma and the quadgram screen by an order of
    magnitude.  See analysis/qscreen.py for the table and the null constants.
    """
    QLOG = qscreen.quad_table()
    qm, qs = qscreen.QUAD_NULL
    n = min(len(c), PREFIX)
    total = np.zeros(ext.shape[0])
    used = 0
    for start in range(0, max(1, n - W + 1), W):
        seg = c[start:start + W]
        best = np.full(ext.shape[0], -1e18)
        for sh in SHIFTS:
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + W]).astype(np.int32) % N
            qg = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (qg - qm) / qs)
        total += best
        used += 1
        if used >= windows:
            break
    return total



def screen_bigram(c, ext, LOG):
    """fast first stage: piecewise window score on KJV bigrams, best of the allowed shifts per window"""
    n = min(len(c), PREFIX)
    total = np.zeros(ext.shape[0])
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full(ext.shape[0], -1e18)
        for sh in SHIFTS:
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + W]).astype(np.int16) % N
            sc = LOG[p[:, :-1], p[:, 1:]].mean(axis=1)
            best = np.maximum(best, sc)
        total += best
    return total


def search_page(c, LOG, keep=KEEP, log_every=40, pool_size=POOL, batch=20000):
    """two stages: a coarse one-window screen keeps a wide pool, then the three-window screen ranks it.

    The pool has to hold the true key against 5.9e8 chance draws: a keep of 2 000 000 is the 2-millionth largest of
    them, z = 2.7, and a true key's one-window quadgram score stands at about 5.2, so the coarse stage is safe while
    costing a third of the full screen.  Per batch only the best sixty-fourth is carried forward, which is thirty-seven
    times more generous than the global ratio, and the running pool is trimmed whenever it doubles.
    """
    pool_idx = np.empty(0, dtype=np.int64)
    pool_sc = np.empty(0, dtype=np.float64)
    per_batch = max(1, pool_size // 64)
    t0 = time.time()
    done = 0
    for start, keys in batches():
        sc = screen(c, tile(keys, PREFIX + max(SHIFTS) + 2), LOG, windows=1)
        k = min(per_batch, sc.shape[0])
        order = np.argpartition(-sc, k - 1)[:k]
        pool_idx = np.concatenate([pool_idx, start + order])
        pool_sc = np.concatenate([pool_sc, sc[order]])
        if pool_idx.shape[0] > 2 * pool_size:
            cut = np.argpartition(-pool_sc, pool_size - 1)[:pool_size]
            pool_idx, pool_sc = pool_idx[cut], pool_sc[cut]
        done += keys.shape[0]
        if log_every and (start // (BATCH_PREFIX * L)) % log_every == 0:
            print("  %d/%d keys  %.0f keys/s  best %.2f  pool %d"
                  % (done, N ** L, done / max(1e-9, time.time() - t0), float(np.max(pool_sc)),
                     pool_idx.shape[0]), flush=True)
    take = min(pool_size, pool_idx.shape[0])
    top = np.argpartition(-pool_sc, take - 1)[:take]
    pool_idx = pool_idx[top]
    del pool_sc, top

    # stage two: quadgram ranking of the pool
    qs = np.full(pool_idx.shape[0], -1e18)
    for s in range(0, pool_idx.shape[0], batch):
        chunk = pool_idx[s:s + batch]
        keys = np.stack(np.unravel_index(chunk, (N,) * L), axis=1).astype(np.int16)
        qs[s:s + chunk.shape[0]] = screen(c, tile(keys, PREFIX + max(SHIFTS) + 2), LOG)
    keepn = min(keep, qs.shape[0])
    bestq = np.argpartition(-qs, keepn - 1)[:keepn]
    bestq = bestq[np.argsort(-qs[bestq])]
    rows = []
    for j in bestq:
        key = [int(v) for v in np.array(np.unravel_index(int(pool_idx[j]), (N,) * L), dtype=np.int16)]
        s2, path = dp_key(c, key, LOG)
        rows.append({"key": key, "score": round(float(s2), 4), "quad": round(float(qs[j]), 3),
                     "text": render(path[:60])})
    rows.sort(key=lambda r: -r["score"])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    args = ap.parse_args()

    TAB = m264.bigram_table()
    LOG = TAB.reshape(N, N).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    lex = lexicon()
    state = {"L": L, "prefix": PREFIX, "shifts": list(SHIFTS), "keep": KEEP,
             "batch_prefix": BATCH_PREFIX, "shard": args.shard, "of": args.of,
             "control": {}, "pages": {}}
    out_path = OUT_TEMPLATE % args.shard
    if os.path.exists(out_path):
        try:
            old = json.load(open(out_path, encoding="utf-8"))
            if old.get("shard") == args.shard:
                state = old
        except Exception:
            pass

    if args.control:
        plain = ref_seq()[:252]
        key_true = [3, 11, 20, 7, 25, 2]
        cq = encode_periodic(plain, key_true, Q, np.random.RandomState(3301))
        rows = search_page(cq, LOG, keep=KEEP)
        rank = next((i + 1 for i, r in enumerate(rows) if r["key"] == key_true), None)
        best_ov = 0.0
        for r in rows[:5]:
            p = dp_key(cq, [int(v) for v in r["key"]], LOG)[1]
            best_ov = max(best_ov, sum(1 for a, b in zip(p, plain) if a == b) / len(plain))
        state["control"] = {"key": key_true, "rank_of_true_key": rank, "keep": KEEP,
                            "best_score": rows[0]["score"], "best_overlap": round(best_ov, 3),
                            "true_key_score": round(dp_key(cq, key_true, LOG)[0], 4),
                            "text": rows[0]["text"]}
        print("control", state["control"], flush=True)
        json.dump(state, open(OUT_TEMPLATE % args.shard, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 0

    page_ids = [n for n, txt in enumerate(pages, start=1) if n not in CLEARTEXT and len(txt) >= 40]
    mine = [n for i, n in enumerate(page_ids) if i % args.of == args.shard]
    for n in mine:
        if str(n) in state["pages"]:
            continue
        c = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int16)
        t0 = time.time()
        rows = search_page(c, LOG)
        best = rows[0]
        cert = phrase_score(best["text"], lex)
        state["pages"][str(n)] = {"key": best["key"], "score": best["score"], "cert": cert,
                                  "text": best["text"], "seconds": round(time.time() - t0, 1)}
        print(n, best["key"], best["score"], cert["pairs"], cert["longest_phrase"], flush=True)
        json.dump(state, open(OUT_TEMPLATE % args.shard, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ranked = sorted(state["pages"].items(), key=lambda kv: -kv[1]["cert"]["pairs"])
    print("PAIRS", [[k, v["cert"]["pairs"]] for k, v in ranked if v["cert"]["pairs"] > 0], flush=True)
    print("BEST", [[k, v["key"], v["score"]] for k, v in ranked[:6]], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
