"""Lane 491: what the solved pages' phase steps actually are, position by position.

K-INST-96 found the solved pages read better when the walk may take a no-advance step, which is the interrupter
channel the map already believes in (K-COR-76: an interrupter is the plaintext F written bare).  That belief has
never been checked position by position against a model that can choose its own steps: it is easy to say an
interrupter sits where the F is, harder to show that every step the exact decoder takes lands on one.

So the two solved pages are decoded with the zero-inclusive walk and their step profile is read against the rig's
own plaintext: how many zeros there are, how many of them fall where the plaintext rune is F, how many F positions
get a zero, and what sits at the double steps.  If the zeros are the F positions, the mechanism is confirmed on
real pages and the same test becomes available for the unsolved ones; if they are elsewhere, the channel is real
but the reading of it in the map is wrong.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402
from lane_482_zero_step import drift_steps  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_491_skip_structure.json")
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]
STEPS = (0, 1, 2)


def path_of(ct, key, QLOG, p):
    """the chosen step at every position, and the decoded runes"""
    key = np.asarray(key, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    Lk, n = len(key), len(ct)
    P = (ct[:, None] - key[None, :]) % N
    logp = {s: (np.log(1.0 - p) if s == 1 else np.log(p)) for s in STEPS}
    S = np.full((Lk, Lk, Lk), -np.inf)
    grid = np.arange(Lk)
    for a in grid:
        for b in grid:
            if (b - a) % Lk in STEPS:
                for c in grid:
                    if (c - b) % Lk in STEPS:
                        S[a, b, c] = 0.0
    args = [None] * n
    for j in range(3, n):
        A_, B_, C_ = P[j - 3], P[j - 2], P[j - 1]
        newS = np.full((Lk, Lk, Lk), -np.inf)
        arg_s = {}
        for s in STEPS:
            D_ = P[j][(grid + s) % Lk]
            idx = (A_[:, None, None] * N ** 3 + B_[None, :, None] * N ** 2
                   + C_[None, None, :] * N + D_[None, None, :])
            tot = S + QLOG[idx] + logp[s]
            arg_s[s] = np.argmax(tot, axis=0)
            newS[grid[:, None], grid[None, :], ((grid + s) % Lk)[None, :]] = np.max(tot, axis=0)
        S = newS
        args[j] = arg_s
    flat = int(np.argmax(S))
    a, b, c = np.unravel_index(flat, (Lk, Lk, Lk))
    phi = [None] * n
    phi[n - 1], phi[n - 2], phi[n - 3] = int(c), int(b), int(a)
    for j in range(n - 1, 2, -1):
        b_, c_, d_ = phi[j - 2], phi[j - 1], phi[j]
        for s in STEPS:
            if (c_ + s) % Lk == d_:
                phi[j - 3] = int(args[j][s][b_, c_])
                break
    steps = [None] + [(phi[j] - phi[j - 1]) % Lk for j in range(1, n)]
    text = [(int(ct[j]) - int(key[phi[j]])) % N for j in range(n)]
    return steps, text


def run_one(label, keyword, QLOG):
    page = corpus.page_by_label(label)
    runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
    ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
    key = [int(x) for x in gp.keyword_to_indices(keyword)]
    stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
    rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
    steps, text = path_of(ct, key, QLOG, 0.05)
    F = 0
    zeros = [j for j in range(1, len(ct)) if steps[j] == 0]
    twos = [j for j in range(1, len(ct)) if steps[j] == 2]
    out = dict(page=label, key=keyword, len=int(len(ct)), rig_interrupters=rig["n_interrupters"],
               zeros=len(zeros), twos=len(twos),
               zeros_at_F=sum(1 for j in zeros if text[j] == F),
               F_positions=sum(1 for j in range(1, len(ct)) if text[j] == F),
               zeros_on_F=round(sum(1 for j in zeros if text[j] == F) / max(1, len(zeros)), 3),
               F_with_zero=round(sum(1 for j in zeros if text[j] == F) / max(1, sum(1 for j in range(1, len(ct))
                                                                                  if text[j] == F)), 3),
               step_rune_hist={str(s): {NAMES[r]: int(v) for r, v in
                                        zip(*np.unique([text[j] for j in range(1, len(ct)) if steps[j] == s],
                                                       return_counts=True))} if s != 1 else {}
                               for s in STEPS},
               rig_head=rig["plaintext"][:60], model_head="".join(NAMES[r] for r in text[:60]))
    print("%s: zeros %d (%.0f%% on F), twos %d, F positions %d, rig interrupters %d"
          % (label, out["zeros"], 100 * out["zeros_on_F"], out["twos"], out["F_positions"], out["rig_interrupters"]))
    print("   rig  %s" % out["rig_head"])
    print("   ours %s" % out["model_head"])
    print("   runes at zero steps: %s" % out["step_rune_hist"]["0"])
    print("   runes at double steps: %s" % out["step_rune_hist"]["2"])
    return out


def main():
    QLOG = pscreen.mixture()
    res = [run_one(label, kw, QLOG) for label, kw in PAGES]
    with open(PATH, "w") as fh:
        json.dump(res, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
