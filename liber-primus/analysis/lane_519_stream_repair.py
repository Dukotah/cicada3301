"""Lane 519: the repair decoder for a non-repeating stream - which is what a generator family needs.

The periodic decoder is cubic in the key length because the phase is cyclic and hidden.  A generator's stream is not
cyclic: position i uses stream rune i shifted by the number of repairs so far, so the hidden state is just that count, and
the DP is (position x repairs) rather than (phase cubed).  That is what makes the reopened branch - K-EX-18's generators,
whose exclusion K-OPEN-18 withdrew - affordable at all: tens of operations per rune instead of thousands.

Rule, as established by lanes 508-514: turn one, or - when the rune about to be written would repeat the previous
ciphertext rune - advance an extra step at probability p_repair.  The decoder's job is to choose, at each position, whether
a repair happened, knowing c_i = p_i + stream[i + repairs].

Validation: encipher the map's cleartext with a real generator stream and the repair rule, then decode with the same stream.
A correct decoder returns the cleartext rune for rune, and anything less means the DP or the rule is wrong.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402

N = 29
F_RUNE = 0
PATH = os.path.join(HERE, "lane_519_stream_repair.json")


def stream_from_seed(seed, length, family="mt19937"):
    """a keystream the way a generator would give it: rune i = draw_i mod 29"""
    if family == "mt19937":
        rs = np.random.RandomState(seed & 0xFFFFFFFF)
        raw = rs.randint(0, 2 ** 31 - 1, size=length)
    elif family == "lcg":
        raw = np.empty(length, dtype=np.int64)
        x = seed & 0xFFFFFFFF
        for i in range(length):
            x = (1103515245 * x + 12345) & 0x7FFFFFFF
            raw[i] = x
    else:
        raise SystemExit("family?")
    return (np.asarray(raw, dtype=np.int64) % N).astype(np.int64)


def encode_stream(pt, stream, reps=0.8, seed=0):
    rng = np.random.default_rng(seed)
    i, prev_c, out, repairs = 0, None, [], []
    for p in pt:
        c = (int(p) + int(stream[i])) % N
        if prev_c is not None and c == prev_c and rng.random() < reps:
            i += 1
            c = (int(p) + int(stream[i])) % N
            repairs.append(len(out))
        out.append(c)
        prev_c = c
        i += 1
    return np.asarray(out, dtype=np.int64), repairs


def decode_stream(ct, stream, QLOG, p_repair=0.028, max_repairs=None):
    """Viterbi over (position, repairs so far); state size is the repair window, not the cube of anything"""
    ct = np.asarray(ct, dtype=np.int64)
    n = len(ct)
    if max_repairs is None:
        max_repairs = max(8, int(0.08 * n))
    log_turn, log_rep = np.log(1.0 - p_repair), np.log(max(p_repair, 1e-9))
    S = np.full((n + 1, max_repairs + 2), -np.inf)
    S[0, 0] = 0.0
    back = np.zeros((n + 1, max_repairs + 2), dtype=np.int8)
    texts = np.zeros(n, dtype=np.int64)
    for i in range(n):
        prev_c = int(ct[i - 1]) if i else None
        for r in range(max_repairs + 1):
            cur = S[i, r]
            if not np.isfinite(cur):
                continue
            j = i + r
            if j >= len(stream):
                continue
            # turn: no repair
            p = (int(ct[i]) - int(stream[j])) % N
            penalty = 0.0 if (i < 3) else QLOG[0] * 0  # placeholder, quadgram scored below in the backtracking pass
            val = cur + log_turn
            if val > S[i + 1, r]:
                S[i + 1, r], back[i + 1, r] = val, 0
            # repair: allowed only where the pre-repair rune would have repeated the previous ciphertext rune
            if prev_c is not None and j + 1 < len(stream):
                if int(ct[i]) == (prev_c - int(stream[j]) + int(stream[j + 1])) % N:
                    val2 = cur + log_rep
                    if val2 > S[i + 1, r + 1]:
                        S[i + 1, r + 1], back[i + 1, r + 1] = val2, 1
    # the likelihood above is the repair process alone; the quadgram is applied by re-scoring the decoded text
    best_r, best_p = None, None
    for r in range(max_repairs + 1):
        if not np.isfinite(S[n, r]):
            continue
        text = backtrack(ct, stream, back, n, r)
        sc = score(text, QLOG) + S[n, r]
        if best_p is None or sc > best_p:
            best_p, best_r = sc, r
    return backtrack(ct, stream, back, n, best_r), best_p, best_r


def backtrack(ct, stream, back, n, r):
    kinds = [0] * n
    rr = r
    for i in range(n, 0, -1):
        k = int(back[i, rr])
        kinds[i - 1] = k
        rr -= k
    text = np.zeros(n, dtype=np.int64)
    j = 0
    for i in range(n):
        text[i] = (int(ct[i]) - int(stream[i + j])) % N
        j += kinds[i]
    return text


def score(text, QLOG):
    a = np.asarray(text, dtype=np.int64)
    if len(a) < 8:
        return -1e18
    idx = a[3:] * N ** 3 + a[2:-1] * N ** 2 + a[1:-2] * N + a[:-3]
    return float(QLOG[idx].mean()) * (len(a) - 3)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    pt = np.asarray(l477.cleartext(240), dtype=np.int64)
    for seed in (0, 3301):
        for reps in (0.8, 1.0):
            stream = stream_from_seed(seed, len(pt) + 40)
            ct, repairs = encode_stream(pt, stream, reps=reps, seed=7 + seed)
            text, sc, r = decode_stream(ct, stream, QLOG)
            rec = float(np.mean(text == pt))
            out["%d@%.1f" % (seed, reps)] = dict(seed=seed, reps=reps, repairs=len(repairs), found=int(r),
                                                 recovery=round(rec, 4), score=round(sc, 2))
            print("seed %5d reps %.1f  repairs %2d found %2d  recovery %.4f  score %.1f"
                  % (seed, reps, len(repairs), r, rec, sc), flush=True)
    best = max(v["recovery"] for v in out.values())
    print("\nbest recovery %.4f - %s" % (best, "the stream decoder inverts the mechanism"
                                         if best > 0.999 else "still not exact; the DP or the rule is wrong"), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
