"""Lane 326: six-rune keys, made affordable by screening on a few corpus windows at once.

29^6 = 594 823 381 keys, three orders of magnitude beyond what lane 319 is doing, so the screen has to be
rebuilt rather than scaled.  Two savings make it writable:

  * windows are taken from several pages at once, so one pass over the key space screens the whole corpus;
  * the window count is small (20), and each window is judged under the best of two constant phase shifts,
    because a repair inside a window is rare and a shift of one is enough to restore the phase for the rest
    of that window.

Both savings cost power, and the power is what this file measures before it is pointed at the corpus: a page
generated from a known six-rune key is screened with the same coarse screen and the rank of the true key is
reported.  If that rank is far from the front, the screen is too coarse and the run is not worth starting.

Verification of survivors is the same two-draw decoder as everywhere else: the top COARSE_KEEP keys are
decoded on every unsolved page and judged by adjacency of dictionary words, since score alone is not a
certificate (K-COR-55).
"""
import argparse
import itertools
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_318_four_keys import dp_key  # noqa: E402

N = 29
W = 25
L = 6
SHIFTS = tuple(range(L))     # a page's key phase is unknown, so every rotation has to be allowed for
BATCH = 1_000_000
NWIN = 20
COARSE_KEEP = 4000
Q = 0.763
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lane_326_six_keys.json")


def windows_from(pages, nwin=NWIN):
    """twenty windows spread over the corpus, so one pass over the keys scores all of them"""
    cand = []
    for c in pages:
        for start in range(5, max(6, len(c) - W - 6), 40):
            cand.append((c, start))
    take = np.linspace(0, len(cand) - 1, nwin).astype(int)
    return [cand[i] for i in take]


def coarse_screen(keys, wins, LOG):
    """best-of-two-shifts score of every key over the chosen windows, summed; vectorised over keys"""
    ext = np.tile(keys, (1, int(math.ceil((W + max(s for s in SHIFTS)) / L)) + 1))
    total = np.zeros(keys.shape[0])
    for c, start in wins:
        seg = c[start:start + W]
        best = np.full(keys.shape[0], -1e18)
        for sh in SHIFTS:
            p = (seg[None, :] - ext[:, sh:sh + W]) % N
            sc = LOG[p[:, :-1], p[:, 1:]].mean(axis=1)
            best = np.maximum(best, sc)
        total += best
    return total


def key_batches(batch=BATCH):
    """every six-rune key, in batches, without ever holding the whole space: the first rune is the slow axis"""
    prefix = np.array(list(itertools.product(range(N), repeat=L - 1)), dtype=np.int32)
    step = batch // N
    for i in range(0, prefix.shape[0], step):
        block = prefix[i:i + step]
        yield np.concatenate([np.repeat(np.arange(N)[:, None], block.shape[0], axis=1).ravel()[:, None],
                              np.repeat(block, N, axis=0)], axis=1)


def encode_repair(plain, key, q, rng):
    out, pos = [], 0
    for p in plain:
        v = (p + key[pos % len(key)]) % N
        pos += 1
        if out and v == out[-1] and rng.rand() < q:
            v = (out[-1] + 1 + int(rng.randint(N - 1))) % N
            pos += 1
        out.append(int(v))
    return np.array(out, dtype=np.int32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control-only", action="store_true")
    ap.add_argument("--minutes", type=float, default=0.0, help="stop after this many minutes, checkpointing")
    args = ap.parse_args()

    TAB = m264.bigram_table()
    LOG = TAB.reshape(N, N).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    cpages = [np.array([IDX[ch] for ch in t], dtype=np.int32)
              for n, t in enumerate(pages, start=1) if n not in CLEARTEXT and len(t) >= 40]
    wins = windows_from(cpages)
    out = {"L": L, "nwin": NWIN, "shifts": list(SHIFTS), "batch": BATCH, "keep": COARSE_KEEP}
    print("windows from %d pages" % len({id(c) for c, _ in wins}), flush=True)

    # control: the coarse screen's power on a page generated from a known six-rune key
    plain = m285.to_idx(json.load(open(os.path.join(m277.LP, "analysis", "lane_292_deep_check.json"),
                                       encoding="utf-8"))["pages"]["13"]["best_text"])
    rng = np.random.RandomState(3301)
    key_true = [3, 11, 20, 7, 25, 2]
    cq = encode_repair(plain, key_true, Q, rng)
    ctrl_pages = [cq] + cpages[:5]
    ctrl_wins = windows_from(ctrl_pages)
    t0 = time.time()
    # the control need not scan the whole space: the true key's own score is compared with a large random
    # sample, which gives its rank among sample + 1
    rng2 = np.random.RandomState(7)
    sample = rng2.randint(N, size=(200000, L))
    sc_true_self = coarse_screen(np.array([key_true]), windows_from([cq]), LOG)[0]
    sc_self = coarse_screen(sample, windows_from([cq]), LOG)
    rank_self = int((sc_self >= sc_true_self).sum()) + 1
    sc = coarse_screen(sample, ctrl_wins, LOG)
    sc_true = coarse_screen(np.array([key_true]), ctrl_wins, LOG)[0]
    rank = int((sc >= sc_true).sum()) + 1
    out["control"] = {"key": key_true, "page_len": int(len(cq)),
                      "score_true": round(float(sc_true), 4),
                      "own_page": {"windows": NWIN, "rank_among_sample": rank_self,
                                   "score_true": round(float(sc_true_self), 4)},
                      "mixed_pages": {"windows": NWIN, "rank_among_sample": rank},
                      "sample": int(sample.shape[0]),
                      "projected_rank_in_594M_own_page": int(round(rank_self / sample.shape[0] * N ** L)),
                      "seconds": round(time.time() - t0, 1)}
    print("control", out["control"], flush=True)
    with open(CHECK, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    if args.control_only:
        return

    # corpus: batches of keys, best kept, checkpoints so the run is resumable
    lex = lexicon()
    kept = []
    deadline = time.time() + args.minutes * 60 if args.minutes else None
    for keys in key_batches():
        sc = coarse_screen(keys, wins, LOG)
        idx = np.argsort(-sc)[:200]
        kept.extend([[int(v) for v in keys[j]], round(float(sc[j]), 4)] for j in idx)
        kept.sort(key=lambda r: -r[1])
        kept = kept[:COARSE_KEEP]
        out["progress"] = {"last_key": [int(v) for v in keys[-1]], "keys_done_of": int(N ** L),
                           "best": kept[:5]}
        print("progress", out["progress"], flush=True)
        with open(CHECK, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        if deadline and time.time() > deadline:
            break

    hits = []
    for key, sc in kept[:COARSE_KEEP]:
        for n, c in enumerate(cpages, start=1):
            s2, path = dp_key(c, key, LOG)
            cert = phrase_score(render(path[:200]), lex)
            if cert["pairs"] > 0:
                hits.append({"key": key, "score": round(float(s2), 4), "page": n,
                             "pairs": cert["pairs"], "text": render(path[:60])})
    out["hits"] = hits
    print("hits", hits[:5], flush=True)
    with open(CHECK, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
