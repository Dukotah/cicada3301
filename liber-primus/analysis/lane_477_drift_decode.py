"""Lane 477: a decoder that lets the key phase jump, which is what a dropped rune does.

Lane 470 measured the pipeline's real failure: with runes dropped, the climb still returns the six-rune key
but repair.best_repair cannot place it, because its model allows only one global rotation and a dropped rune
moves the key on by one mid-page.  Its reading consequently starts as garbage.

So the stage is rebuilt as an exact dynamic program.  Under the body's own mechanism the key advances once per
written rune and once more for each rune that was dropped, so the phase at ciphertext index j is
phi(j+1) = phi(j) + 1 + e(j) with e(j) in {0, 1, 2}; the plaintext is p(j) = c(j) - key[phi(j)].  Maximising
the quadgram of p over the phase walk is a Viterbi over the last three phases - 29^3 states, three transitions
each, which is exact rather than a beam.

The test is the fixture: a cleartext page, a known key, and deletions placed by this lane (not by the
encipherer's own stream, so the expected text is exactly known), decoded with the true key and with the key
the climb returns, and compared rune for rune with the cleartext minus the dropped positions.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
import repair  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_475_path8_lengths import climb  # noqa: E402

N = 29
L = 6
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_477_drift_decode.json")
RATES = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]


def cleartext(n=240):
    pages = l384.m277.parse_master()
    out = []
    for pi in CLEARTEXT_PAGES:
        out.extend([IDX[c] for c in pages[pi - 1] if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def encipher_with(pt, key, dropped):
    """the body's mechanism with deletions this lane chose, and the exact text they leave behind"""
    ct, kept, kp = [], [], 0
    for i, p in enumerate(pt):
        if i in dropped:
            kp += 1
            continue
        ct.append(int((p + key[kp % len(key)]) % N))
        kept.append(int(p))
        kp += 1
    return np.asarray(ct, dtype=np.int64), np.asarray(kept, dtype=np.int64)


def drift_decode(ct, key, QLOG, drop_prior=0.034):
    """exact Viterbi over phase walks phi(j+1) = phi(j) + 1 + e, e in {0, 1, 2}

    A jump costs its own log prior, log(1-p) for no deletion at this step, log p for one and 2 log p for two,
    because without that cost the walk buys quadgrams by inventing deletions: on a clean page the free walk
    jumped seventy-seven times and lost a quarter of the runes of an otherwise perfect reading.
    """
    key = np.asarray(key, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    n = len(ct)
    Lk = len(key)
    P = (ct[:, None] - key[None, :]) % N            # (n, Lk): plaintext rune if phase j is phi
    S = np.full((Lk, Lk, Lk), -np.inf)
    phis = np.arange(Lk)
    for a in phis:
        for b in phis:
            if (b - a) % Lk not in (1, 2, 3):
                continue
            for c in phis:
                if (c - b) % Lk in (1, 2, 3):
                    S[a, b, c] = 0.0
    args = [None] * n
    grid = np.arange(Lk)
    prior = {0: np.log(1.0 - drop_prior), 1: np.log(drop_prior), 2: 2.0 * np.log(drop_prior)}
    for j in range(3, n):
        A_, B_, C_ = P[j - 3], P[j - 2], P[j - 1]
        newS = np.full((Lk, Lk, Lk), -np.inf)
        arg_e = {}
        for e in range(3):
            D_ = P[j][(grid + 1 + e) % L]
            idx = (A_[:, None, None] * N ** 3 + B_[None, :, None] * N ** 2
                   + C_[None, None, :] * N + D_[None, None, :])
            tot = S + QLOG[idx] + prior[e]
            arg = np.argmax(tot, axis=0)
            best = np.max(tot, axis=0)
            newS[grid[:, None], grid[None, :], ((grid + 1 + e) % Lk)[None, :]] = best
            arg_e[e] = arg
        S = newS
        args[j] = arg_e
    flat = int(np.argmax(S))
    a, b, c = np.unravel_index(flat, (Lk, Lk, Lk))
    phi = [None] * n
    phi[n - 1], phi[n - 2], phi[n - 3] = int(c), int(b), int(a)
    for j in range(n - 1, 2, -1):
        b_, c_, d_ = phi[j - 2], phi[j - 1], phi[j]
        e = (d_ - c_ - 1) % Lk
        phi[j - 3] = int(args[j][e][b_, c_])
    text = np.array([(ct[j] - key[phi[j]]) % N for j in range(n)], dtype=np.int64)
    jumps = sum(1 for j in range(1, n) if (phi[j] - phi[j - 1]) % Lk != 1)
    return text, float(np.max(S)), jumps


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pt = cleartext(240)
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)
    for d in RATES:
        tag = "%.2f" % d
        if tag in rows:
            continue
        rng = np.random.default_rng(4770 + int(1000 * d))
        key = rng.integers(0, N, size=L)
        n_drop = int(round(d * len(pt)))
        dropped = set(int(x) for x in rng.choice(len(pt), size=n_drop, replace=False)) if n_drop else set()
        ct, expected = encipher_with(pt, key, dropped)
        text_true, _, jumps_true = drift_decode(ct, key, QLOG)
        _score, guess = climb(ct, score, L)
        text_climb, _, jumps_climb = drift_decode(ct, guess, QLOG)
        rep = repair.best_repair(ct, [int(x) for x in guess], QLOG)
        exact_true = float(np.mean(text_true == expected))
        exact_climb = float(np.mean(text_climb == expected))
        rep_exact = float(np.mean(np.asarray(rep["runes"], dtype=np.int64) == expected))
        rows[tag] = dict(drop_rate=d, len=int(len(ct)), dropped=n_drop,
                         exact_true=round(exact_true, 3), exact_climb=round(exact_climb, 3),
                         repair_exact=round(rep_exact, 3), jumps=jumps_climb, jumps_true=jumps_true,
                         key_hit=round(float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L))), 3),
                         text=l384.translit(text_climb), repaired=rep["text"])
        print("%.2f len=%3d dropped %2d | true key %.3f | climb key %.3f | repair %.3f | jumps %d/%d | hit %.2f"
              % (d, len(ct), n_drop, exact_true, exact_climb, rep_exact, jumps_climb, jumps_true,
                 rows[tag]["key_hit"]), flush=True)
        print("     %s" % rows[tag]["text"][:100], flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
