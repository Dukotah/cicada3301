"""Lane 492: put the F channel into the walk - a bare ciphertext F stays F and the key does not turn.

Lane 491 read the solved pages' step structure and found something the map's rule does not survive: the
zero-inclusive walk recovers the alignment on 03.jpg and 14.jpg to 0.968 and 0.985, but it never emits an F, and its
zero steps land on ordinary runes (O, I, M, A...), not on the F runes the rig marks as interrupters.  So the model is
explaining the phase shift without explaining the runes that cause it.

That matters because the map's rule (K-COR-76) is that an interrupter is the plaintext F written bare: the rune is
written as F in the ciphertext, and the key does not advance.  A decoder that can express exactly that - at a
ciphertext F, either write F and do not turn the key, or decode it as an ordinary rune and turn - should then give a
complete account of a solved page, F runes included, at a hundred per cent.

So this lane builds it: three options a position, (a) a bare F written as F with no advance at a ciphertext F, (b) an
ordinary rune with a single advance, (c) an ordinary rune with a double advance for a dropped rune, each with its own
prior, maximised over the phase walk by the same exact Viterbi.  The test is the two solved pages against the rig's
plaintext, and the number to beat is the 0.968 and 0.985 the walk without the F channel already reaches.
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

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

N = 29
F_RUNE = 0
PATH = os.path.join(HERE, "lane_492_fbare.json")
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]


def decode_fbare(ct, key, QLOG, p_f=0.035, p_drop=0.034):
    """Viterbi over (bare F, single advance, double advance) with their log priors"""
    key = np.asarray(key, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    n, Lk = len(ct), len(key)
    P = (ct[:, None] - key[None, :]) % N
    log_single = np.log(1.0 - p_f - p_drop)
    log_double = np.log(p_drop)
    log_f = np.log(p_f)
    S = np.full((Lk, Lk, Lk), -np.inf)
    grid = np.arange(Lk)
    steps = (0, 1, 2)
    for a in grid:
        for b in grid:
            if (b - a) % Lk in steps:
                for c in grid:
                    if (c - b) % Lk in steps:
                        S[a, b, c] = 0.0
    args = [None] * n
    for j in range(3, n):
        A_, B_, C_ = P[j - 3], P[j - 2], P[j - 1]
        newS = np.full((Lk, Lk, Lk), -np.inf)
        arg_s = {}
        options = [(1, P[j], log_single)]
        if ct[j] == F_RUNE:
            options.append((0, np.zeros(Lk, dtype=np.int64), log_f))
        options.append((2, P[j], log_double))
        for s, runes, lp in options:
            D_ = runes[(grid + s) % Lk] if s else runes
            idx = (A_[:, None, None] * N ** 3 + B_[None, :, None] * N ** 2
                   + C_[None, None, :] * N + D_[None, None, :])
            tot = S + QLOG[idx] + lp
            arg_s[(s, lp)] = np.argmax(tot, axis=0)
            newS[grid[:, None], grid[None, :], ((grid + s) % Lk)[None, :]] = np.max(tot, axis=0)
        S = newS
        args[j] = arg_s
    flat = int(np.argmax(S))
    a, b, c = np.unravel_index(flat, (Lk, Lk, Lk))
    phi = [None] * n
    phi[n - 1], phi[n - 2], phi[n - 3] = int(c), int(b), int(a)
    kind = [None] * n
    for j in range(n - 1, 2, -1):
        b_, c_, d_ = phi[j - 2], phi[j - 1], phi[j]
        got = False
        for (s, lp), arg in args[j].items():
            if (c_ + s) % Lk != d_:
                continue
            a_ = int(arg[b_, c_])
            if s == 0:
                kind[j] = "F"
                phi[j - 3] = a_
                got = True
                break
            if s == 1:
                kind[j] = "turn"
                phi[j - 3] = a_
                got = True
                break
            if s == 2:
                kind[j] = "double"
                phi[j - 3] = a_
                got = True
                break
    text = []
    for j in range(n):
        if kind[j] == "F" or (j < 3 and ct[j] == F_RUNE and False):
            text.append(F_RUNE)
        else:
            text.append(int((int(ct[j]) - int(key[phi[j]])) % N))
    return np.asarray(text), float(np.max(S)), kind


def overlap(got, true_txt):
    from difflib import SequenceMatcher
    sm = SequenceMatcher(None, got, true_txt, autojunk=False)
    return sum(b.size for b in sm.get_matching_blocks()) / max(1, len(true_txt))


def main():
    QLOG = pscreen.mixture()
    out = []
    for label, keyword in PAGES:
        page = corpus.page_by_label(label)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
        key = [int(x) for x in gp.keyword_to_indices(keyword)]
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
        rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
        true_txt = rig["plaintext"]
        text, sc, kind = decode_fbare(ct, key, QLOG)
        got = "".join(NAMES[int(x)] for x in text)
        f_positions = [j for j in range(len(ct)) if kind[j] == "F"]
        rec = dict(page=label, key=keyword, len=int(len(ct)), score=round(float(sc), 2),
                   overlap=round(overlap(got, true_txt), 4), F_written=len(f_positions),
                   doubles=sum(1 for j in range(len(ct)) if kind[j] == "double"),
                   ciphertext_F=int((ct == F_RUNE).sum()), rig_interrupters=rig["n_interrupters"],
                   head=got[:70], rig_head=true_txt[:70])
        out.append(rec)
        print("%s: score %.2f overlap %.4f | F written %d of %d ciphertext F, doubles %d | rig interrupters %d"
              % (label, sc, rec["overlap"], rec["F_written"], rec["ciphertext_F"], rec["doubles"],
                 rec["rig_interrupters"]), flush=True)
        print("   ours %s" % rec["head"], flush=True)
        print("   rig  %s" % rec["rig_head"], flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
