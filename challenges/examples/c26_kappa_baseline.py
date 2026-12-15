"""C26 reference: the WEAK BASELINE, a plain per-lag coincidence (kappa) scan.

For every lag d (j = i + d) it walks the diagonal and keeps the maximum-scoring segment (Kadane / local
alignment WITHOUT slides), scoring a coincidence C[t] == C[t+d] as +log(kE/kR) and a non-coincidence as
log((1-kE)/(1-kR)), with kE = sum p^2 of the public dev English (~0.062) and kR = 1/29. This is the textbook
depth test (Friedman's kappa); it assumes the two passages stay on one diagonal, which keyskip breaks about
every 18 runes. THRESHOLD frozen on dev seeds (challenges/c26/calibrate.py tune).
"""
import numpy as np

NAME = "kappa baseline: per-lag coincidence scan, no slides"
MIN_LAG = 100
THRESHOLD = 17.09   # frozen: 2/40 dev reuse-free books above it (calibrate.py tune, seed 7)
REC_MIN = 5.0


def weights():
    import _heavy as H
    s = np.asarray(H.english_stream(), dtype=np.int64)
    p = np.bincount(s, minlength=29) / len(s)
    kE, kR = float((p * p).sum()), 1 / 29
    return np.log(kE / kR), np.log((1 - kE) / (1 - kR))


def raw_records(C, min_lag=MIN_LAG, rec_min=REC_MIN):
    C = np.asarray(C, dtype=np.int64)
    n = len(C)
    w1, w0 = weights()
    Cpad = np.concatenate([C, np.full(n, -1, dtype=np.int64)])
    lags = np.arange(n)
    valid_lag = lags >= min_lag
    H = np.zeros(n)
    st = np.zeros(n, dtype=np.int64)
    peak = np.zeros(n)
    pk_t = np.zeros(n, dtype=np.int64)
    pk_st = np.zeros(n, dtype=np.int64)
    recs = []
    for t in range(n):
        other = Cpad[t:t + n]                     # other[d] = C[t+d]
        ok = valid_lag & (lags < n - t)
        s = np.where(other == C[t], w1, w0)
        s[~ok] = -1e9
        fresh = H <= 0
        st = np.where(fresh, t, st)
        H = np.where(fresh, 0.0, H) + s
        dead = H <= 0
        for q in np.nonzero(dead & (peak >= rec_min))[0]:
            recs.append((float(peak[q]), int(pk_st[q]), int(q), int(pk_t[q]), int(q)))
        peak[dead] = 0
        H[dead] = 0
        up = H > peak
        peak[up] = H[up]
        pk_t[up] = t
        pk_st[up] = st[up]
    for q in np.nonzero(peak >= rec_min)[0]:
        recs.append((float(peak[q]), int(pk_st[q]), int(q), int(pk_t[q]), int(q)))
    return recs


def to_claims(recs, threshold, max_claims=10):
    out = []
    for sc, t0, d0, t1, d1 in sorted(recs, reverse=True):
        if sc <= threshold or len(out) >= max_claims:
            break
        i, j, li = t0, t0 + d0, t1 - t0 + 1
        if any(i < c["i"] + c["len"] and c["i"] < i + li and j < c["j"] + c["len"] and c["j"] < j + li for c in out):
            continue
        out.append({"i": i, "j": j, "len": li, "score": sc})
    return out


def find_depth(C):
    return to_claims(raw_records(C), THRESHOLD)
