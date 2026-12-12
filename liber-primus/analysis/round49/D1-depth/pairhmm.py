"""R49-D1 depth detector: pair-HMM local forward score for "these two cipher segments share a keystream".

Under H1 two segments A, B were enciphered from one keystream (same start, or any start: local), each with its own
output-side key-skip doublet filter. A key index used by both gives a matched pair with joint probability
P(a, b) = Pdiff(a - b) / 29, where Pdiff is the register's plaintext difference distribution. A key index used by one
stream only (the other skipped it) leaves an unmatched rune at 1/29. Under H0 every rune is 1/29.

score = log P(A, B | H1, local) - log P(A, B | H0), summed over all alignments (forward, log-space), local start/end.
"""
import numpy as np
from numba import njit

N = 29


def diff_table(uni):
    """Pdiff(d) = sum_x P(x) P(x - d)."""
    F = np.fft.fft(uni)
    d = np.real(np.fft.ifft(F * np.conj(F)))
    d = np.clip(d, 1e-12, None)
    return d / d.sum()


@njit(cache=True)
def _lse(a, b):
    if a < b:
        a, b = b, a
    if b == -np.inf:
        return a
    return a + np.log1p(np.exp(b - a))


@njit(cache=True)
def local_forward(A, B, S, lg, lm, lstart):
    """S[a, b] = log(29 * Pdiff(a - b)) (log-odds of a match), lg = log P(gap), lm = log P(match continue).
    Local: an alignment may start at any cell (log prior lstart) and end at any cell. Returns log-odds total."""
    n, m = len(A), len(B)
    NEG = -np.inf
    prevM = np.full(m + 1, NEG)
    prevX = np.full(m + 1, NEG)   # gap consuming A only
    prevY = np.full(m + 1, NEG)   # gap consuming B only
    total = NEG
    for i in range(1, n + 1):
        curM = np.full(m + 1, NEG)
        curX = np.full(m + 1, NEG)
        curY = np.full(m + 1, NEG)
        a = A[i - 1]
        for j in range(1, m + 1):
            s = S[a, B[j - 1]]
            into = _lse(_lse(prevM[j - 1], prevX[j - 1]), prevY[j - 1])
            curM[j] = s + _lse(lm + into, lstart)
            curX[j] = lg + _lse(prevM[j], prevX[j])
            curY[j] = lg + _lse(curM[j - 1], curY[j - 1])
            total = _lse(total, curM[j])
        prevM, prevX, prevY = curM, curX, curY
    return total


@njit(cache=True)
def local_viterbi(A, B, S, lg, lm):
    """Smith-Waterman analogue (max instead of sum), for locating the best aligned stretch.
    Returns (best score, end_i, end_j)."""
    n, m = len(A), len(B)
    prevM = np.zeros(m + 1)
    prevX = np.full(m + 1, -1e18)
    prevY = np.full(m + 1, -1e18)
    best, bi, bj = 0.0, 0, 0
    for i in range(1, n + 1):
        curM = np.zeros(m + 1)
        curX = np.full(m + 1, -1e18)
        curY = np.full(m + 1, -1e18)
        a = A[i - 1]
        for j in range(1, m + 1):
            s = S[a, B[j - 1]]
            into = max(prevM[j - 1], prevX[j - 1], prevY[j - 1])
            curM[j] = max(0.0, s + lm + into) if into > -1e17 else max(0.0, s)
            curX[j] = lg + max(prevM[j], prevX[j])
            curY[j] = lg + max(curM[j - 1], curY[j - 1])
            if curM[j] > best:
                best, bi, bj = curM[j], i, j
        prevM, prevX, prevY = curM, curX, curY
    return best, bi, bj


def score_matrix(pdiff):
    S = np.empty((N, N))
    for a in range(N):
        for b in range(N):
            S[a, b] = np.log(N * pdiff[(a - b) % N])
    return S
