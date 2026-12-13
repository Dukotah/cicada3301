"""Lane 519b: put the last three repair decisions in the state, so the quadgram can choose the path.

Lane 519's stream decoder was cheap and wrong (K-INST-145): its state held the repair count but not the three decoded runes
the quadgram needs, so the path was chosen by priors and only re-scored afterwards.  The fix named there is exact and
small - carry the last three decisions - and at position i the stream index is i + r, where r is the number of repairs
before i, so the whole quadgram is recoverable from (r, d_{i-1}, d_{i-2}, d_{i-3}).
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
from lane_519_stream_repair import encode_stream, stream_from_seed  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_519b_stream.json")


def decode_stream2(ct, stream, QLOG, p_repair=0.028, max_repairs=None, return_kinds=False):
    ct = np.asarray(ct, dtype=np.int64)
    n = len(ct)
    if max_repairs is None:
        max_repairs = max(8, int(0.09 * n))
    R = max_repairs
    log_turn, log_rep = np.log(1.0 - p_repair), np.log(max(p_repair, 1e-9))
    S = np.full((R + 1, 8), -np.inf)
    S[0, 0] = 0.0
    pred = -np.ones((n + 1, R + 1, 8), dtype=np.int32)

    def rune(k, before, own):
        """rune at position k: stream index = k + (repairs up to and including k) = k + before + own"""
        j = k + before + own
        if k < 0 or before < 0 or j < 0 or j >= len(stream):
            return None
        return int((int(ct[k]) - int(stream[j])) % N)

    for i in range(n):
        newS = np.full((R + 1, 8), -np.inf)
        prev_c = int(ct[i - 1]) if i else None
        for r in range(R + 1):
            for code in range(8):
                cur = S[r, code]
                if not np.isfinite(cur):
                    continue
                d1, d2, d3 = (code >> 2) & 1, (code >> 1) & 1, code & 1
                for d in (0, 1):
                    r2 = r + d
                    if r2 > R:
                        continue
                    if d:
                        if prev_c is None or i + r + 1 >= len(stream):
                            continue
                        if int(ct[i]) != (prev_c - int(stream[i + r]) + int(stream[i + r + 1])) % N:
                            continue
                    val = cur + (log_rep if d else log_turn)
                    if i >= 3:
                        # a repaired position uses the ADVANCED stream rune, so its own decision belongs in its index;
                        # leaving it out mis-decoded exactly the repair positions (lane 519d: wrong == repair list).
                        t = (rune(i, r, d), rune(i - 1, r - d1, d1), rune(i - 2, r - d1 - d2, d2),
                             rune(i - 3, r - d1 - d2 - d3, d3))
                        if None in t:
                            continue
                        q0, q1, q2, q3 = t
                        # pscreen builds its index with the OLDEST rune in the N**3 slot (seq[:-3]*N**3 + ... + seq[3:]),
                        # so the quadgram must be read that way round; the reverse ordering scores the text backwards
                        # (measured: cleartext mean -13.0051 vs -11.2191, lane 519c) and was what kept recovery at 0.85-0.98.
                        val += QLOG[q3 * N ** 3 + q2 * N ** 2 + q1 * N + q0]
                    code2 = ((d << 2) | (d1 << 1) | d2) & 7
                    if val > newS[r2, code2]:
                        newS[r2, code2] = val
                        pred[i + 1, r2, code2] = (d << 27) | (r << 3) | code  # r in 24 bits: 8 bits overflowed at R > 255
        S = newS

    flat = int(np.argmax(S))
    r, code = np.unravel_index(flat, (R + 1, 8))
    kinds = [0] * n
    rr, cc = int(r), int(code)
    for i in range(n, 0, -1):
        p = int(pred[i, rr, cc])
        if p < 0:
            break
        d = (p >> 27) & 1
        rr2, cc2 = (p >> 3) & 0xFFFFFF, p & 7
        kinds[i - 1] = d
        rr, cc = rr2, cc2
    text = np.zeros(n, dtype=np.int64)
    j = 0
    for i in range(n):
        text[i] = (int(ct[i]) - int(stream[i + j + kinds[i]])) % N
        j += kinds[i]
    if return_kinds:
        return text, float(np.max(S)), sum(kinds), kinds
    return text, float(np.max(S)), sum(kinds)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    pt = np.asarray(l477.cleartext(240), dtype=np.int64)
    for seed in (0, 3301):
        for reps in (0.8, 1.0):
            tag = "%d@%.1f" % (seed, reps)
            if tag in out:
                continue
            stream = stream_from_seed(seed, len(pt) + 40)
            ct, repairs = encode_stream(pt, stream, reps=reps, seed=7 + seed)
            text, sc, r = decode_stream2(ct, stream, QLOG)
            rec = float(np.mean(text == pt))
            out[tag] = dict(seed=seed, reps=reps, repairs=len(repairs), found=int(r), recovery=round(rec, 4),
                            score=round(sc, 1))
            print("seed %5d reps %.1f  repairs %2d found %2d  recovery %.4f  score %.1f"
                  % (seed, reps, len(repairs), r, rec, sc), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    best = max(v["recovery"] for v in out.values())
    print("\nbest recovery %.4f - %s" % (best, "the stream decoder is now exact" if best > 0.999 else "still not exact"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
