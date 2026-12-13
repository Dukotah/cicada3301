"""Lane 495: pin the bare-F rule exactly - does the key turn at a written F, or stand still?

K-INST-105 showed the F-aware walk accounts for the solved pages to 0.9951 and 0.9970 with the rule the map states:
a bare F is written and the key does not advance.  But the same walk can express the rival rule just as cheaply -
write the F and advance the key - and the two differ on every rune after the first bare F, so the solved pages can
say which one the book uses.  A third possibility is that a bare F both writes and advances, i.e. that the plaintext
F is simply enciphered like anything else and the F we see is coincidence; that is the no-channel model, which lane
491 already showed reads worse.

So: three rules on both solved pages, same prior, same walk otherwise, and the overlap with the rig's plaintext plus
the local readings around each bare F.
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
PATH = os.path.join(HERE, "lane_495_frule.json")
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]


def decode_rule(ct, key, QLOG, f_advance, p_f=0.035, p_drop=0.034):
    """Viterbi where a ciphertext F may be written bare, with or without a key step, plus ordinary and double steps"""
    key = np.asarray(key, dtype=np.int64)
    ct = np.asarray(ct, dtype=np.int64)
    n, Lk = len(ct), len(key)
    P = (ct[:, None] - key[None, :]) % N
    log_single = np.log(1.0 - p_f - p_drop)
    log_double = np.log(p_drop)
    log_f = np.log(p_f)
    grid = np.arange(Lk)
    S = np.full((Lk, Lk, Lk), -np.inf)
    steps = (0, 1, 2)
    for a in grid:
        for b in grid:
            if (b - a) % Lk in steps:
                for c in grid:
                    if (c - b) % Lk in steps:
                        S[a, b, c] = 0.0
    args = [None] * n
    f_step = 1 if f_advance else 0
    for j in range(3, n):
        A_, B_, C_ = P[j - 3], P[j - 2], P[j - 1]
        newS = np.full((Lk, Lk, Lk), -np.inf)
        arg_s = {}
        opts = [("turn", 1, P[j], log_single), ("double", 2, P[j], log_double)]
        if ct[j] == F_RUNE:
            opts.append(("F", f_step, np.zeros(Lk, dtype=np.int64), log_f))
        for name, s, runes, lp in opts:
            D_ = runes[(grid + s) % Lk] if runes.ndim and len(runes) == Lk and s else (
                runes if name == "F" else runes[(grid + s) % Lk])
            if name == "F":
                D_ = np.zeros(Lk, dtype=np.int64)
            idx = (A_[:, None, None] * N ** 3 + B_[None, :, None] * N ** 2
                   + C_[None, None, :] * N + D_[None, None, :])
            tot = S + QLOG[idx] + lp
            arg_s[name] = (s, np.argmax(tot, axis=0))
            newS[grid[:, None], grid[None, :], ((grid + s) % Lk)[None, :]] = np.max(tot, axis=0)
        S = newS
        args[j] = arg_s
    flat = int(np.argmax(S))
    a, b, c = np.unravel_index(flat, (Lk, Lk, Lk))
    phi = [None] * n
    phi[n - 1], phi[n - 2], phi[n - 3] = int(c), int(b), int(a)
    kind = ["turn"] * n
    for j in range(n - 1, 2, -1):
        b_, c_, d_ = phi[j - 2], phi[j - 1], phi[j]
        for name, (s, arg) in args[j].items():
            if (c_ + s) % Lk == d_:
                kind[j] = name
                phi[j - 3] = int(arg[b_, c_])
                break
    text = [F_RUNE if kind[j] == "F" else int((int(ct[j]) - int(key[phi[j]])) % N) for j in range(n)]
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
        true_txt = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)["plaintext"]
        rec = {"page": label, "key": keyword, "len": int(len(ct)), "rules": {}}
        for name, adv in (("bare, no step", False), ("bare, with step", True)):
            text, sc, kind = decode_rule(ct, key, QLOG, adv)
            got = "".join(NAMES[int(x)] for x in text)
            rec["rules"][name] = dict(score=round(float(sc), 2), overlap=round(overlap(got, true_txt), 4),
                                      F_written=sum(1 for k in kind if k == "F"),
                                      doubles=sum(1 for k in kind if k == "double"), head=got[:70])
            print("%s %-16s score %.2f overlap %.4f F %d doubles %d"
                  % (label, name, sc, rec["rules"][name]["overlap"], rec["rules"][name]["F_written"],
                     rec["rules"][name]["doubles"]), flush=True)
            print("   %s" % got[:70], flush=True)
        print("   rig %s" % true_txt[:70], flush=True)
        out.append(rec)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
