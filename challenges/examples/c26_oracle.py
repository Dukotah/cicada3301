"""C26 reference: the ORACLE (ceiling). Used only by the checker's self-test and calibration; it is NOT a
find_depth submission, because it is handed what no submission gets: every plant's true alignment walk.

For each plant (on a reuse-free book: each decoy geometry, same generator, no key copied) it is told the aligned
cipher pairs (t, s) (the key positions both sides used) and scores them with the English difference LLR

    S = sum over pairs of llr[(C[t] - C[s]) mod 29],   llr[delta] = log(29 * P_E(p1 - p2 = delta))

standardised under the null (C[t], C[s] independent and uniform, which is what a fresh random key gives):
z = (S - n mu0) / (sqrt(n) sd0). It claims the exact truth when z > Z_SINGLE (frozen, single test: at most 3
decoys per reuse-free book, so false-win <= 3 * 0.0099). No search, no boundary uncertainty: it is the ceiling
for detection with this statistic. Z_SEARCH is the same statistic's bar if the walk were known but the location
had to be searched over all ~8.4e7 offset pairs (Bonferroni, exact tail in calibrate.py): the "perfect walk
tracker" row of the calibration table.
"""
import numpy as np

Z_SINGLE = 2.33
_LLR = None


def llr_table():
    global _LLR
    if _LLR is None:
        import _heavy as H
        s = np.asarray(H.english_stream(), dtype=np.int64)
        p = np.bincount(s, minlength=29) / len(s)
        D = np.array([sum(p[a] * p[(a - d) % 29] for a in range(29)) for d in range(29)])
        _LLR = np.log(D * 29)
    return _LLR


def z_of(C, pairs):
    L = llr_table()
    if not pairs:
        return 0.0, 0
    C = np.asarray(C, dtype=np.int64)
    t = np.array([p[0] for p in pairs])
    s = np.array([p[1] for p in pairs])
    S = L[(C[t] - C[s]) % 29].sum()
    n = len(pairs)
    return float((S - n * L.mean()) / (np.sqrt(n) * L.std())), n


def claims(C, plants, z_thr=None):
    z_thr = Z_SINGLE if z_thr is None else z_thr
    out = []
    for p in plants:
        z, _ = z_of(C, p["pairs"])
        if z > z_thr:
            out.append({"i": p["i"], "j": p["j"], "len": p["i_end"] - p["i"], "len_j": p["j_end"] - p["j"],
                        "score": z})
    return out
