"""Lane 533: the alignment dynamic program only ever holds reachable states, so the reach ladder gets cheaper.

Lane 503 made the search cheap per iteration by splitting alignment from key-setting (hard-EM).  What it did not do is
shrink the alignment itself: `decode_align` allocates a full `L x L x L` table over the key indices of the last three
positions and fills the unreachable cells with -inf.  But the model only permits steps of 0, 1 and 2, so from a base
index `a` the two following indices are `b = a + s1` and `c = b + s2` with `s1, s2` in `{0, 1, 2}`: nine states per base
instead of L squared - at L = 16 that is 144 reachable states out of 4096 cells, and the table is rebuilt at every one of
the ~250 positions, three times per position over the step options.

The sparse form is not an approximation.  A state is `(a, s1, s2)` and a transition at position `j` choosing step `s`
goes to `(a + s1, s2, s)`, so each new state has exactly three preimages (one per `s1`) and the maximum over the old `a`
in the dense code is the maximum over those three.  Same objective, same states, same answer; the only difference is that
the unreachable cells are never materialised.  The lane proves that rather than asserting it: `selftest` compares the two
implementations value for value and re-scores both returned paths, on random ciphertexts at five key lengths.

What it buys is reach: `K-INST-161` and `K-INST-162` measured the ladder in restarts (sixteen needs 1024 to hit 1.00 at
17.4 minutes a block, eighteen fails at 64), so a constant factor in the alignment is a constant factor in the longest key
the corpus has been read at.  `bench` measures that factor directly instead of quoting it.

Nothing here re-defines the model: `decode_align` is imported from lane 503 and used as the reference.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
import lane_503_em_climb as l503  # noqa: E402
from lane_492_fbare import F_RUNE, N  # noqa: E402

PATH = os.path.join(HERE, "lane_533_sparse_align.json")
P_F, P_DROP = l503.P_F, l503.P_DROP
KIND = {0: "F", 1: "turn", 2: "double"}


def decode_align_sparse(ct, key, QLOG, p_f=P_F, p_drop=P_DROP):
    """decode_align from lane 503, with the state table indexed by (base, two steps) instead of three indices."""
    key = np.asarray(key, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    n, L = len(ct), len(key)
    if n < 4:
        raise ValueError("needs at least four positions")
    P = (ct[:, None] - key[None, :]) % N
    log_single, log_double, log_f = np.log(1.0 - p_f - p_drop), np.log(p_drop), np.log(p_f)
    base = np.arange(L)
    B_of = np.stack([(base + s1) % L for s1 in range(3)], axis=1)  # (L, 3) b for each (a, s1)
    SV = np.zeros((L, 3, 3))  # [a, s1, s2]; every reachable state starts at zero, as in the dense table
    BT = [None] * n
    for j in range(3, n):
        options = [(1, P[j], log_single)]
        if ct[j] == F_RUNE:
            options.append((0, None, log_f))
        options.append((2, P[j], log_double))
        newSV = np.full((L, 3, 3), -np.inf)
        bt = np.zeros((3, L, 3), dtype=np.int8)  # [s, b, s2] -> winning s1
        head = P[j - 3][:, None, None] * N ** 3 + P[j - 2][B_of][:, :, None] * N ** 2
        for s, D_row, lp in options:
            tot = np.empty((L, 3, 3))
            for s2 in range(3):
                c = (B_of + s2) % L
                idx = head + P[j - 1][c][:, :, None] * N
                idx = idx + (0 if D_row is None else D_row[(c + s) % L][:, :, None])
                tot[:, :, s2] = SV[:, :, s2] + QLOG[idx[:, :, 0]] + lp
            cand, arg = None, None
            for s1 in range(3):
                v = np.roll(tot[:, s1, :], s1, axis=0)  # target base b = (a + s1) % L
                if cand is None:
                    cand, arg = v.copy(), np.zeros((L, 3), dtype=np.int8)
                else:
                    upd = v >= cand
                    arg[upd] = s1
                    cand[upd] = v[upd]
            newSV[:, :, s] = cand
            bt[s] = arg
        SV = newSV
        BT[j] = bt
    flat = int(np.argmax(SV))
    a0, s1_0, s2_0 = np.unravel_index(flat, (L, 3, 3))
    a_, s1_, s2_ = int(a0), int(s1_0), int(s2_0)
    phi = [0] * n
    kind = [None] * n
    phi[n - 3] = a_
    phi[n - 2] = (a_ + s1_) % L
    phi[n - 1] = (phi[n - 2] + s2_) % L
    for j in range(n - 1, 2, -1):
        kind[j] = KIND[s2_]
        w = int(BT[j][s2_][a_, s1_])
        a_, s1_, s2_ = (a_ - w) % L, w, s1_
        phi[j - 3] = a_
    return float(np.max(SV)), np.asarray(phi, dtype=np.int64), kind


def rescore_dp(ct, key, phi, kind, QLOG, p_f=P_F, p_drop=P_DROP):
    """The alignment's own accounting: only the closing rune of a window is an F rune, earlier slots use (ct - key).
    This is what decode_align maximises, so a returned path must re-score to the reported value under it."""
    ct = np.asarray(ct, dtype=np.int64)
    key = np.asarray(key, dtype=np.int64)
    n, L = len(ct), len(key)
    P = (ct - key[np.asarray(phi)]) % N
    lp = {"F": np.log(p_f), "turn": np.log(1.0 - p_f - p_drop), "double": np.log(p_drop)}
    tot = 0.0
    for j in range(3, n):
        s = (int(phi[j]) - int(phi[j - 1])) % L
        d4 = F_RUNE if s == 0 else int(P[j])
        tot += QLOG[P[j - 3] * N ** 3 + P[j - 2] * N ** 2 + P[j - 1] * N + d4]
        tot += lp[kind[j]]
    return float(tot)


def rescore(ct, key, phi, kind, QLOG, p_f=P_F, p_drop=P_DROP):
    """The same objective read off the decode the instrument prints: an F rune is the rune F in every window it appears in.
    The two conventions are not the same objective, and the gap between them is what `fcheck` measures."""
    ct = np.asarray(ct, dtype=np.int64)
    key = np.asarray(key, dtype=np.int64)
    d = (ct - key[np.asarray(phi)]) % N
    for j, k in enumerate(kind):
        if k == "F":
            d[j] = F_RUNE
    lp = {"F": np.log(p_f), "turn": np.log(1.0 - p_f - p_drop), "double": np.log(p_drop)}
    tot = 0.0
    for j in range(3, len(ct)):
        tot += QLOG[d[j - 3] * N ** 3 + d[j - 2] * N ** 2 + d[j - 1] * N + d[j]]
        tot += lp[kind[j]]
    return float(tot)


def climb_sparse(ct, L, QLOG, restarts=8, outers=5, rounds=6, seed=503):
    """climb_em from lane 503 with the sparse alignment; the key-setting step is imported, not re-derived."""
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    for _ in range(restarts):
        k = rng.integers(0, N, size=L).astype(np.int64)
        cur, phi, kind = decode_align_sparse(ct, k, QLOG)
        for _o in range(outers):
            k2 = l503.polish(ct, k, QLOG, phi, kind, rounds=rounds)
            val, phi2, kind2 = decode_align_sparse(ct, k2, QLOG)
            if val <= cur + 1e-9 and np.array_equal(k2, k):
                break
            k, cur, phi, kind = k2, val, phi2, kind2
        if cur > best:
            best, best_key = cur, np.asarray(k).copy()
    return float(best), [int(x) for x in best_key]


def decode_align_batch(ct, keys, QLOG, p_f=P_F, p_drop=P_DROP):
    """The same alignment for a batch of keys at once: the restarts of a climb are independent, so they share the calls."""
    keys = np.asarray(keys, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    B, L = keys.shape
    n = len(ct)
    P = (ct[None, :, None] - keys[:, None, :]) % N  # (B, n, L)
    log_single, log_double, log_f = np.log(1.0 - p_f - p_drop), np.log(p_drop), np.log(p_f)
    base = np.arange(L)
    B_of = np.stack([(base + s1) % L for s1 in range(3)], axis=1)  # (L, 3)
    SV = np.zeros((B, L, 3, 3))
    BT = [None] * n
    for j in range(3, n):
        options = [(1, P[:, j], log_single)]
        f_row = ct[j] == F_RUNE
        if f_row:
            options.append((0, None, log_f))
        options.append((2, P[:, j], log_double))
        newSV = np.full((B, L, 3, 3), -np.inf)
        bt = np.zeros((3, B, L, 3), dtype=np.int8)
        head = P[:, j - 3][:, :, None, None] * N ** 3 + P[:, j - 2][:, B_of][:, :, :, None] * N ** 2
        for s, D_row, lp in options:
            tot = np.empty((B, L, 3, 3))
            for s2 in range(3):
                c = (B_of + s2) % L
                part = head + P[:, j - 1][:, c][:, :, :, None] * N
                if D_row is not None:
                    part = part + D_row[:, (c + s) % L][:, :, :, None]
                tot[:, :, :, s2] = SV[:, :, :, s2] + QLOG[part[:, :, :, 0]] + lp
            cand, arg = None, None
            for s1 in range(3):
                v = np.roll(tot[:, :, s1, :], s1, axis=1)
                if cand is None:
                    cand, arg = v.copy(), np.zeros((B, L, 3), dtype=np.int8)
                else:
                    upd = v >= cand
                    arg[upd] = s1
                    cand[upd] = v[upd]
            newSV[:, :, :, s] = cand
            bt[s] = arg
        SV = newSV
        BT[j] = bt
    flat = SV.reshape(B, -1).argmax(axis=1)
    vals = SV.reshape(B, -1)[np.arange(B), flat]
    a_arr, s1_arr, s2_arr = np.unravel_index(flat, (L, 3, 3))
    a_arr, s1_arr, s2_arr = a_arr.astype(np.int64), s1_arr.astype(np.int64), s2_arr.astype(np.int64)
    bidx = np.arange(B)
    phi = np.zeros((B, n), dtype=np.int64)
    kind = np.empty((B, n), dtype=object)
    phi[:, n - 3] = a_arr
    phi[:, n - 2] = (a_arr + s1_arr) % L
    phi[:, n - 1] = (phi[:, n - 2] + s2_arr) % L
    for j in range(n - 1, 2, -1):
        kind[:, j] = np.array([KIND[int(x)] for x in s2_arr], dtype=object)
        w = BT[j][s2_arr, bidx, a_arr, s1_arr].astype(np.int64)
        a_arr, s1_arr, s2_arr = (a_arr - w) % L, w, s1_arr
        phi[:, j - 3] = a_arr
    return vals, phi, kind


def climb_batch(ct, L, QLOG, restarts=8, outers=5, rounds=6, seed=503, chunk=32):
    """climb_em with the restarts run `chunk` at a time through the batched alignment.

    The acceptance rule is lane 503's, not an improvement on it: climb_em takes the new key whether or not it scores
    better and stops only when the key stops changing, so a climb can step downhill and climb again.  A monotone variant
    looks equivalent and is not - at 1024 restarts it read 0.19 where climb_em reads 1.00 (K-INST-171)."""
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    done = 0
    while done < restarts:
        B = min(chunk, restarts - done)
        done += B
        keys = rng.integers(0, N, size=(B, L)).astype(np.int64)
        vals, phis, kinds = decode_align_batch(ct, keys, QLOG)
        for _o in range(outers):
            k2 = np.stack([l503.polish(ct, keys[b], QLOG, np.asarray(phis[b]), list(kinds[b]), rounds=rounds)
                           for b in range(B)])
            val2, phi2, kind2 = decode_align_batch(ct, k2, QLOG)
            stuck = (val2 <= vals + 1e-9) & np.all(k2 == keys, axis=1)
            keys, vals, phis, kinds = k2, val2, phi2, kind2
            if bool(stuck.all()):
                break
        b = int(np.argmax(vals))
        if vals[b] > best:
            best, best_key = float(vals[b]), [int(x) for x in keys[b]]
    return best, best_key


def mode_selftest(out):
    rows = out.setdefault("selftest", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5330)
    for L, n in [(5, 40), (8, 120), (12, 200), (16, 240), (6, 260)]:
        tag = "L%d_n%d" % (L, n)
        if tag in rows:
            continue
        ct = rng.integers(0, N, size=n).astype(np.int64)
        if n > 60:
            ct[::37] = F_RUNE
        key = rng.integers(0, N, size=L).astype(np.int64)
        vd, pd, kd = l503.decode_align(ct, key, QLOG)
        vs, ps, ks = decode_align_sparse(ct, key, QLOG)
        rows[tag] = dict(length=L, n=n, dense=round(vd, 6), sparse=round(vs, 6),
                         delta=round(vs - vd, 12),
                         rescores=[round(rescore_dp(ct, key, pd, kd, QLOG), 6),
                                   round(rescore_dp(ct, key, ps, ks, QLOG), 6)],
                         paths_identical=bool(np.array_equal(pd, ps)),
                         kinds_identical=bool(kd == ks))
        print("%-10s dense %12.6f sparse %12.6f  delta %.2e  rescore %.6f/%.6f  path %s"
              % (tag, vd, vs, vs - vd, rows[tag]["rescores"][0], rows[tag]["rescores"][1],
                 rows[tag]["paths_identical"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_bench(out):
    rows = out.setdefault("bench", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5331)
    for L in (8, 12, 16):
        tag = "L%d" % L
        if tag in rows:
            continue
        ct = rng.integers(0, N, size=250).astype(np.int64)
        ct[::41] = F_RUNE
        key = rng.integers(0, N, size=L).astype(np.int64)
        reps = 3 if L >= 16 else 6
        t0 = time.time()
        for _ in range(reps):
            l503.decode_align(ct, key, QLOG)
        td = (time.time() - t0) / reps
        t0 = time.time()
        for _ in range(reps):
            decode_align_sparse(ct, key, QLOG)
        ts = (time.time() - t0) / reps
        rows[tag] = dict(length=L, n=250, dense_s=round(td, 4), sparse_s=round(ts, 4),
                         speedup=round(td / ts, 2) if ts > 0 else None)
        print("L=%-2d dense %.4fs sparse %.4fs  x%.1f" % (L, td, ts, td / ts), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_batchtest(out):
    rows = out.setdefault("batchtest", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5332)
    for L, n, B in [(8, 120, 8), (12, 200, 8), (16, 240, 6)]:
        tag = "L%d_n%d_B%d" % (L, n, B)
        if tag in rows:
            continue
        ct = rng.integers(0, N, size=n).astype(np.int64)
        ct[::37] = F_RUNE
        keys = rng.integers(0, N, size=(B, L)).astype(np.int64)
        vals, phis, kinds = decode_align_batch(ct, keys, QLOG)
        single = [decode_align_sparse(ct, keys[b], QLOG) for b in range(B)]
        cand = {"length": L, "n": n, "batch": [round(float(v), 6) for v in vals],
                "single": [round(float(s[0]), 6) for s in single],
                "rescored": [round(rescore_dp(ct, keys[b], phis[b], list(kinds[b]), QLOG), 6) for b in range(B)]}
        cand["max_delta"] = round(float(np.max(np.abs(vals - np.array([s[0] for s in single])))), 12)
        cand["paths_identical"] = [bool(np.array_equal(phis[b], single[b][1])) for b in range(B)]
        rows[tag] = cand
        print("%-14s max delta %.2e  rescore==value %s  paths %s"
              % (tag, cand["max_delta"],
                 [round(a - b, 6) for a, b in zip(cand["rescored"], cand["batch"])],
                 cand["paths_identical"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_batchbench(out):
    rows = out.setdefault("batchbench", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5333)
    for L, B in [(12, 32), (16, 32), (16, 64)]:
        tag = "L%d_B%d" % (L, B)
        if tag in rows:
            continue
        ct = rng.integers(0, N, size=250).astype(np.int64)
        ct[::41] = F_RUNE
        keys = rng.integers(0, N, size=(B, L)).astype(np.int64)
        t0 = time.time()
        for b in range(B):
            decode_align_sparse(ct, keys[b], QLOG)
        t_single = time.time() - t0
        t0 = time.time()
        decode_align_batch(ct, keys, QLOG)
        t_batch = time.time() - t0
        rows[tag] = dict(length=L, batch=B, n=250, per_key_single=round(t_single / B, 4),
                         per_key_batch=round(t_batch / B, 4), speedup=round(t_single / t_batch, 2))
        print("L=%-2d B=%-2d single %.4fs/key batch %.4fs/key  x%.1f"
              % (L, B, t_single / B, t_batch / B, t_single / t_batch), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_reach(out, L, restarts, seed):
    rows = out.setdefault("reach", {})
    tag = "L%d@%d@%d" % (L, restarts, seed)
    if tag in rows:
        return 0
    QLOG = pscreen.mixture()
    import lane_409_deletions as l409
    import lane_477_drift_decode as l477
    pt = l477.cleartext(240)
    rng = np.random.default_rng(4980 + L)
    key = rng.integers(0, N, size=L)
    spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4990 + L), interrupters=spots,
                                  drop_rate=0.034), dtype=np.int64)
    t0 = time.time()
    val, guess = climb_batch(ct, L, QLOG, restarts=restarts, seed=seed)
    rows[tag] = dict(length=L, len=int(len(ct)), score=round(val, 2),
                     hit=round(l503.hit_of(guess, key), 3), restarts=restarts,
                     seconds=round(time.time() - t0, 1), chunk=32)
    print("L=%-2d len=%3d score %9.2f hit %.2f  %.0fs for %d restarts"
          % (L, len(ct), val, rows[tag]["hit"], rows[tag]["seconds"], restarts), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


def mode_pathcheck(out):
    """Which implementation's returned path actually attains its own maximum, on the cases where the re-score disagreed."""
    rows = out.setdefault("pathcheck", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5332)
    for L, n, B in [(8, 120, 8), (12, 200, 8)]:
        ct = rng.integers(0, N, size=n).astype(np.int64)
        ct[::37] = F_RUNE
        keys = rng.integers(0, N, size=(B, L)).astype(np.int64)
        vals, phis, kinds = decode_align_batch(ct, keys, QLOG)
        for b in range(B):
            vd, pd, kd = l503.decode_align(ct, keys[b], QLOG)
            vs, ps, ks = decode_align_sparse(ct, keys[b], QLOG)
            tag = "L%d_b%d" % (L, b)
            rows[tag] = dict(length=L, index=b, dense=round(vd, 6), sparse=round(vs, 6),
                             batch=round(float(vals[b]), 6),
                             rescore_dense=round(rescore_dp(ct, keys[b], pd, kd, QLOG), 6),
                             rescore_sparse=round(rescore_dp(ct, keys[b], ps, ks, QLOG), 6),
                             rescore_batch=round(rescore_dp(ct, keys[b], phis[b], list(kinds[b]), QLOG), 6),
                             dense_path_eq_sparse=bool(np.array_equal(pd, ps)))
        print("L=%d done" % L, flush=True)
    bad = {k: v for k, v in rows.items() if abs(v["rescore_dense"] - v["dense"]) > 1e-6}
    print("paths that miss their own maximum: %d of %d" % (len(bad), len(rows)), flush=True)
    for k in list(bad)[:6]:
        print("  %s dense %.3f vs rescore %.3f  (sparse %.3f/%.3f batch %.3f/%.3f)"
              % (k, bad[k]["dense"], bad[k]["rescore_dense"], bad[k]["sparse"],
                 bad[k]["rescore_sparse"], bad[k]["batch"], bad[k]["rescore_batch"]), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


def mode_fcheck(out, L=12, wrong=200):
    """How much does the F window inconsistency cost?  The DP scores later windows with (ct - key) at a position its own
    decode prints as an F rune, so the path's re-score under the decode's own convention differs from the DP value."""
    rows = out.setdefault("fcheck", {})
    tag = "L%d_%d" % (L, wrong)
    if tag in rows:
        return 0
    QLOG = pscreen.mixture()
    import lane_409_deletions as l409
    import lane_477_drift_decode as l477
    pt = l477.cleartext(240)
    rng = np.random.default_rng(4980 + L)
    key = rng.integers(0, N, size=L)
    spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4990 + L), interrupters=spots,
                                  drop_rate=0.034), dtype=np.int64)
    n = len(ct)
    vA, phi, kind = decode_align_sparse(ct, key, QLOG)
    vB = rescore(ct, key, phi, kind, QLOG)
    nf = sum(1 for k in kind if k == "F")
    others = []
    rng2 = np.random.default_rng(9001 + L)
    t0 = time.time()
    for _ in range(wrong):
        k = rng2.integers(0, N, size=L)
        vA_w, phi_w, kind_w = decode_align_sparse(ct, k, QLOG)
        others.append((vA_w, rescore(ct, k, phi_w, kind_w, QLOG)))
    a = np.array(others)
    rows[tag] = dict(length=L, n=n, f_positions=nf,
                     plant_A=round(vA, 3), plant_B=round(vB, 3),
                     wrong_A_median=round(float(np.median(a[:, 0])), 3),
                     wrong_A_max=round(float(a[:, 0].max()), 3),
                     wrong_B_median=round(float(np.median(a[:, 1])), 3),
                     wrong_B_max=round(float(a[:, 1].max()), 3),
                     margin_A=round(vA - float(a[:, 0].max()), 3),
                     margin_B=round(vB - float(a[:, 1].max()), 3),
                     gap_A=round((vA / max(1, n - 3)) - (float(np.median(a[:, 0])) / max(1, n - 3)), 3),
                     gap_B=round((vB / max(1, n - 3)) - (float(np.median(a[:, 1])) / max(1, n - 3)), 3),
                     seconds=round(time.time() - t0, 1), wrong=wrong)
    print("plant L=%d n=%d F=%d  A(value) %.2f vs B(F-consistent) %.2f | wrong max A %.2f B %.2f | margin A %.2f B %.2f"
          % (L, n, nf, vA, vB, rows[tag]["wrong_A_max"], rows[tag]["wrong_B_max"],
             rows[tag]["margin_A"], rows[tag]["margin_B"]), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


def naive_dp(ct, key, QLOG):
    """A slow, independently written DP over (a, b, c) that keeps the whole path - no vectorisation, no fancy indexing.
    Written to answer one question the two fast forms cannot: does lane 503 return a path that attains its own maximum?"""
    ct = np.asarray(ct, dtype=np.int64)
    key = np.asarray(key, dtype=np.int64)
    n, L = len(ct), len(key)
    P = [[(int(ct[j]) - int(key[i])) % N for i in range(L)] for j in range(n)]
    log_single, log_double, log_f = np.log(1 - P_F - P_DROP), np.log(P_DROP), np.log(P_F)
    S = {}
    for a in range(L):
        for b in range(L):
            if (b - a) % L in (0, 1, 2):
                for c in range(L):
                    if (c - b) % L in (0, 1, 2):
                        S[(a, b, c)] = (0.0, [a, b, c])
    for j in range(3, n):
        new = {}
        opts = [(1, log_single)]
        if ct[j] == F_RUNE:
            opts.append((0, log_f))
        opts.append((2, log_double))
        for (a, b, c), (val, path) in S.items():
            for s, lp in opts:
                d = (c + s) % L
                d4 = F_RUNE if s == 0 else P[j][d]
                add = QLOG[P[j - 3][a] * N ** 3 + P[j - 2][b] * N ** 2 + P[j - 1][c] * N + d4] + lp
                nk = (b, c, d)
                cur = new.get(nk)
                if cur is None or val + add > cur[0]:
                    new[nk] = (val + add, path + [d])
        S = new
    best = max(S.items(), key=lambda kv: kv[1][0])
    return best[1][0], best[1][1]


def mode_naive(out):
    rows = out.setdefault("naive", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5332)
    L, n, B = 8, 120, 8
    ct = rng.integers(0, N, size=n).astype(np.int64)
    ct[::37] = F_RUNE
    keys = rng.integers(0, N, size=(B, L)).astype(np.int64)
    for b in range(B):
        tag = "L%d_b%d" % (L, b)
        if tag in rows:
            continue
        nv, nphi = naive_dp(ct, keys[b], QLOG)
        vd, pd, kd = l503.decode_align(ct, keys[b], QLOG)
        rows[tag] = dict(naive=round(float(nv), 6), dense=round(float(vd), 6),
                         delta=round(float(nv - vd), 9),
                         dense_path_attains=round(rescore_dp(ct, keys[b], pd, kd, QLOG), 6))
        print("%-8s naive %12.6f dense %12.6f delta %.1e  dense path %.6f"
              % (tag, nv, vd, nv - vd, rows[tag]["dense_path_attains"]), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


def mode_climbbench(out, L=16, restarts=8):
    """Does running the restarts of a climb through the batched alignment buy throughput?  Same fixture, same budget."""
    rows = out.setdefault("climbbench", {})
    tag = "L%d_r%d" % (L, restarts)
    if tag in rows:
        return 0
    QLOG = pscreen.mixture()
    import lane_409_deletions as l409
    import lane_477_drift_decode as l477
    pt = l477.cleartext(240)
    rng = np.random.default_rng(4980 + L)
    key = rng.integers(0, N, size=L)
    spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4990 + L), interrupters=spots,
                                  drop_rate=0.034), dtype=np.int64)
    t0 = time.time()
    vd, kd = l503.climb_em(ct, L, QLOG, restarts=restarts, seed=5150)
    t_dense = time.time() - t0
    t0 = time.time()
    vb, kb = climb_batch(ct, L, QLOG, restarts=restarts, seed=5150, chunk=min(32, restarts))
    t_batch = time.time() - t0
    rows[tag] = dict(length=L, n=int(len(ct)), restarts=restarts,
                     dense_s=round(t_dense, 1), batch_s=round(t_batch, 1),
                     speedup=round(t_dense / t_batch, 2),
                     dense_score=round(vd, 2), batch_score=round(vb, 2),
                     dense_hit=round(l503.hit_of(kd, key), 3), batch_hit=round(l503.hit_of(kb, key), 3))
    print("L=%d restarts=%d  dense %.0fs (hit %.2f)  batch %.0fs (hit %.2f)  x%.1f"
          % (L, restarts, t_dense, rows[tag]["dense_hit"], t_batch, rows[tag]["batch_hit"],
             rows[tag]["speedup"]), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


def _plant(L):
    """The reach-ladder fixture, built exactly as lane 503's mode_gaps builds it."""
    import lane_409_deletions as l409
    import lane_477_drift_decode as l477
    pt = l477.cleartext(240)
    rng = np.random.default_rng(4980 + L)
    key = rng.integers(0, N, size=L)
    spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4990 + L), interrupters=spots,
                                  drop_rate=0.034), dtype=np.int64)
    return ct, key


def mode_reach_dense(out, L, restarts, seed):
    """The reference: lane 503's own climb_em, at the same budget, on the same plant as `reach`."""
    rows = out.setdefault("reach_dense", {})
    tag = "L%d@%d@%d" % (L, restarts, seed)
    if tag in rows:
        return 0
    QLOG = pscreen.mixture()
    ct, key = _plant(L)
    t0 = time.time()
    val, guess = l503.climb_em(ct, L, QLOG, restarts=restarts, seed=seed)
    rows[tag] = dict(length=L, len=int(len(ct)), score=round(val, 2), restarts=restarts,
                     hit=round(l503.hit_of(guess, key), 3), seconds=round(time.time() - t0, 1))
    print("dense L=%-2d len=%3d score %9.2f hit %.2f  %.0fs for %d restarts"
          % (L, len(ct), val, rows[tag]["hit"], rows[tag]["seconds"], restarts), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


def decode_align_batch_dense(ct, keys, QLOG, p_f=P_F, p_drop=P_DROP):
    """lane 503's decode_align with a leading batch axis: the same table, the same states, the same tie-breaking.

    This is the port the fast search has to use.  The sparse rewrite is exact in value and near-exact in path, but the
    path it returns on a real ciphertext is sometimes a different optimal path (ties), and the key-setting step follows
    the path it is given, so a climb on the sparse alignment is a different search - at 1024 restarts it read 0.19
    where climb_em read 1.00 on the same starts (K-INST-171).  Copying the dense recursion instead removes that class:
    every argmax is over the same axis in the same order, so ties resolve identically by construction."""
    keys = np.asarray(keys, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    B, L = keys.shape
    n = len(ct)
    P = (ct[None, :, None] - keys[:, None, :]) % N
    log_single, log_double, log_f = np.log(1.0 - p_f - p_drop), np.log(p_drop), np.log(p_f)
    grid = np.arange(L)
    steps = (0, 1, 2)
    valid = np.zeros((L, L, L), dtype=bool)
    for a in grid:
        for b in grid:
            if (b - a) % L in steps:
                for c in grid:
                    if (c - b) % L in steps:
                        valid[a, b, c] = True
    S = np.where(valid[None], 0.0, -np.inf)
    args = [None] * n
    for j in range(3, n):
        A_, B_, C_ = P[:, j - 3], P[:, j - 2], P[:, j - 1]
        options = [(1, P[:, j], log_single)]
        if ct[j] == F_RUNE:
            options.append((0, np.zeros((B, L), dtype=np.int64), log_f))
        options.append((2, P[:, j], log_double))
        newS = np.full((B, L, L, L), -np.inf)
        arg_s = np.zeros((3, B, L, L), dtype=np.int16)
        for s, runes, lp in options:
            D_ = runes[:, (grid + s) % L] if s else runes
            idx = (A_[:, :, None, None] * N ** 3 + B_[:, None, :, None] * N ** 2
                   + C_[:, None, None, :] * N + D_[:, None, None, :])
            tot = S + QLOG[idx] + lp
            arg_s[s] = np.argmax(tot, axis=1)
            newS[:, grid[:, None], grid[None, :], ((grid + s) % L)[None, :]] = np.max(tot, axis=1)
        S = newS
        args[j] = arg_s
    flat = S.reshape(B, -1).argmax(axis=1)
    vals = S.reshape(B, -1)[np.arange(B), flat]
    a_arr, b_arr, c_arr = np.unravel_index(flat, (L, L, L))
    a_arr, b_arr, c_arr = a_arr.astype(np.int64), b_arr.astype(np.int64), c_arr.astype(np.int64)
    bidx = np.arange(B)
    phi = np.zeros((B, n), dtype=np.int64)
    phi[:, n - 1], phi[:, n - 2], phi[:, n - 3] = c_arr, b_arr, a_arr
    kind = np.empty((B, n), dtype=object)
    kind[:, :] = None
    for j in range(n - 1, 2, -1):
        c_ = phi[:, j - 1]
        d_ = phi[:, j]
        s_arr = (d_ - c_) % L
        b_ = phi[:, j - 2]
        kind[:, j] = np.array([KIND[int(x)] for x in s_arr], dtype=object)
        phi[:, j - 3] = args[j][s_arr, bidx, b_, c_]
    return vals, phi, kind


def climb_batch_dense(ct, L, QLOG, restarts=8, outers=5, rounds=6, seed=503, chunk=32):
    """climb_em, restarts at a time, through the dense recursion.  Same acceptance rule, same tie-breaking."""
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    done = 0
    while done < restarts:
        B = min(chunk, restarts - done)
        done += B
        keys = rng.integers(0, N, size=(B, L)).astype(np.int64)
        vals, phis, kinds = decode_align_batch_dense(ct, keys, QLOG)
        for _o in range(outers):
            k2 = np.stack([l503.polish(ct, keys[b], QLOG, np.asarray(phis[b]), list(kinds[b]), rounds=rounds)
                           for b in range(B)])
            val2, phi2, kind2 = decode_align_batch_dense(ct, k2, QLOG)
            stuck = (val2 <= vals + 1e-9) & np.all(k2 == keys, axis=1)
            keys, vals, phis, kinds = k2, val2, phi2, kind2
            if bool(stuck.all()):
                break
        b = int(np.argmax(vals))
        if vals[b] > best:
            best, best_key = float(vals[b]), [int(x) for x in keys[b]]
    return best, best_key


def mode_densecheck(out):
    """The batched dense port must return the same value, the same path and the same kind labels as lane 503, key by key."""
    rows = out.setdefault("densecheck", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5333)
    cases = [("plant16", _plant(16)[0], 16, 8),
             ("rand12", rng.integers(0, N, size=200).astype(np.int64), 12, 8)]
    for tag, ct, L, B in cases:
        if tag in rows:
            continue
        keys = rng.integers(0, N, size=(B, L)).astype(np.int64)
        vals, phis, kinds = decode_align_batch_dense(ct, keys, QLOG)
        same_val, same_path, same_kind, rescores = [], [], [], []
        for b in range(B):
            vd, pd, kd = l503.decode_align(ct, keys[b], QLOG)
            same_val.append(round(float(vals[b]) - vd, 12))
            same_path.append(bool(np.array_equal(phis[b], pd)))
            same_kind.append(bool(list(kinds[b]) == list(kd)))
            rescores.append(round(rescore_dp(ct, keys[b], phis[b], list(kinds[b]), QLOG) - float(vals[b]), 9))
        rows[tag] = dict(length=L, batch=B, n=int(len(ct)), value_deltas=same_val,
                         paths_identical=same_path, kinds_identical=same_kind, rescore_deltas=rescores)
        print("%-8s L=%d B=%d  max value delta %.2e  paths %s  kinds %s"
              % (tag, L, B, max(abs(x) for x in same_val), all(same_path), all(same_kind)), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_reach_dense_batch(out, L, restarts, seed):
    """The reach ladder, run through the batched dense port."""
    rows = out.setdefault("reach_dense_batch", {})
    tag = "L%d@%d@seed%d" % (L, restarts, seed)
    if tag in rows:
        return 0
    QLOG = pscreen.mixture()
    ct, key = _plant(L)
    t0 = time.time()
    val, guess = climb_batch_dense(ct, L, QLOG, restarts=restarts, seed=seed, chunk=min(32, restarts))
    rows[tag] = dict(length=L, len=int(len(ct)), score=round(val, 2), restarts=restarts,
                     hit=round(l503.hit_of(guess, key), 3), seconds=round(time.time() - t0, 1))
    print("dense-batch L=%-2d len=%3d score %9.2f hit %.2f  %.0fs for %d restarts"
          % (L, len(ct), val, rows[tag]["hit"], rows[tag]["seconds"], restarts), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


def mode_equiv(out, L=16):
    """Does the batched climb return the same key as climb_em from the same starts?  Same plant, same seeds, same budget.

    The trap this measures around: `polish` tests `phi == v`, which is elementwise only for an array.  Handing it a list
    makes every `pos` empty, the key-setting step a no-op, and the climb pure random sampling - which reads 0.06 to 0.19
    at 1024 restarts on a plant the real climb reads whole (K-INST-171)."""
    rows = out.setdefault("equiv", {})
    QLOG = pscreen.mixture()
    ct, key = _plant(L)
    for restarts in (8, 64, 256):
        tag = "L%d@%d" % (L, restarts)
        if tag in rows:
            continue
        t0 = time.time()
        vd, kd = l503.climb_em(ct, L, QLOG, restarts=restarts, seed=503)
        t_dense = time.time() - t0
        t0 = time.time()
        vb, kb = climb_batch(ct, L, QLOG, restarts=restarts, seed=503)
        t_batch = time.time() - t0
        rows[tag] = dict(length=L, restarts=restarts,
                         dense_score=round(vd, 2), batch_score=round(vb, 2),
                         dense_hit=round(l503.hit_of(kd, key), 3), batch_hit=round(l503.hit_of(kb, key), 3),
                         same_key=bool(np.array_equal(np.asarray(kd), np.asarray(kb))),
                         dense_s=round(t_dense, 1), batch_s=round(t_batch, 1),
                         speedup=round(t_dense / t_batch, 2))
        print("L=%d R=%-3d dense %9.2f hit %.3f %5.1fs | batch %9.2f hit %.3f %5.1fs x%.1f same %s"
              % (L, restarts, vd, rows[tag]["dense_hit"], t_dense, vb, rows[tag]["batch_hit"], t_batch,
                 rows[tag]["speedup"], rows[tag]["same_key"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    out = {}
    if os.path.exists(PATH):
        with open(PATH) as fh:
            out = json.load(fh)
    if mode == "selftest":
        return mode_selftest(out)
    if mode == "bench":
        return mode_bench(out)
    if mode == "batchtest":
        return mode_batchtest(out)
    if mode == "equiv":
        return mode_equiv(out)
    if mode == "densecheck":
        return mode_densecheck(out)
    if mode == "reach_dense_batch":
        return mode_reach_dense_batch(out, int(sys.argv[2]), int(sys.argv[3]),
                                      int(sys.argv[4]) if len(sys.argv) > 4 else 503)
    if mode == "reach_dense":
        return mode_reach_dense(out, int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 533)
    if mode == "climbbench":
        return mode_climbbench(out, int(sys.argv[2]) if len(sys.argv) > 2 else 16,
                               int(sys.argv[3]) if len(sys.argv) > 3 else 8)
    if mode == "naive":
        return mode_naive(out)
    if mode == "fcheck":
        return mode_fcheck(out)
    if mode == "pathcheck":
        return mode_pathcheck(out)
    if mode == "batchbench":
        return mode_batchbench(out)
    if mode == "reach":
        return mode_reach(out, int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 533)
    raise SystemExit("unknown mode %r" % mode)


if __name__ == "__main__":
    raise SystemExit(main())
