"""Lane 514: the repair decoder the fixture says is needed - repair as a hidden transition, not a rule.

Lane 513 settled what a repair is and is not.  At a repair position the encipherer writes p_i + k[j+1], and the pre-repair
rune p_i + k[j] had to equal the previous ciphertext rune, so

    c_i == prev_c - k[j] + k[j+1]

is *necessary* for a repair - and happens at 1/29 of positions by chance, so no deterministic walk can use it.  That is the
definition of a hidden transition: the phase is a state, a repair is a jump of two, and the equality above is evidence
rather than a decision.

This lane writes that decoder.  Options at each position, with the quadgram on the decoded runes exactly as everywhere else:

    turn      key advances one,       prior log(1 - p_repair), allowed always
    repair    key advances two,       prior log(p_repair),     allowed only where c_i == prev_c - k[j] + k[j+1]
    bare F    ciphertext F written as F, key does not turn      (the rule the solved pages confirm, K-INST-129)

The test is lane 513's own fixture: a repair plant with the key known, where every earlier decoder recovered 0.03 to 0.30.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_513_gate_fixture import encode_repair, recover  # noqa: E402

N = 29
F_RUNE = 0
PATH = os.path.join(HERE, "lane_514_repair_hmm.json")


def decode_repair(ct, key, QLOG, p_repair=0.028, p_f=0.018):
    """Viterbi over phases with repair allowed only where the ciphertext and the key make it possible"""
    ct = np.asarray(ct, dtype=np.int64)
    key = np.asarray(key, dtype=np.int64)
    n, L = len(ct), len(key)
    log_turn, log_rep, log_f = np.log(1 - p_repair), np.log(max(p_repair, 1e-9)), np.log(max(p_f, 1e-9))
    grid = np.arange(L)
    S = np.full((L, L, L), -np.inf)
    for a in grid:
        for b in grid:
            if (b - a) % L in (1, 2):
                for c in grid:
                    if (c - b) % L in (1, 2):
                        S[a, b, c] = 0.0
    args = [None] * n
    for i in range(3, n):
        P_i = (ct[i] - key) % N
        A_, B_, C_ = (ct[i - 3] - key) % N, (ct[i - 2] - key) % N, (ct[i - 1] - key) % N
        options = [(1, P_i, log_turn)]
        # repair: possible only where the pre-repair rune would have repeated the previous ciphertext rune
        prev_c = int(ct[i - 1])
        allowed = np.zeros(L, dtype=bool)
        for j in range(L):
            if int(ct[i]) == (prev_c - int(key[j]) + int(key[(j + 1) % L])) % N:
                allowed[j] = True
        if allowed.any():
            options.append((2, P_i, log_rep, allowed))
        if int(ct[i]) == F_RUNE:
            options.append((0, np.zeros(L, dtype=np.int64), log_f))
        newS = np.full((L, L, L), -np.inf)
        arg_s = {}
        for opt in options:
            s, runes, lp = opt[0], opt[1], opt[2]
            mask = opt[3] if len(opt) > 3 else None
            D_ = runes[(grid + s) % L] if s else runes
            idx = (A_[:, None, None] * N ** 3 + B_[None, :, None] * N ** 2 + C_[None, None, :] * N + D_[None, None, :])
            tot = S + QLOG[idx] + lp
            arg = np.argmax(tot, axis=0)
            best = np.max(tot, axis=0)
            if mask is not None:
                # the destination phase (grid + s) must satisfy the repair condition
                dest_ok = mask[(grid + s) % L]
                best = np.where(dest_ok[:, None], best, -np.inf)
            arg_s[s] = arg
            newS[grid[:, None], grid[None, :], ((grid + s) % L)[None, :]] = best
        S = newS
        args[i] = arg_s
    flat = int(np.argmax(S))
    a, b, c = np.unravel_index(flat, (L, L, L))
    phi = [0] * n
    phi[n - 1], phi[n - 2], phi[n - 3] = int(c), int(b), int(a)
    for i in range(n - 1, 2, -1):
        b_, c_, d_ = phi[i - 2], phi[i - 1], phi[i]
        for s, arg in args[i].items():
            if (c_ + s) % L == d_:
                phi[i - 3] = int(arg[b_, c_])
                break
    text = (ct - key[np.asarray(phi)]) % N
    f_positions = [i for i in range(n) if int(ct[i]) == F_RUNE]
    for i in f_positions:
        pass
    return np.asarray(text, dtype=np.int64), float(np.max(S)), phi


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    for L in (6, 8, 13):
        for reps in (0.8, 1.0):
            tag = "%d@%.1f" % (L, reps)
            if tag in rows:
                continue
            pt = np.asarray(l477.cleartext(240), dtype=np.int64)
            key = np.random.default_rng(5130 + L).integers(0, N, size=L)
            ct, rep_positions = encode_repair(pt, key, reps=reps, seed=51 + L)
            t0 = time.time()
            got, sc, phi = decode_repair(ct, key, QLOG)
            rec = recover(got, pt)
            rows[tag] = dict(length=L, reps=reps, repairs=len(rep_positions), recovery=round(rec, 4),
                             score=round(sc, 2), seconds=round(time.time() - t0, 1))
            print("L=%-2d reps %.1f  repairs %2d  recovery %.4f  score %.2f  %.1fs"
                  % (L, reps, len(rep_positions), rec, sc, rows[tag]["seconds"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    best = max((r["recovery"] for r in rows.values()), default=0)
    print("\nbest recovery %.3f - %s" % (best, "the hidden-transition decoder inverts the mechanism"
                                         if best > 0.98 else "the mechanism is still not inverted"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
