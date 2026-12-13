"""Lane 482: forward steps or backward steps - which channel do the solved pages actually carry?

Lane 481 handed the drift decoder the two real solved pages and their real keys.  It read them - 0.956 and 0.976
of the rig's plaintext against 0.191 and 0.175 for a wrong key - but it did so with twenty-eight and ten forward
phase steps, where the rig's interrupter model finds seven and two no-advance positions.  Those are different
channels: an interrupter is a position where the key does *not* advance, a dropped rune is one where it advances
without being written.

With a cyclic key the two are not distinguishable from a count, because a shift of -1 is a shift of L-1, so a
forward-only model can mimic a no-advance step by accumulating compensating steps.  What distinguishes them is
allowing the step to be zero: if the pages really carry interrupters, a model with steps {0, 1, 2} should explain
them with a handful of zeros and no need for forward extras, and read at least as well; if they carry deletions,
the forward model should stay the better one.

So the dynamic program here is run with both step sets on both solved pages and on a fixture whose deletions are
known, and the step counts are recorded item by item.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES, translit_to_idx  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

PATH = os.path.join(HERE, "lane_482_zero_step.json")
N = 29
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]
STEPSETS = {"forward": (1, 2, 3), "zero": (0, 1, 2)}


def drift_steps(ct, key, QLOG, steps, p=0.05):
    """Viterbi over phase walks whose step is one of `steps`, each carrying a log prior from the same p"""
    key = np.asarray(key, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    n, Lk = len(ct), len(key)
    P = (ct[:, None] - key[None, :]) % N
    logp = {s: (np.log(1.0 - p) if s == 1 else np.log(p)) for s in steps}
    S = np.full((Lk, Lk, Lk), -np.inf)
    grid = np.arange(Lk)
    for a in grid:
        for b in grid:
            if (b - a) % Lk not in steps:
                continue
            for c in grid:
                if (c - b) % Lk in steps:
                    S[a, b, c] = 0.0
    args = [None] * n
    for j in range(3, n):
        A_, B_, C_ = P[j - 3], P[j - 2], P[j - 1]
        newS = np.full((Lk, Lk, Lk), -np.inf)
        arg_s = {}
        for s in steps:
            D_ = P[j][(grid + s) % Lk]
            idx = (A_[:, None, None] * N ** 3 + B_[None, :, None] * N ** 2
                   + C_[None, None, :] * N + D_[None, None, :])
            tot = S + QLOG[idx] + logp[s]
            arg_s[s] = np.argmax(tot, axis=0)
            best = np.max(tot, axis=0)
            newS[grid[:, None], grid[None, :], ((grid + s) % Lk)[None, :]] = best
        S = newS
        args[j] = arg_s
    flat = int(np.argmax(S))
    a, b, c = np.unravel_index(flat, (Lk, Lk, Lk))
    phi = [None] * n
    phi[n - 1], phi[n - 2], phi[n - 3] = int(c), int(b), int(a)
    for j in range(n - 1, 2, -1):
        b_, c_, d_ = phi[j - 2], phi[j - 1], phi[j]
        for s in steps:
            if (c_ + s) % Lk == d_:
                phi[j - 3] = int(args[j][s][b_, c_])
                break
    text = np.array([(ct[j] - key[phi[j]]) % N for j in range(n)], dtype=np.int64)
    counts = {}
    for j in range(1, n):
        s = (phi[j] - phi[j - 1]) % Lk
        counts[int(s)] = counts.get(int(s), 0) + 1
    return text, float(np.max(S)), counts


def overlap_of(got, true_txt):
    from difflib import SequenceMatcher
    sm = SequenceMatcher(None, got, true_txt, autojunk=False)
    return sum(b.size for b in sm.get_matching_blocks()) / max(1, len(true_txt))


def main():
    QLOG = pscreen.mixture()
    out = {"pages": {}, "fixture": {}}
    for label, keyword in PAGES:
        page = corpus.page_by_label(label)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
        key = [int(x) for x in gp.keyword_to_indices(keyword)]
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
        true_txt = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)["plaintext"]
        row = {"key": keyword, "len": int(len(ct))}
        for name, steps in STEPSETS.items():
            text, sc, counts = drift_steps(ct, key, QLOG, steps, p=0.05)
            got = "".join(NAMES[int(x)] for x in text)
            row[name] = dict(score=round(float(sc), 2), steps=counts, overlap=round(overlap_of(got, true_txt), 3),
                             head=got[:70])
            print("%s %-7s score %9.2f steps %s overlap %.3f | %s"
                  % (label, name, sc, counts, row[name]["overlap"], got[:60]), flush=True)
        out["pages"][label] = row
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    # the fixture, where the true channel is deletions of known count
    import lane_477_drift_decode as l477
    pt = l477.cleartext(240)
    rng = np.random.default_rng(4820)
    key = rng.integers(0, N, size=6)
    dropped = set(int(x) for x in rng.choice(len(pt), size=int(0.05 * len(pt)), replace=False))
    ct, expected = l477.encipher_with(pt, key, dropped)
    for name, steps in STEPSETS.items():
        text, sc, counts = drift_steps(ct, [int(x) for x in key], QLOG, steps, p=0.05)
        exact = float(np.mean(text == expected))
        out["fixture"][name] = dict(score=round(float(sc), 2), steps=counts, exact=round(exact, 3),
                                    planted_drops=len(dropped))
        print("fixture %-7s score %9.2f steps %s exact %.3f of %d planted drops"
              % (name, sc, counts, exact, len(dropped)), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
