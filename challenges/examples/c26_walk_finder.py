"""C26 reference: the HONEST finder (a competent first attempt, not a crossing).

Local alignment of the book against itself in (time t, lag d) coordinates, j = t + d. Every cell scores the
English DIFFERENCE log-likelihood ratio  llr[(C[t] - C[t+d]) mod 29] = log(29 * P_E(p1 - p2 = delta))  minus a
bias, estimated from the public dev English (_heavy.DEV_ENGLISH; never from the book). The walk may stay on its
lag or slide by one (lag d-1 or d+1, one side skipped a key symbol) at a penalty GAP, Smith-Waterman style
(scores floor at 0). Islands are recorded where they peak; the best non-overlapping islands above the frozen
THRESHOLD are claimed with their start and end on both sides.

Numpy, vectorised over all lags per time step: ~13k steps of ~13k-wide vector ops, a few seconds per book.
GAP, BIAS and THRESHOLD were frozen on dev seeds (challenges/c26/calibrate.py tune), not on any graded book.
"""
import numpy as np

NAME = "walk finder: difference-LLR Smith-Waterman over lag, stay/slide by one"
MIN_LAG = 100
GAP = 2.0          # frozen (calibrate.py grid, seed 11)
BIAS = 0.0         # frozen (calibrate.py grid, seed 11)
THRESHOLD = 71.37   # frozen: 2/40 dev reuse-free books above it (calibrate.py tune, seed 7)
REC_MIN = 6.0
N29 = 29

_LLR = None


def llr_table():
    global _LLR
    if _LLR is None:
        import _heavy as H
        s = np.asarray(H.english_stream(), dtype=np.int64)
        p = np.bincount(s, minlength=N29) / len(s)
        D = np.array([sum(p[a] * p[(a - d) % N29] for a in range(N29)) for d in range(N29)])
        _LLR = np.log(D * N29)
    return _LLR


def sw_walk(C, cell, gap, min_lag=MIN_LAG, rec_min=REC_MIN):
    """Generic stay/slide local alignment. cell: 29-vector of per-difference scores. gap=None -> no slides.
    Returns records (score, t0, d0, t1, d1)."""
    C = np.asarray(C, dtype=np.int64)
    n = len(C)
    W = n                                       # lag index d in [0, n)
    Cpad = np.concatenate([C, np.full(n + 2, -1, dtype=np.int64)])
    H = np.zeros(W + 2, dtype=np.float64)       # padded: index d+1
    st_t = np.zeros(W + 2, dtype=np.int64)
    st_d = np.zeros(W + 2, dtype=np.int64)
    peak = np.zeros(W + 2)
    pk_t = np.zeros(W + 2, dtype=np.int64)
    pk_st_t = np.zeros(W + 2, dtype=np.int64)
    pk_st_d = np.zeros(W + 2, dtype=np.int64)
    lags = np.arange(-1, W + 1)
    cellx = np.concatenate([cell, [-1e9]])       # index 29 = invalid
    recs = []
    NEG = -1e9
    for t in range(n):
        other = Cpad[t + lags.clip(0)]
        diff = np.where((other < 0) | (lags < min_lag) | (lags >= n - t), N29, (C[t] - other) % N29)
        s = cellx[diff]
        if gap is None:
            best = H
            bst_t, bst_d = st_t, st_d
        else:
            left = np.concatenate([[NEG], H[:-1]]) - gap      # from lag d-1
            right = np.concatenate([H[1:], [NEG]]) - gap      # from lag d+1
            best = H.copy()
            bst_t, bst_d = st_t.copy(), st_d.copy()
            m = left > best
            best[m] = left[m]
            bst_t[m] = np.concatenate([[0], st_t[:-1]])[m]
            bst_d[m] = np.concatenate([[0], st_d[:-1]])[m]
            m = right > best
            best[m] = right[m]
            bst_t[m] = np.concatenate([st_t[1:], [0]])[m]
            bst_d[m] = np.concatenate([st_d[1:], [0]])[m]
        fresh = best <= 0
        newH = np.where(fresh, 0.0, best) + s
        nst_t = np.where(fresh, t, bst_t)
        nst_d = np.where(fresh, lags, bst_d)
        dead = newH <= 0
        # flush islands that died at this lag
        fl = np.nonzero(dead & (peak >= rec_min))[0]
        for q in fl:
            recs.append((float(peak[q]), int(pk_st_t[q]), int(pk_st_d[q]), int(pk_t[q]), int(lags[q])))
        peak[dead] = 0
        newH[dead] = 0
        up = newH > peak
        peak[up] = newH[up]
        pk_t[up] = t
        pk_st_t[up] = nst_t[up]
        pk_st_d[up] = nst_d[up]
        H, st_t, st_d = newH, nst_t, nst_d
    for q in np.nonzero(peak >= rec_min)[0]:
        recs.append((float(peak[q]), int(pk_st_t[q]), int(pk_st_d[q]), int(pk_t[q]), int(lags[q])))
    return recs


def to_claims(recs, threshold, max_claims=10):
    """Best-first, drop any record whose (i, j) box overlaps an accepted one."""
    out = []
    for sc, t0, d0, t1, d1 in sorted(recs, reverse=True):
        if sc <= threshold or len(out) >= max_claims:
            break
        i, j = t0, t0 + d0
        li, lj = t1 - t0 + 1, (t1 + d1) - (t0 + d0) + 1
        if li < 20 or lj < 20:
            continue
        clash = False
        for c in out:
            if (i < c["i"] + c["len"] and c["i"] < i + li) and (j < c["j"] + c["len_j"] and c["j"] < j + lj):
                clash = True
                break
        if not clash:
            out.append({"i": i, "j": j, "len": li, "len_j": lj, "score": sc})
    return out


def raw_records(C, gap=GAP, bias=BIAS):
    return sw_walk(C, llr_table() - bias, gap)


def find_depth(C):
    return to_claims(raw_records(C), THRESHOLD)
