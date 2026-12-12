"""Lane 408: the corrected six-rune sweep - pscreen coarse, whole-page re-rank, qforward confirm, interrupter repair.

The sweep in flight spends 50 minutes a page on a rigid prefix screen that K-INST-40 shows cannot see a page whose first
interrupter falls in its opening, and it keeps one key per page so nothing can be re-examined afterwards.  This one uses
pscreen (two windows, every phase, book-register mixture), keeps a pool, and finishes each page with the whole chain:

  1. coarse   pscreen.coarse over the 29^6 space, batches of 100 000, pool of 4 000 by score, resumable by batch offset;
  2. re-rank  the pool over eight windows;
  3. confirm  qforward on the best fifty, whole page;
  4. repair   for the winner, search the subsets of the page's F runes for interrupters (K-COR-81) and report the best text.

Run: python3 analysis/lane_408_pscreen_sweep.py --page 16 --of 1 --shard 0 [--limit 30000000] [--pool 4000]
State: analysis/lane_408_page<N>_shard<S>.json, so a killed run resumes where it stopped.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
import pscreen  # noqa: E402
import qforward  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
IDX = l384.IDX
L = 6
BATCH = 100_000
TOTAL = N ** L


def keys_of(idx):
    return np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", type=int, required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="keys to sweep this run (0 = all that remain)")
    ap.add_argument("--pool", type=int, default=4000)
    ap.add_argument("--log-every", type=int, default=20)
    ap.add_argument("--plant", default="", help="comma-separated six-rune key to plant instead of a real page")
    ap.add_argument("--plant-interrupters", default="3,12,26,40")
    ap.add_argument("--plant-from", type=int, default=9, help="cleartext block to encipher")
    args = ap.parse_args()

    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    if args.plant:
        import lane_409_deletions as l409
        planted = [int(x) for x in args.plant.split(",")]
        src = [IDX[c] for c in pages[args.plant_from - 1] if c in IDX][:240]
        pos = tuple(int(x) for x in args.plant_interrupters.split(",") if x)
        ct = l409.encipher(src, planted, np.random.default_rng(408), repair=0.02, interrupters=pos)
        print("planted key %s with interrupters %s in %d cleartext runes -> %d ciphertext runes"
              % (l384.translit(np.array(planted)), pos, len(src), len(ct)), flush=True)
    else:
        ct = np.array([IDX[c] for c in pages[args.page - 1] if c in IDX], dtype=np.int64)
    path = os.path.join(HERE, "lane_408_page%d_shard%d.json" % (args.page, args.shard))
    if os.path.exists(path):
        state = json.load(open(path))
    else:
        state = {"page": args.page, "shard": args.shard, "of": args.of, "L": L, "len": int(len(ct)),
                 "next": args.shard, "pool": [], "done": []}
    pool_idx = np.array([r[0] for r in state["pool"]], dtype=np.int64) if state["pool"] else np.zeros(0, np.int64)
    pool_sc = np.array([r[1] for r in state["pool"]], dtype=np.float64) if state["pool"] else np.zeros(0)
    start = state["next"]
    stop = TOTAL if not args.limit else min(TOTAL, start + args.limit)
    t0 = time.time()
    done = 0
    while start < stop:
        end = min(start + BATCH, stop)
        idx = np.arange(start, end, dtype=np.int64)
        keys = keys_of(idx)
        sc = pscreen.coarse(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4)))
        pool_idx = np.concatenate([pool_idx, idx])
        pool_sc = np.concatenate([pool_sc, sc])
        k = min(args.pool, pool_idx.shape[0])
        order = np.argpartition(-pool_sc, k - 1)[:k]
        pool_idx, pool_sc = pool_idx[order], pool_sc[order]
        start = end
        if args.log_every and ((start // BATCH) % args.log_every == 0):
            rate = start / max(1e-9, time.time() - t0)
            print("page %d shard %d  %d/%d keys  %.0f keys/s  best %.3f  pool %d"
                  % (args.page, args.shard, start, stop, rate, float(pool_sc.max()) if pool_sc.size else -9,
                     pool_idx.shape[0]), flush=True)
            state["next"] = int(start)
            state["pool"] = [[int(i), float(s)] for i, s in zip(pool_idx, pool_sc)]
            json.dump(state, open(path, "w"))
    state["next"] = int(start)
    state["pool"] = [[int(i), float(s)] for i, s in zip(pool_idx, pool_sc)]
    json.dump(state, open(path, "w"))
    print("coarse done at %d of %d, %.0f keys/s" % (start, TOTAL, start / max(1e-9, time.time() - t0)), flush=True)

    if start < TOTAL:
        return 0
    # stage 2: re-rank the pool over eight windows
    keys = keys_of(pool_idx)
    fine = pscreen.coarse(ct, keys, QLOG, windows=8)
    order = np.argsort(-fine)[:50]
    # stage 3: qforward on the best fifty
    conf = np.array([qforward.forward_marginal([int(x) for x in ct], [int(x) for x in keys[j]], QLOG) for j in order])
    best = order[int(np.argmax(conf))]
    key = [int(x) for x in keys[best]]
    lex = lexicon()
    text = l384.translit((ct - np.array(key)[np.arange(len(ct)) % L]) % N)
    print("page %d: winner key %s  qforward %.3f  coverage %.3f" % (args.page, l384.translit(np.array(key)),
                                                                    float(conf.max()), phrase_score(text, lex)["covered"]),
          flush=True)
    # stage 4: interrupters, searched over the page's F runes
    rows = l388.search(ct, key, 0, -1, lex, QLOG, max_skip=15)
    if rows:
        top = rows[0]
        print("  with interrupters: skips %s  coverage %.3f  %s"
              % (top["skips"], top["phrase"]["covered"], top["text"][:100]), flush=True)
        state["with_skips"] = {"skips": top["skips"], "coverage": top["phrase"]["covered"], "text": top["text"]}
    state["winner"] = {"key": key, "qforward": float(conf.max()), "text": text, "coverage": phrase_score(text, lex)["covered"]}
    state["complete"] = True
    json.dump(state, open(path, "w"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
