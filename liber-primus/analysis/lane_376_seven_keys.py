"""Seven-rune keys, first slice: coarse screen on one window, then the full screen on the survivors.

K-OPEN-22 recorded that seven-rune keys are reachable but cost about 12.4 hours a page on a sixty-rune prefix, so the
family was never run.  Two things changed.  First, the screen now has a quadgram channel whose true-key margin is about
thirteen standard deviations rather than one (K-INST-26), so a much coarser first stage can be used without losing the
key.  Second, the coarse-to-fine structure makes the cost arithmetic work: 29^7 = 1.7e10 keys screened on a single
twenty-five-rune window is three times cheaper per key than the L = 6 screen, and only the survivors of that pass need
the expensive scoring.  A slice of seven pages across seven shards is then hours, not a week.

Gate: the same machinery must return a planted seven-rune key.  Run --control first; if the planted key is not at rank
1 the corpus half is reported as without power, not as a negative.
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
L = 7
W = 25
COARSE_PREFIX = 50          # two windows, two shifts
PREFIX = 75                 # three windows for the survivors
SHIFTS = (0, 1)
BATCH_KEYS = 36000 * L      # 252 000 keys per batch
KEEP = 300
POOL = 100000
Q = 0.775
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
OUT_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lane_376_seven_keys_shard%d.json")


def tile(key, n):
    k = key.shape[1] if getattr(key, "ndim", 1) == 2 else len(key)
    reps = int(math.ceil(n / k)) + 1
    return np.tile(np.asarray(key, dtype=np.int16), (1, reps))[:, :n]


def batches(first=None, limit=None):
    """every seven-rune key by base-29 index, a quarter of a million at a time"""
    total = N ** L
    stop = total if limit is None else min(total, first + limit)
    start = 0 if first is None else first
    while start < stop:
        end = min(start + BATCH_KEYS, stop)
        idx = np.arange(start, end, dtype=np.int64)
        yield start, np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int16)
        start = end


def screen(c, ext, QLOG, windows, prefix):
    qm, qs = qscreen.QUAD_NULL
    n = min(len(c), prefix)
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


def search_page(c, QLOG, first=None, limit=None, log_every=20):
    QLOG = QLOG
    pool_idx, pool_sc = [], []
    t0 = time.time()
    done = 0
    total = N ** L if limit is None else limit
    for start, keys in batches(first, limit):
        sc = screen(c, tile(keys, COARSE_PREFIX + 2), QLOG, 1, COARSE_PREFIX)
        k = min(POOL, sc.shape[0])
        order = np.argpartition(-sc, k - 1)[:k]
        pool_idx.append(start + order)
        pool_sc.append(sc[order])
        done += keys.shape[0]
        if log_every and (start // BATCH_KEYS) % log_every == 0:
            print("  %d/%d keys  %.0f keys/s  coarse best %.2f"
                  % (done, total, done / max(1e-9, time.time() - t0), float(np.max(pool_sc[-1]))), flush=True)
    idx = np.concatenate(pool_idx)
    scs = np.concatenate(pool_sc)
    take = min(POOL, idx.shape[0])
    top = np.argpartition(-scs, take - 1)[:take]
    top = top[np.argsort(-scs[top])]
    idx = idx[top]
    del scs, top

    # fine stage on the survivors
    qs = np.full(idx.shape[0], -1e18)
    for s in range(0, idx.shape[0], 20000):
        chunk = idx[s:s + 20000]
        keys = np.stack(np.unravel_index(chunk, (N,) * L), axis=1).astype(np.int16)
        qs[s:s + chunk.shape[0]] = screen(c, tile(keys, PREFIX + 2), QLOG, 3, PREFIX)
    keepn = min(KEEP, qs.shape[0])
    best = np.argpartition(-qs, keepn - 1)[:keepn]
    best = best[np.argsort(-qs[best])]
    rows = []
    LOG = m264.bigram_table().reshape(N, N).astype(np.float64)
    for j in best:
        key = [int(v) for v in np.array(np.unravel_index(int(idx[j]), (N,) * L), dtype=np.int16)]
        s2, path = dp_key(c, key, LOG)
        rows.append({"key": key, "score": round(float(s2), 4), "quad": round(float(qs[j]), 3),
                     "text": render(path[:60])})
    rows.sort(key=lambda r: -r["score"])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=7)
    ap.add_argument("--pages", type=int, default=7)
    args = ap.parse_args()

    QLOG = qscreen.quad_table()
    if args.control:
        plain = np.array(ref_seq()[:252], dtype=np.int32)
        key_true = [3, 11, 20, 7, 25, 2, 9]
        cq = encode_periodic(plain, key_true, Q, np.random.RandomState(3301))
        # search a slice that contains the key
        v = 0
        for x in key_true:
            v = v * N + x
        first = max(0, v // BATCH_KEYS * BATCH_KEYS - 3 * BATCH_KEYS)
        rows = search_page(cq, QLOG, first=first, limit=7 * BATCH_KEYS, log_every=1)
        rank = next((i + 1 for i, r in enumerate(rows) if r["key"] == key_true), None)
        out = {"control_key": key_true, "rank_of_true_key": rank, "keep": KEEP,
               "coarse_prefix": COARSE_PREFIX, "fine_prefix": PREFIX,
               "best_score": rows[0]["score"], "best_text": rows[0]["text"],
               "true_key_score": round(dp_key(cq, key_true, m264.bigram_table().reshape(N, N).astype(np.float64))[0], 4)}
        print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
        json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "lane_376_seven_control.json"), "w", encoding="utf-8"), indent=1)
        return 0

    pages = m277.parse_master()
    IDX = m277.IDX
    targets = [n for n in range(1, len(pages) + 1) if n not in CLEARTEXT and len(pages[n - 1]) >= 40][:args.pages]
    mine = targets[args.shard::args.of]
    lex = lexicon()
    out_path = OUT_TEMPLATE % args.shard
    state = {"L": L, "coarse_prefix": COARSE_PREFIX, "fine_prefix": PREFIX, "keep": KEEP,
             "shard": args.shard, "of": args.of, "pages": {}}
    if os.path.exists(out_path):
        try:
            old = json.load(open(out_path, encoding="utf-8"))
            if old.get("shard") == args.shard:
                state = old
        except Exception:
            pass
    for n in mine:
        if str(n) in state["pages"]:
            print("skip", n, flush=True)
            continue
        c = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int64)
        rows = search_page(c, QLOG)
        best = rows[0]
        cert = phrase_score(best["text"], lex)
        state["pages"][str(n)] = {"key": best["key"], "score": best["score"], "quad": best["quad"],
                                  "cert": cert, "text": best["text"]}
        json.dump(state, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)
        print(n, best["key"], best["score"], cert.get("pairs"), cert.get("longest_phrase"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
