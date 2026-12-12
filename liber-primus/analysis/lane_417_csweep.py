"""Lane 417: the same sweep as lane 408, on the compiled screen.

lane 408 spends six hours a page in numpy.  cscreen does the same statistic in C, 8.5 times faster on one thread and in
proportion on sixteen, so the full 29^6 space of a page becomes a twelve-minute job instead of an overnight one.  The chain
is unchanged: coarse pool of 4 000 by the four-window screen with both spans, eight-window re-rank, qforward on the best
fifty over the whole page, then the interrupter search over the winner's F runes (K-COR-81).

Run:
    python3 analysis/lane_417_csweep.py --page 16 --of 1 --shard 0 [--threads 4] [--plant 3,7,11,17,23,5]
State: analysis/lane_417_page<N>_shard<S>.json, resumable by chunk offset.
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
import lane_388_interrupters as l388  # noqa: E402,F401
import repair as repair_mod  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
L = 6
TOTAL = N ** L
IDX = l384.IDX


def keys_of(idx):
    return np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", type=int, required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--pool", type=int, default=4000)
    ap.add_argument("--chunk", type=int, default=1_000_000)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--log-every", type=int, default=20)
    ap.add_argument("--plant", default="")
    ap.add_argument("--plant-interrupters", default="3,12,26,40")
    ap.add_argument("--plant-from", type=int, default=9)
    ap.add_argument("--windows", type=int, default=4,
                    help="coarse-screen windows; eight halves the cost of dropped runes (K-INST-54)")
    ap.add_argument("--tag", default="",
                    help="suffix for the state file, so a second screen keeps its own results apart")
    args = ap.parse_args()

    if args.threads:
        os.environ["OMP_NUM_THREADS"] = str(args.threads)
    import cscreen
    import pscreen
    import qforward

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
    path = os.path.join(HERE, "lane_417_page%d_shard%d%s.json" % (args.page, args.shard, args.tag))
    if os.path.exists(path):
        state = json.load(open(path))
    else:
        state = {"page": args.page, "shard": args.shard, "of": args.of, "L": L, "len": int(len(ct)),
                 "next": args.shard, "pool": []}
    pool_idx = np.array([r[0] for r in state["pool"]], dtype=np.int64) if state["pool"] else np.zeros(0, np.int64)
    pool_sc = np.array([r[1] for r in state["pool"]], dtype=np.float32) if state["pool"] else np.zeros(0, np.float32)
    start = int(state["next"])
    stop = TOTAL if not args.limit else min(TOTAL, start + args.limit)
    ct32 = np.ascontiguousarray(ct, dtype=np.int64)
    t0 = time.time()
    nchunk = 0
    while start < stop:
        end = min(start + args.chunk, stop)
        idx = np.arange(start, end, dtype=np.int64)
        sc = cscreen.scores(ct32, keys_of(idx), QLOG, windows=args.windows,
                            spans=((0, args.windows // 2), (args.windows // 2, args.windows)))
        pool_idx = np.concatenate([pool_idx, idx])
        pool_sc = np.concatenate([pool_sc, sc])
        k = min(args.pool, pool_idx.shape[0])
        order = np.argpartition(-pool_sc, k - 1)[:k]
        pool_idx, pool_sc = pool_idx[order], pool_sc[order]
        start = end
        nchunk += 1
        if args.log_every and (nchunk % args.log_every == 0):
            rate = (start - state["next"]) / max(1e-9, time.time() - t0)
            print("page %d shard %d  %d/%d keys  %.0f keys/s  best %.3f  pool %d"
                  % (args.page, args.shard, start, stop, rate, float(pool_sc.max()) if pool_sc.size else -9,
                     pool_idx.shape[0]), flush=True)
            state["next"] = int(start)
            state["pool"] = [[int(i), float(s)] for i, s in zip(pool_idx, pool_sc)]
            json.dump(state, open(path, "w"))
    state["next"] = int(start)
    state["pool"] = [[int(i), float(s)] for i, s in zip(pool_idx, pool_sc)]
    json.dump(state, open(path, "w"))
    print("coarse done at %d of %d, %.0f keys/s" % (start, TOTAL,
                                                    (start - state.get("start0", 0)) / max(1e-9, time.time() - t0)),
          flush=True)
    if start < TOTAL:
        return 0

    keys = keys_of(pool_idx)
    fine = cscreen.scores(ct32, keys, QLOG, windows=args.windows + 4)
    order = np.argsort(-fine)[:50]
    conf = np.array([qforward.forward_marginal([int(x) for x in ct], [int(x) for x in keys[j]], QLOG) for j in order])
    best = order[int(np.argmax(conf))]
    key = [int(x) for x in keys[best]]
    lex = lexicon()
    text = l384.translit((ct - np.array(key)[np.arange(len(ct)) % L]) % N)
    cov = phrase_score(text, lex)["covered"]
    print("page %d: winner key %s  qforward %.3f  coverage %.3f" % (args.page, l384.translit(np.array(key)),
                                                                   float(conf.max()), cov), flush=True)
    state["winner"] = {"key": key, "qforward": float(conf.max()), "text": text, "coverage": cov}
    repair = repair_mod.best_repair(ct, key, QLOG, max_skip=15)
    rep_cov = phrase_score(repair["text"], lex)["covered"]
    print("  repaired: rot %d skips %s  quad %.3f  coverage %.3f  %s"
          % (repair["rot"], repair["skips"], repair["quad"], rep_cov, repair["text"][:90]), flush=True)
    state["repaired"] = {"rot": repair["rot"], "skips": repair["skips"], "quad": repair["quad"],
                         "coverage": rep_cov, "text": repair["text"]}
    state["complete"] = True
    json.dump(state, open(path, "w"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
