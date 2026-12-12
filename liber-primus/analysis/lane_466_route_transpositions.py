"""Lane 466: route transpositions - rail fence, spirals and block reversals - the gap K-INST-79 named.

The columnar search of lanes 463 and 465 only covers orders that come from permuting the columns of a
write-then-read grid of one width.  K-INST-79 named what that leaves: route transpositions - a rail
fence, a spiral through a rectangle, a reversal of blocks - which are single fixed permutations rather
than a family of orders, and which the columnar enumeration never generates.

They are cheap to add because the pipeline of lane 465 does not care where an order came from: give it a
permutation, and it un-transposes, scores every candidate period by unigram as a shortlist, refines the
best twenty-five by quadgram and keeps the best.  So this lane builds the route orders explicitly - rail
fences of two to eight rails in both phases, spirals through every rectangle up to 12 by 12 in four
traversal directions, whole reversals and block reversals up to length twelve - and points the same
pipeline at them.

Power: a passage enciphered at period five and written through a four-rail fence.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402
import lane_456_linear_filter as l456  # noqa: E402
import lane_465_transposition_refined as l465  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_466_route_transpositions.json")
LAGS = (2, 3, 4, 5, 6, 7, 8, 9, 10)
SHORTLIST = 25


def rail_order(n, r, phase=0):
    """Index into the ciphertext for every plaintext position, for an r-rail fence."""
    rails = [[] for _ in range(r)]
    row, step = 0, 1
    if phase:
        row, step = 1, 1
    for i in range(n):
        rails[row].append(i)
        if row == 0:
            step = 1
        elif row == r - 1:
            step = -1
        row += step
    idx = np.empty(n, dtype=np.int64)
    off = 0
    for rail in rails:
        for j, i in enumerate(rail):
            idx[i] = off + j
        off += len(rail)
    return idx


def spiral_order(n, w, h, clockwise=True, start_corner=0):
    """Route of a w x h rectangle read as a spiral; positions outside n are skipped."""
    grid = [[-1] * w for _ in range(h)]
    cells = [(r, c) for r in range(h) for c in range(w)]
    top, bottom, left, right = 0, h - 1, 0, w - 1
    order = []
    while top <= bottom and left <= right:
        ring = []
        for c in range(left, right + 1):
            ring.append((top, c))
        for r in range(top + 1, bottom + 1):
            ring.append((r, right))
        if bottom > top:
            for c in range(right - 1, left - 1, -1):
                ring.append((bottom, c))
        if right > left:
            for r in range(bottom - 1, top, -1):
                ring.append((r, left))
        order.extend(ring)
        top += 1
        bottom -= 1
        left += 1
        right -= 1
    if not clockwise:
        order = order[::-1]
    if start_corner:
        k = order.index(min(order, key=lambda rc: (rc[0] * (1 if start_corner in (0, 3) else -1),
                                                   rc[1] * (1 if start_corner in (0, 1) else -1))))
        order = order[k:] + order[:k]
    pos = [p for p in order if p[0] * w + p[1] < n]
    idx = np.empty(len(pos), dtype=np.int64)
    for k, (r, c) in enumerate(pos):
        idx[r * w + c] = k
    return idx


def block_reverse(n, k):
    idx = np.empty(n, dtype=np.int64)
    for i in range(n):
        blk, off = divmod(i, k)
        idx[i] = blk * k + (k - 1 - off) if blk * k + k <= n else i
    return idx


def orders(n):
    out = []
    for r in range(2, 9):
        if r < n:
            for phase in (0, 1):
                out.append(("rail%d_%d" % (r, phase), rail_order(n, r, phase)))
    out.append(("reverse", np.arange(n - 1, -1, -1)))
    for k in range(2, 13):
        out.append(("blockrev%d" % k, block_reverse(n, k)))
    for w in range(2, 25):
        for h in range(2, 25):
            if w * h < n:
                continue
            for clockwise in (True, False):
                for corner in (0, 2):
                    try:
                        idx = spiral_order(n, w, h, clockwise, corner)
                    except Exception:
                        continue
                    if len(idx) == n:
                        out.append(("spiral%dx%d_%d_%d" % (w, h, clockwise, corner), idx))
    return out


def scan(c, keep=SHORTLIST):
    cands = []
    o = orders(len(c))
    for name, idx in o:
        V = c[idx]
        for L in LAGS:
            if L > len(c) // 8:
                continue
            total, keys = l465.uni_score(V[None, :], L)
            cands.append((float(total[0]), name, L, idx))
    cands.sort(key=lambda x: -x[0])
    best = None
    for _, name, L, idx in cands[:keep]:
        V = c[idx]
        _, keys = l465.uni_score(V[None, :], L)
        sc, _ = l465.refine(V, keys[0])
        if best is None or sc > best[0]:
            best = (sc, name, L)
    return best


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})
    out.setdefault("null", {})

    if "plant" not in out:
        rng = np.random.default_rng(4660)
        pt = l452.markov(240, 81)
        key = rng.integers(0, N, size=5)
        V = (pt + key[np.arange(len(pt)) % 5]) % N
        idx = rail_order(len(V), 4, 0)
        C = np.empty_like(V)
        C[idx] = V                      # C carries V through the fence
        sc, name, L = scan(C)
        out["plant"] = dict(true="rail4_0", true_lag=5, found=bool(name == "rail4_0"),
                            z=round(sc, 2), name=name, lag=L, cleartext_z=round(l456.quad_score(pt), 2))
        print("plant rail4 period5 -> %s lag %s z=%.2f (cleartext %.2f) found %s"
              % (name, L, sc, l456.quad_score(pt), out["plant"]["found"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    nulls = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0
    if nulls:
        for page in l451.unsolved()[:nulls]:
            tag = "n%d" % page
            if tag in out["null"]:
                continue
            c = l451.block(page)
            rng = np.random.default_rng(4670 + page)
            sc, name, L = scan(c[rng.permutation(len(c))])
            out["null"][tag] = dict(len=int(len(c)), z=round(sc, 2), name=name, lag=L)
            print("null  %-4s z=%.2f at %s lag %s" % (tag, sc, name, L), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        return 0

    for page in l451.unsolved():
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        sc, name, L = scan(c)
        out["blocks"][tag] = dict(len=int(len(c)), z=round(sc, 2), name=name, lag=L)
        print("page %-3s len=%3d best z %.2f at %s lag %s" % (page, len(c), sc, name, L), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
