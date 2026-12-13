"""Lane 503: make the F-aware search cheaper per iteration, so the lengths limited by restarts can be reached.

The model is the one lanes 492/496/494/498 built and the map now treats as its sharpest (K-INST-94, K-INST-106):
a three-way Viterbi over (bare F written as F with no advance, ordinary rune with one advance, ordinary rune with two
advances for a dropped rune), scored by the quadgram mixture on the decoded text.  The search around it is coordinate
ascent: at each key position, screen all 29 values with the eight-window path screen, then run the whole dynamic
program on the five best.  That is five exact dynamic programs per key position per sweep - the expensive way round,
because the dynamic program re-derives the alignment that a single key rune barely changes.

So this lane splits the two jobs.  With the alignment held fixed, the objective is a plain sum of quadgram terms, and a
single key rune can be set to its exact best value over all 29 choices in one vectorised pass: only the terms touching
the positions that use that key rune move, which is four times a twelfth of the block at length twelve.  Alternating
that with the exact dynamic program is hard-EM: align, then set the key exactly, then re-align.  Same objective, a
different order of work, and the question is only whether it reaches further per minute of machine.

Nothing here re-defines the model.  decode_fbare and its alignment are reproduced from lane 492 rather than imported,
because lane 492's file is evidence pinned by sha256 in the ledger and must not change under a claim.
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
import lane_409_deletions as l409  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_492_fbare import F_RUNE, N, overlap  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402

PATH = os.path.join(HERE, "lane_503_em_climb.json")
IDX = l384.IDX
P_F, P_DROP = 0.035, 0.034


def decode_align(ct, key, QLOG, p_f=P_F, p_drop=P_DROP):
    """decode_fbare, but it also hands back the phase of every position and the kind of step that got there."""
    key = np.asarray(key, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    n, Lk = len(ct), len(key)
    P = (ct[:, None] - key[None, :]) % N
    log_single, log_double, log_f = np.log(1.0 - p_f - p_drop), np.log(p_drop), np.log(p_f)
    grid = np.arange(Lk)
    steps = (0, 1, 2)
    S = np.full((Lk, Lk, Lk), -np.inf)
    for a in grid:
        for b in grid:
            if (b - a) % Lk in steps:
                for c in grid:
                    if (c - b) % Lk in steps:
                        S[a, b, c] = 0.0
    args = [None] * n
    for j in range(3, n):
        A_, B_, C_ = P[j - 3], P[j - 2], P[j - 1]
        options = [(1, P[j], log_single)]
        if ct[j] == F_RUNE:
            options.append((0, np.zeros(Lk, dtype=np.int64), log_f))
        options.append((2, P[j], log_double))
        newS = np.full((Lk, Lk, Lk), -np.inf)
        arg_s = {}
        for s, runes, lp in options:
            D_ = runes[(grid + s) % Lk] if s else runes
            idx = (A_[:, None, None] * N ** 3 + B_[None, :, None] * N ** 2
                   + C_[None, None, :] * N + D_[None, None, :])
            tot = S + QLOG[idx] + lp
            arg_s[s] = np.argmax(tot, axis=0)
            newS[grid[:, None], grid[None, :], ((grid + s) % Lk)[None, :]] = np.max(tot, axis=0)
        S = newS
        args[j] = arg_s
    flat = int(np.argmax(S))
    a, b, c = np.unravel_index(flat, (Lk, Lk, Lk))
    phi = [0] * n
    phi[n - 1], phi[n - 2], phi[n - 3] = int(c), int(b), int(a)
    kind = [None] * n
    for j in range(n - 1, 2, -1):
        b_, c_, d_ = phi[j - 2], phi[j - 1], phi[j]
        for s, arg in args[j].items():
            if (c_ + s) % Lk != d_:
                continue
            kind[j] = {0: "F", 1: "turn", 2: "double"}[s]
            phi[j - 3] = int(arg[b_, c_])
            break
    phi = np.asarray(phi, dtype=np.int64)
    return float(np.max(S)), phi, kind


def decoded(ct, key, phi, kind):
    d = (ct - np.asarray(key)[phi]) % N
    d = np.where(np.asarray([k == "F" for k in kind]), F_RUNE, d)
    return d.astype(np.int64)


def polish(ct, key, QLOG, phi, kind, rounds=6):
    """Set each key rune to its exact best value over all 29, with the alignment held fixed."""
    key = np.asarray(key, dtype=np.int64).copy()
    n, L = len(ct), len(key)
    is_f = np.asarray([k == "F" for k in kind])
    d = decoded(ct, key, phi, kind)
    for _ in range(rounds):
        moved = False
        for v in range(L):
            pos = np.nonzero((phi == v) & ~is_f)[0]
            if len(pos) == 0:
                continue
            js = np.unique((pos[:, None] + np.arange(4)[None, :]).ravel())
            js = js[(js >= 3) & (js < n)]
            if len(js) == 0:
                continue
            quad = js[:, None] - np.array([3, 2, 1, 0])[None, :]
            inpos = np.isin(quad, pos)
            base = d[quad]
            curv = key[v]
            cur_sum = float(QLOG[(base[:, 0] * N ** 3 + base[:, 1] * N ** 2 + base[:, 2] * N + base[:, 3])].sum())
            cand = np.repeat(base[None, :, :], N, axis=0)
            if inpos.any():
                cvals = ((ct[quad[inpos]][None, :] - np.arange(N)[:, None]) % N)
                cand[:, inpos] = cvals
            idx = cand[:, :, 0] * N ** 3 + cand[:, :, 1] * N ** 2 + cand[:, :, 2] * N + cand[:, :, 3]
            sums = QLOG[idx].sum(axis=1)
            best = int(np.argmax(sums))
            if sums[best] > cur_sum + 1e-12:
                key[v] = best
                d[pos] = (ct[pos] - best) % N
                moved = True
            else:
                key[v] = curv
        if not moved:
            break
    return key


def climb_em(ct, L, QLOG, restarts=8, outers=5, rounds=6, seed=503):
    """Random restarts; each one alternates the exact dynamic program with exact key updates."""
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    for _ in range(restarts):
        k = rng.integers(0, N, size=L).astype(np.int64)
        cur, phi, kind = decode_align(ct, k, QLOG)
        for _o in range(outers):
            k2 = polish(ct, k, QLOG, phi, kind, rounds=rounds)
            val, phi2, kind2 = decode_align(ct, k2, QLOG)
            if val <= cur + 1e-9 and np.array_equal(k2, k):
                break
            k, cur, phi, kind = k2, val, phi2, kind2
        if cur > best:
            best, best_key = cur, np.asarray(k).copy()
    return float(best), [int(x) for x in best_key]


def hit_of(guess, key):
    g, k = np.asarray(guess), np.asarray(key)
    return float(max(np.mean(np.roll(g, s) == k) for s in range(len(k))))


def mode_solved(out, restarts):
    """The honesty check: a real page whose key is known.  Does the cheap search find that key?"""
    from lp import corpus, gematria as gp, solve, ciphers
    rows = out.setdefault("solved", {})
    QLOG = pscreen.mixture()
    for label, keyword in [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]:
        tag = "%s@%d" % (label, restarts)
        if tag in rows:
            continue
        page = corpus.page_by_label(label)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
        key = [int(x) for x in gp.keyword_to_indices(keyword)]
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
        rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
        true_txt = rig["plaintext"]
        t0 = time.time()
        val, guess = climb_em(ct, len(key), QLOG, restarts=restarts)
        got = "".join(NAMES[int(x)] for x in decoded(ct, guess, *decode_align(ct, guess, QLOG)[1:]))
        rows[tag] = dict(page=label, key=keyword, length=len(key), len=int(len(ct)),
                           score=round(val, 2), hit=round(hit_of(guess, key), 3),
                           overlap_rig=round(overlap(got, true_txt), 4),
                           seconds=round(time.time() - t0, 1), restarts=restarts,
                           head=got[:70], rig_head=true_txt[:70])
        print("%s L=%d: score %.2f hit %.2f overlap-rig %.4f  %.1fs  %s"
              % (label, len(key), val, rows[tag]["hit"], rows[tag]["overlap_rig"],
                 rows[tag]["seconds"], got[:60]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_gaps(out, lengths, restarts):
    """The lengths the ladder could not decide, read with the cheaper search."""
    rows = out.setdefault("gaps", {})
    QLOG = pscreen.mixture()
    pt = l477.cleartext(240)
    for L in lengths:
        tag = "%d@%d" % (L, restarts)
        if tag in rows:
            continue
        rng = np.random.default_rng(4980 + L)
        key = rng.integers(0, N, size=L)
        spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4990 + L), interrupters=spots,
                                      drop_rate=0.034), dtype=np.int64)
        t0 = time.time()
        val, guess = climb_em(ct, L, QLOG, restarts=restarts)
        rows[tag] = dict(length=L, len=int(len(ct)), score=round(float(val), 2),
                         hit=round(hit_of(guess, key), 3), restarts=restarts,
                         seconds=round(time.time() - t0, 1))
        print("L=%-2d len=%3d score %9.2f hit %.2f  %.1fs" % (L, len(ct), val, rows[tag]["hit"],
                                                             rows[tag]["seconds"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    mode = sys.argv[1] if len(sys.argv) > 1 else "solved"
    restarts = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    if mode == "solved":
        return mode_solved(out, restarts)
    if mode == "gaps":
        lengths = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [12, 14, 15]
        return mode_gaps(out, lengths, restarts)
    raise SystemExit("mode?  solved | gaps")


if __name__ == "__main__":
    sys.exit(main())
