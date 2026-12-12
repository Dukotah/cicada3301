"""Lane 384: are the book's own phrases the repeating key?

Every key the book states is a phrase of the book itself: DIVINITY on 03.jpg, FIRFUMFERENFE ("the circumference") on 14.jpg,
both taken from the page's own title.  The ladders cover keys of five, six and seven runes, so short words are being swept
exhaustively; but a phrase key of thirteen runes is 29^13 keys and out of reach, and the monogram screen (K-INST-23) only
sees periods up to about twenty, so lengths thirty to eighty are untested on every page.  The lag tests do not help: the
repeat filter drifts (K-COR-79) and restarts nowhere (K-COR-80), so a repeating key of length forty cannot be detected by
coincidence counting at all.

It can be detected by trying it.  The book supplies its own key vocabulary: the cleartext pages, about 1 300 runes of the
book's English.  Take every substring of length 8 to 80 of those runes, in both signs, as a repeating key on all sixty
unsolved blocks, and score the hundred-rune prefix with the same rune-quadgram table the ladder screens with.  Compare each
page's best against random keys of the same length at the same key count, and confirm the screen recovers a phrase key
planted by enciphering a cleartext page with a phrase drawn from another one.

Run: python3 analysis/lane_384_phrase_keys.py [--lengths 8-80] [--pages N] [--null 2000]
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import qscreen  # noqa: E402

N = 29
STD = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
IDX = {r: i for i, r in enumerate(STD)}
NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}   # 1-based master blocks whose reading is English
OUT = os.path.join(HERE, "lane_384_phrase_keys%s.json" % ("_shuffled" if "--shuffle" in sys.argv else ""))


def translit(seq):
    return "".join(NAMES[int(x)] for x in seq)


def names_to_idx(s):
    """inverse of translit(): greedy longest-name match, so a printed key can be scored again"""
    order = sorted(range(N), key=lambda i: -len(NAMES[i]))
    out, i = [], 0
    while i < len(s):
        for j in order:
            if s.startswith(NAMES[j], i):
                out.append(j)
                i += len(NAMES[j])
                break
        else:
            i += 1
    return np.array(out, dtype=np.int64)


def key_corpus(pages, LOG, bigram_null):
    """the cleartext blocks in whichever of identity / atbash reads more like English"""
    out, notes = [], []
    for n in sorted(CLEARTEXT):
        if n > len(pages):
            continue
        a = np.array([IDX[c] for c in pages[n - 1] if c in IDX], dtype=np.int64)
        if len(a) < 20:
            continue
        b = (28 - a) % N
        sa = float(LOG[a[:-1] * N + a[1:]].mean())
        sb = float(LOG[b[:-1] * N + b[1:]].mean())
        best, how = (a, "identity") if sa >= sb else (b, "atbash")
        out.append((n, best))
        notes.append({"block": n, "len": int(len(a)), "identity": round(sa, 3), "atbash": round(sb, 3),
                      "used": how, "head": translit(best[:40])})
    return out, notes


def quad_scores(ct, keys, sign):
    n = len(ct)
    L = keys.shape[1]
    tile = keys[:, np.arange(n) % L]
    p = (ct[None, :] - tile) % N if sign < 0 else (ct[None, :] + tile) % N
    return p


def score_matrix(p, QLOG):
    q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]]
    return q.mean(axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lengths", default="8-80")
    ap.add_argument("--pages", type=int, default=0, help="unsolved pages to use (0 = all)")
    ap.add_argument("--null", type=int, default=2000, help="random keys per page for the null")
    ap.add_argument("--prefix", type=int, default=100)
    ap.add_argument("--shuffle", action="store_true", help="matched null: permute every key's runes")
    args = ap.parse_args()
    lo, hi = (int(x) for x in args.lengths.split("-"))
    t0 = time.time()

    LOG = np.load(os.path.join(HERE, "lane_264_bigram_log.npy")) if os.path.exists(
        os.path.join(HERE, "lane_264_bigram_log.npy")) else None
    if LOG is None:
        LOG = m264.bigram_table()
    QLOG = qscreen.quad_table()

    pages = m277.parse_master()
    pool, notes = key_corpus(pages, LOG, qscreen.BIGRAM_NULL)
    if args.shuffle:
        rng0 = np.random.default_rng(770077)
        pool = [(n, a[rng0.permutation(len(a))]) for n, a in pool]
    rc = {n: a for n, a in pool}
    print("key corpus:", [(n, len(a)) for n, a in pool], sum(len(a) for _, a in pool), "runes", flush=True)

    targets = [n for n in range(1, len(pages) + 1) if n not in CLEARTEXT and len(pages[n - 1]) >= 40]
    if args.pages:
        targets = targets[:args.pages]
    cts = {n: np.array([IDX[c] for c in pages[n - 1]], dtype=np.int64)[:args.prefix] for n in targets}
    print("unsolved blocks:", len(targets), flush=True)

    # key strings per length, both signs, from every substring of every cleartext block
    rng = np.random.default_rng(20240601)
    best = {n: {"score": -1e18} for n in targets}
    hits, null_stats = [], {}
    total_keys = 0
    for L in range(lo, hi + 1):
        mats = []
        for n, a in pool:
            if len(a) < L:
                continue
            w = np.lib.stride_tricks.sliding_window_view(a, L)
            mats.append(w[::1])
        if not mats:
            continue
        K = np.concatenate(mats, axis=0)
        total_keys += len(K)
        for n in targets:
            ct = cts[n]
            keys = np.concatenate([K, K], axis=0)
            for si, sign in enumerate((-1, +1)):
                kk = keys[si * len(K):(si + 1) * len(K)]
                sc = score_matrix(quad_scores(ct, kk, sign), QLOG)
                j = int(np.argmax(sc))
                if sc[j] > best[n]["score"]:
                    tiled = kk[j][np.arange(len(ct)) % L]
                    head = (ct - tiled) % N if sign < 0 else (ct + tiled) % N
                    best[n] = {"score": float(sc[j]), "L": L, "sign": sign, "key": translit(kk[j]),
                               "head": translit(head)[:48]}
        print("L=%2d  keys=%5d  cum %7d  %5.1fs" % (L, len(K), total_keys, time.time() - t0), flush=True)

    # null: random keys of a mid and a long length, same count as the real family, per page
    Ktot = total_keys
    for n in targets:
        ct = cts[n]
        zs = []
        for L in np.unique([8, 13, 29, 47]):
            rk = rng.integers(0, N, size=(max(400, args.null // 4), int(L)))
            sc = score_matrix(quad_scores(ct, rk, -1), QLOG)
            zs.append(sc)
        z = np.concatenate(zs)
        mu, sd = float(z.mean()), float(z.std())
        null_stats[n] = {"mean": mu, "sd": sd, "n": int(len(z))}
        best[n]["z"] = (best[n]["score"] - mu) / sd
        best[n]["rand_max_z"] = (float(z.max()) - mu) / sd

    # planted control: encipher cleartext block 4 with a phrase from block 9
    ctrl = {}
    for (src, dst) in [(9, 4), (10, 4)]:
        if src in rc and dst in rc:
            pl = rc[dst]
            keyL = 13
            k = rc[src][37:37 + keyL]
            if len(k) < keyL:
                continue
            ct = (pl - k[np.arange(len(pl)) % keyL]) % N
            ct = ct[:args.prefix]
            found = {}
            for L in (13,):
                mats = [np.lib.stride_tricks.sliding_window_view(a, L) for _, a in pool if len(a) >= L]
                Kc = np.concatenate(mats, axis=0)
                sc = score_matrix(quad_scores(ct, Kc, +1), QLOG)
                order = np.argsort(-sc)[:5]
                tr = int(np.where((Kc == k).all(axis=1))[0][0])
                found[str(L)] = {"true_rank": int(1 + (sc > sc[tr]).sum()), "of": int(len(sc)),
                                 "top": [translit(Kc[j]) for j in order],
                                 "true_z": round(float((sc[tr] - sc.mean()) / sc.std()), 2)}
            ctrl["%d->%d" % (src, dst)] = {"key": translit(k), "L": keyL, "screen": found}

    res = {"lengths": [lo, hi], "prefix": args.prefix, "key_corpus": notes, "key_count": int(total_keys),
           "unsolved_blocks": targets, "best_per_page": {str(n): best[n] for n in targets},
           "null": null_stats, "control": ctrl, "seconds": round(time.time() - t0, 1)}
    json.dump(res, open(OUT, "w"), indent=1)
    top = sorted(({**v, "page": n} for n, v in best.items()), key=lambda d: -d["z"])[:8]
    for d in top:
        print("page %2d  z=%5.2f  L=%2d sign=%+d  key=%s  -> %s" % (d["page"], d["z"], d["L"], d["sign"], d["key"], d["head"]),
              flush=True)
    print("null z of a random maximum: %.2f (mean of pages)" %
          float(np.mean([v["rand_max_z"] for v in best.values()])), flush=True)
    print(json.dumps(ctrl, ensure_ascii=False)[:800], flush=True)
    print("done %.1fs -> %s" % (time.time() - t0, OUT), flush=True)


if __name__ == "__main__":
    main()
