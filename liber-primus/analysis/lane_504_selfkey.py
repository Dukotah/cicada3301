"""Lane 504: the families that need no key search at all, re-read with the model that can see the mechanism.

K-EX-02 excluded simple substitution, Vigenere of all periods, autokey and chain addition, and K-EX-19 then admitted
the hole: under the skip-on-repeat mechanism a statistic computed on pointwise alignment loses its power, so those
exclusions were evidence about a statistic, not about the book.  K-OPEN-18 asks for the re-scan with a decoder.

The periodic key needed a search, and the search is what bound the map at every length.  These families do not:

    c_i = p_i + c_{i-k}   ->  p_i = c_i - c_{i-k}          deterministic, no free parameter at all
    c_i = p_i + p_{i-k}   ->  p_i = c_i - p_{i-k}          deterministic once the first k runes are fixed: 29^k seeds

so there is no power loss and no length bound - a null here is a null about the book.  Covered: ciphertext lags one to
eight, plaintext lags one and two, both signs, and both readings of the interrupter (a bare F written as F and skipped
by the chain, or threaded through it as an ordinary rune).  Scored by the same quadgram mixture the map's sharpest
instrument uses, per window, against three shuffles of the block read the same way.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402

N = 29
F_RUNE = 0
PATH = os.path.join(HERE, "lane_504_selfkey.json")
IDX = l384.IDX


def score_seq(seq, QLOG):
    a = np.asarray(seq, dtype=np.int64)
    if len(a) < 8:
        return -1e18
    idx = a[3:] * N ** 3 + a[2:-1] * N ** 2 + a[1:-2] * N + a[:-3]
    return float(QLOG[idx].mean())


def dec_cipher_lag(ct, k, sign=1, skip_f=True, seed=0):
    """p_i = sign * (c_i - c_{i-k}), the chain running over emitted ciphertext runes (bare F's optionally skipped)."""
    n = len(ct)
    out = np.zeros(n, dtype=np.int64)
    for i in range(n):
        if skip_f and ct[i] == F_RUNE:
            out[i] = F_RUNE
            continue
        j = i - k
        while j >= 0 and skip_f and ct[j] == F_RUNE:
            j -= 1
        out[i] = F_RUNE if j < 0 else int((sign * (int(ct[i]) - int(ct[j]))) % N)
    return out


def dec_plain_lag(ct, lag, sign=1, skip_f=True, QLOG=None):
    """p_i = sign * (c_i - p_{i-lag}); the only freedom is the first `lag` runes, so try all 29**lag of them."""
    n = len(ct)
    keep = [i for i in range(n) if not (skip_f and ct[i] == F_RUNE)]
    best, best_seq = -1e18, None
    for seed in range(N ** lag):
        init = []
        x = seed
        for _ in range(lag):
            init.append(x % N)
            x //= N
        vals = list(init)
        for pos, i in enumerate(keep):
            if pos < lag:
                continue
            vals.append(int((sign * (int(ct[i]) - vals[pos - lag])) % N))
        seq = np.zeros(n, dtype=np.int64)
        for pos, i in enumerate(keep):
            seq[i] = vals[pos]
        if skip_f and (ct == F_RUNE).any():
            seq[ct == F_RUNE] = F_RUNE
        s = score_seq(seq, QLOG)
        if s > best:
            best, best_seq = s, seq
    return best_seq, best


def hypotheses(ct, QLOG):
    res = {}
    for k in range(1, 9):
        for sign in (1, -1):
            for skip_f in (True, False):
                res["C_lag%d_s%+d_skip%d" % (k, sign, skip_f)] = score_seq(
                    dec_cipher_lag(ct, k, sign, skip_f), QLOG)
    for lag in (1, 2):
        for sign in (1, -1):
            for skip_f in (True, False):
                res["P_lag%d_s%+d_skip%d" % (lag, sign, skip_f)] = dec_plain_lag(
                    ct, lag, sign, skip_f, QLOG)[1]
    return res


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    blocks = out.setdefault("blocks", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(504)
    for page in [p for p in l417.unsolved() if str(p) not in blocks]:
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 60:
            continue
        real = hypotheses(ct, QLOG)
        null = {}
        for _ in range(3):
            sh = ct.copy()
            rng.shuffle(sh)
            for name, val in hypotheses(sh, QLOG).items():
                null[name] = max(null.get(name, -1e18), val)
        blocks[str(page)] = dict(len=int(len(ct)), real={k: round(v, 4) for k, v in real.items()},
                                 null_max={k: round(v, 4) for k, v in null.items()})
        best_name = max(real, key=real.get)
        print("page %2d len=%3d best %-20s %8.4f  null %8.4f  excess %+7.4f"
              % (page, len(ct), best_name, real[best_name], null[best_name],
                 real[best_name] - null[best_name]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    rows = []
    for page, rec in blocks.items():
        for name, val in rec["real"].items():
            rows.append((val - rec["null_max"][name], val, name, int(page)))
    rows.sort(reverse=True)
    print("\ntop excesses over the block's own shuffle (%d blocks, %d hypotheses each):"
          % (len(blocks), len(rows) // max(1, len(blocks))))
    for ex, val, name, page in rows[:12]:
        print("  page %2d  %-20s %.4f  excess %+7.4f" % (page, name, val, ex))
    return 0


if __name__ == "__main__":
    sys.exit(main())
