"""Lane 506: the book's own phrases as repeating keys, read by a decoder that can see the mechanism.

Lane 384 took every substring of the book's cleartext, of length eight to eighty, as a repeating key on all unsolved
blocks, and scored a hundred-rune prefix pointwise - plain subtraction, no drops, no bare F.  That is the same hole
K-EX-19 named: under the mechanism a pointwise score loses power, and a phrase key can be missed for a reason that has
nothing to do with the book.  The lengths below seventeen are no longer at issue - the ladder has closed six to eleven,
thirteen, sixteen, and the cheap search now closes twelve, fourteen and fifteen - so what lane 384 still owns is
seventeen and above.

This lane re-reads the affordable part of that range with the map's sharpest decoder:

    keys       every substring of the book's cleartext of length 17 to 24, both signs (about twenty thousand)
    stage 1    pointwise quadgram score of every key on every block, vectorised - the same screen lane 384 used,
               kept only as a shortlist
    stage 2    the two hundred best keys per block scored with the exact F-aware dynamic program - three-way Viterbi
               over bare F, single advance and double advance - which is what makes this a test rather than a screen
    null       two hundred random keys of the same lengths, through exactly the same two stages

Lengths 25 to 80 stay with lane 384's screen: an exact pass there is the cube of the key length and out of reach.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_506_phrase_faware.json")
IDX = l384.IDX
LENGTHS = list(range(17, 25))
SHORTLIST = 200


def book_keys():
    """every substring of the book's own cleartext, 17 to 24 runes, both signs"""
    pages = l384.m277.parse_master()
    keys = []
    for block in sorted(l384.CLEARTEXT):
        runes = np.asarray([IDX[c] for c in pages[block - 1] if c in IDX], dtype=np.int64)
        for L in LENGTHS:
            for s in range(0, len(runes) - L + 1):
                seg = runes[s:s + L]
                if len(set(seg.tolist())) < L // 2:      # a key half made of one rune is not a phrase
                    continue
                keys.append(seg.copy())
    return keys


def stage1(ct, keys_by_len, QLOG, sign):
    """pointwise quadgram score of every key, vectorised within each length"""
    n = len(ct)
    out = []
    for L, mat in keys_by_len.items():
        dec = (ct[None, :] - sign * mat[:, np.arange(n) % L]) % N
        idx = dec[:, 3:] * N ** 3 + dec[:, 2:-1] * N ** 2 + dec[:, 1:-2] * N + dec[:, :-3]
        sc = QLOG[idx].mean(axis=1)
        out.append((L, sc))
    return out


def stage2(ct, keys_by_len, sc_lists, QLOG, sign, shortlist=SHORTLIST):
    """the shortlist through the exact F-aware dynamic program"""
    n = len(ct)
    pool = []
    for L, sc in sc_lists:
        order = np.argsort(-sc)[:40]
        for j in order:
            pool.append((-float(sc[j]), L, int(j)))
    pool.sort()
    best_val, best_key, best_L = -1e18, None, None
    for _, L, j in pool[:shortlist]:
        key = [int(x) for x in (sign * keys_by_len[L][j]) % N]
        val = float(decode_fbare(ct, key, QLOG)[1]) / max(1, n - 3)
        if val > best_val:
            best_val, best_key, best_L = val, key, L
    return best_val, best_key, best_L


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    t0 = time.time()
    keys = book_keys()
    keys_by_len = {}
    for seg in keys:
        keys_by_len.setdefault(len(seg), []).append(seg)
    keys_by_len = {L: np.asarray(v, dtype=np.int64) for L, v in keys_by_len.items()}
    out["n_keys"] = int(sum(len(v) for v in keys_by_len.values()))
    out["lengths"] = LENGTHS
    print("keys %d across lengths %s (%.1f s)" % (out["n_keys"], sorted(keys_by_len), time.time() - t0), flush=True)

    rng = np.random.default_rng(506)
    rand_by_len = {L: rng.integers(0, N, size=(len(v), L)) for L, v in keys_by_len.items()}

    for page in [p for p in l417.unsolved() if str(p) not in rows]:
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 100:
            continue
        best = {}
        for sign in (1, -1):
            sc = stage1(ct, keys_by_len, QLOG, sign)
            val, key, L = stage2(ct, keys_by_len, sc, QLOG, sign)
            best["real_%+d" % sign] = dict(per_window=round(val, 4), length=L)
            sc_r = stage1(ct, rand_by_len, QLOG, sign)
            val_r, _, Lr = stage2(ct, rand_by_len, sc_r, QLOG, sign)
            best["null_%+d" % sign] = dict(per_window=round(val_r, 4), length=Lr)
        rows[str(page)] = dict(len=int(len(ct)), **best)
        print("page %2d len=%3d  best book phrase %8.4f (L%d)  best random %8.4f (L%d)  excess %+7.4f"
              % (page, len(ct), best["real_+1"]["per_window"], best["real_+1"]["length"],
                 best["null_+1"]["per_window"], best["null_+1"]["length"],
                 best["real_+1"]["per_window"] - best["null_+1"]["per_window"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    if rows:
        ex = sorted((r["real_+1"]["per_window"] - r["null_+1"]["per_window"], int(p)) for p, r in rows.items())
        print("\nworst %s  best page %d excess %+7.4f" % (ex[0], ex[-1][1], ex[-1][0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
