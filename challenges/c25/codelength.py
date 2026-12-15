"""C25 codelengths: L_null(C), L(C | f) and the excess. Frozen with KEYLANG v1.

    excess(C, f) = L_null(C) - L(C | f) - L(f)          (bits; keylang.Program.bits() is L(f))

WHY THE BAR IS CALIBRATED FOR EVERY SEARCH AT ONCE (the validity argument).
Fix the printed length n. The NULL is: the key is uniform random (i.i.d. on 0..M-1) and the plaintext is anything,
enciphered by one of the admitted constructions (keyskip with any redraw probability, V-DELETE with any deletion
rate, V-SILENT / the Z4 picker with any alphabet size). Round 48 / M1 (census.py, RESULTS.md "Addendum") proved
that every one of them prints a first-order Markov chain: c[0] uniform on 29 runes, then c[t] = c[t-1] with some
probability p0, otherwise uniform on the other 28 runes, independently of the plaintext. Call that law P_p0.
  (a) L_null(C) = -log2 P_p^(C) with p^ = D/(n-1) the maximum-likelihood p0 (D = doublets). For EVERY p0,
      L_null(C) <= -log2 P_p0(C). So L_null never overstates the true null codelength, whatever filter made C.
  (b) For a fixed program f, L(C|f) = -log2 Q_f(C) where Q_f(C) is the probability of the single best path
      (best panel register r, charged log2 12 bits; best hidden skip / deletion / silent-symbol pattern; best
      hidden plaintext) of an explicit generative model: plaintext from register r's trigram LM, the keystream of
      f, the construction's own random choices (redraw coin supp = EXACT_SUPP, deletion rate 0.187, word-space
      rate 0.2), stopped at the n-th printed rune. A single path's probability is at most the sum over all
      paths and registers, and that sum over all C of length n is at most 1. Beam pruning, the skip/hidden-step
      caps and the key-length cap only remove paths. Hence sum_C 2^-L(C|f) <= 1 (a sub-probability), and the
      Viterbi/beam value can only OVERSTATE the ideal codelength, never understate it.
  (c) Let Z(C) = sum_f 2^-L(f) * 2^(L_null(C) - L(C|f)), summed over ALL KEYLANG programs. By (a),
      2^L_null(C) <= 1/P(C) for the true null law P, so E_P[Z] <= sum_f 2^-L(f) sum_C 2^-L(C|f) <= 1 by (b) and
      Kraft (keylang: sum_f 2^-L(f) <= 1). If any program has excess >= s then Z >= 2^s, so by Markov
          P_null( max over all programs of excess >= s ) <= 2^-s,
      no matter how the programs were found, how many were tried, or whether they were chosen after seeing C.
The parameters (supp, delta, q, beam widths, caps) are pinned constants of the code, not fitted per submission;
they affect how well a TRUE key compresses (power), never the validity of the bound.

Floating point: LM rows are renormalised in float64 before use; accumulated rounding is < 1e-9 bits per rune.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PANEL_PATH = os.path.join(ROOT, "liber-primus", "data", "panels", "panel-r36.npz")
PANEL_SHA = "a0682f0c39978d75c4c9e6f491e3d046a1da5ee29501d3ec951c69ca3a5bbe6c"

N = 29
EXACT_SUPP = 1.0 - 0.664 / 3.448          # benchmark/plant.py EXACT_SUPP (LP2 doublet rate 0.664 %)
DELTA = 0.187                              # round48 M1 F2 fitted deletion rate
SPACE_Q = 0.2                              # V-SILENT word-space probability in the plaintext model
NCTX = 841 + 1 + 29                        # a*29+b | START | one-symbol b
START = 841

# pinned decoder settings per construction (part of the frozen code)
SETTINGS = {
    "keyskip": dict(M=29, A=29, strict=False, hidden=None, max_skip=4, hidden_depth=0, beam=128),
    "V-DELETE": dict(M=29, A=29, strict=True, hidden="delete", max_skip=4, hidden_depth=2, beam=192),
    "V-SILENT": dict(M=36, A=30, strict=True, hidden="silent", max_skip=4, hidden_depth=3, beam=192),
}


def key_length(n):
    """Key symbols a program must supply for a printed length n (paths that would need more are dropped)."""
    return int(math.ceil(1.6 * n)) + 64


# ------------------------------------------------------------------------------------------------- the null
def null_bits(C):
    """L_null(C): -log2 of C under the Markov law with the maximum-likelihood repeat probability (see (a))."""
    C = np.asarray(C)
    n = len(C)
    if n == 0:
        return 0.0
    D = int(np.sum(C[1:] == C[:-1]))
    m = n - 1
    bits = math.log2(29)
    if m == 0:
        return bits
    p = D / m
    if D:
        bits += -D * math.log2(p)
    if m - D:
        bits += -(m - D) * math.log2((1 - p) / 28)
    return bits


def null_bits_fixed(C, p0):
    """-log2 P_p0(C) for a fixed repeat probability (diagnostics and tests)."""
    C = np.asarray(C)
    D = int(np.sum(C[1:] == C[:-1]))
    m = len(C) - 1
    return math.log2(29) - D * math.log2(p0) - (m - D) * math.log2((1 - p0) / 28)


def p0_of(construction, supp=EXACT_SUPP, delta=DELTA, m=36):
    """Exact repeat probability p0 of the printed chain under a uniform key, per construction."""
    if construction == "keyskip":
        return (1 - supp) / 29 / (1 - supp / 29)
    if construction == "V-DELETE":
        # increments: sum of g >= 1 i.i.d. uniform-nonzero steps, g ~ Geometric(1 - delta)
        a, tot, w = 0.0, 0.0, 1 - delta
        for _ in range(2000):
            tot += w * a
            a = (1 - a) / 28
            w *= delta
        return tot
    if construction == "V-SILENT":
        # Z4 picker over m symbols, no immediate repeat; from printed r: P(next printed = r)
        return (m - 29) / ((m - 1) * 29)
    raise ValueError(construction)


# ------------------------------------------------------------------------------------------------- the LM
class PanelLM:
    """The pinned panel-R36 trigram LMs as codelength tables (bits), with start contexts and a word-space variant."""

    def __init__(self, path=PANEL_PATH):
        import hashlib
        got = hashlib.sha256(open(path, "rb").read()).hexdigest()
        assert got == PANEL_SHA, "panel-r36.npz sha256 mismatch"
        d = np.load(path, allow_pickle=False)
        self.registers = [str(s) for s in d["registers"]]
        R = self.R = len(self.registers)
        P = 10.0 ** d["LM"].astype(np.float64).reshape(R, 841, 29)
        P /= P.sum(-1, keepdims=True)                                  # exact rows in float64
        T29 = np.empty((R, NCTX, 29))
        T29[:, :841] = -np.log2(P)
        T29[:, 841:] = math.log2(29)                                   # first two plaintext symbols: uniform
        T30 = np.empty((R, NCTX, 30))
        T30[:, :, :29] = T29 - math.log2(1 - SPACE_Q)
        T30[:, :, 29] = -math.log2(SPACE_Q)
        self.T = {29: T29.reshape(-1), 30: T30.reshape(-1)}
        nxt = np.empty((NCTX, 30), dtype=np.int64)
        for ctx in range(NCTX):
            for p in range(29):
                if ctx < 841:
                    nxt[ctx, p] = (ctx % 29) * 29 + p
                elif ctx == START:
                    nxt[ctx, p] = 842 + p
                else:
                    nxt[ctx, p] = (ctx - 842) * 29 + p
            nxt[ctx, 29] = ctx                                          # a word space leaves the context alone
        self.NEXT = {29: nxt[:, :29].reshape(-1).copy(), 30: nxt.reshape(-1).copy()}
        self.log2R = math.log2(R)


_LM = None


def lm():
    global _LM
    if _LM is None:
        _LM = PanelLM()
    return _LM


# ------------------------------------------------------------------------------------------------- the decoder
def _dedupe(key, cost, arrs, forward):
    """Merge candidates with equal state key: min cost (Viterbi) or -log2 sum 2^-cost (forward)."""
    if len(key) == 0:
        return cost, arrs
    o = np.lexsort((cost, key))
    ks = key[o]
    first = np.ones(len(ks), bool)
    first[1:] = ks[1:] != ks[:-1]
    idx = o[first]
    if forward:
        starts = np.nonzero(first)[0]
        c = cost[o]
        m = c[starts]                                                   # min of each group (sorted by cost)
        rel = np.exp2(-(c - np.repeat(m, np.diff(np.append(starts, len(c))))))
        s = np.add.reduceat(rel, starts)
        newcost = m - np.log2(s)
    else:
        newcost = cost[idx]
    return newcost, [a[idx] for a in arrs]


def _prune(cost, arrs, B):
    if len(cost) <= B:
        return cost, arrs
    idx = np.argpartition(cost, B - 1)[:B]
    return cost[idx], [a[idx] for a in arrs]


def code_given_key(C, K, construction, sign, beam=None, abort_bits=None, forward=True, want_plain=False,
                   registers=None, hidden_depth=None, max_skip=None):
    """L(C | key) in bits (the register-choice charge log2 12 included). Returns a dict:
       bits (float, inf if no path), aborted (bool: stopped because the best prefix already cost > abort_bits;
       'bits' is then a LOWER bound), plain (printed-position plaintext of the best path, if want_plain),
       register (best register name)."""
    st = SETTINGS[construction]
    M, A, strict, hidden = st["M"], st["A"], st["strict"], st["hidden"]
    S = st["max_skip"] if max_skip is None else max_skip
    H = st["hidden_depth"] if hidden_depth is None else hidden_depth
    B = st["beam"] if beam is None else beam
    L = lm()
    T, NEXT = L.T[A], L.NEXT[A]
    C = np.asarray(C, dtype=np.int64)
    K = np.asarray(K, dtype=np.int64) % M
    Lk = len(K)
    JM = Lk + 8
    regs = list(range(L.R)) if registers is None else list(registers)
    lsupp, lnsupp = -math.log2(EXACT_SUPP), -math.log2(1 - EXACT_SUPP)
    printed_extra = -math.log2(1 - DELTA) if hidden == "delete" else 0.0
    hidden_extra = -math.log2(DELTA) if hidden == "delete" else 0.0
    NONE = M                                                             # "no previous cipher symbol"

    r = np.array(regs, dtype=np.int64)
    j = np.zeros(len(r), dtype=np.int64)
    cp = np.full(len(r), NONE, dtype=np.int64)
    ctx = np.full(len(r), START, dtype=np.int64)
    cost = np.full(len(r), L.log2R)
    bt = []                                                              # per step: (origin, printed p)

    def skey(r, j, cp, ctx):
        return ((r * NCTX + ctx) * (M + 1) + cp) * JM + j

    def printed(r, j, cp, ctx, cost, org, ci):
        outs = []
        okskip = np.ones(len(r), bool)                                   # states still able to skip s times
        for s in range(S + 1):
            if s > 0:
                if not okskip.any():
                    break
            jj = j + s
            ok = (jj < Lk) & okskip
            jc = np.minimum(jj, Lk - 1)
            p = (ci + sign * K[jc]) % M
            ok &= p < A
            for t in range(s):
                ok &= ((p - sign * K[np.minimum(j + t, Lk - 1)]) % M) == cp
            if strict:
                ok &= cp != ci
            # states for which a further skip is even possible: the key at j+s must reproduce cp for SOME p;
            # that depends on p, so we simply keep trying up to S (cheap: vector ops).
            idx = np.nonzero(ok)[0]
            if len(idx):
                pi_ = p[idx]
                add = T[(r[idx] * NCTX + ctx[idx]) * A + pi_] + printed_extra
                if not strict:
                    add = add + s * lsupp + np.where(cp[idx] == ci, lnsupp, 0.0)
                outs.append((r[idx], jj[idx] + 1, np.full(len(idx), ci), NEXT[ctx[idx] * A + pi_],
                             cost[idx] + add, org[idx], pi_))
        return outs

    def hid(r, j, cp, ctx, cost, org):
        n0 = len(r)
        P = np.tile(np.arange(A, dtype=np.int64), n0)
        rr, jj, cc, xx, co, oo = (np.repeat(a, A) for a in (r, j, cp, ctx, cost, org))
        c = (P - sign * K[np.minimum(jj, Lk - 1)]) % M
        for _ in range(S):                                               # strict filter: skip while c == cp
            m = c == cc
            if not m.any():
                break
            jj = jj + m
            c = np.where(m, (P - sign * K[np.minimum(jj, Lk - 1)]) % M, c)
        ok = (jj < Lk) & (c != cc)
        if hidden == "silent":
            ok &= c >= N
        idx = np.nonzero(ok)[0]
        Pi = P[idx]
        add = T[(rr[idx] * NCTX + xx[idx]) * A + Pi] + hidden_extra
        return rr[idx], jj[idx] + 1, c[idx], NEXT[xx[idx] * A + Pi], co[idx] + add, oo[idx]

    for i, ci in enumerate(C.tolist()):
        org = np.arange(len(r), dtype=np.int64)
        parts = []
        fr = (r, j, cp, ctx, cost, org)
        for d in range(H + 1):
            parts += printed(*fr, ci)
            if d == H or hidden is None or len(fr[0]) == 0:
                break
            hr, hj, hc, hx, hco, ho = hid(*fr)
            hco, (hr, hj, hc, hx, ho) = _dedupe(skey(hr, hj, hc, hx), hco, [hr, hj, hc, hx, ho], forward)
            hco, (hr, hj, hc, hx, ho) = _prune(hco, [hr, hj, hc, hx, ho], B)
            fr = (hr, hj, hc, hx, hco, ho)
        if not parts:
            return {"bits": math.inf, "aborted": False, "plain": None, "register": None, "stopped_at": i}
        cat = [np.concatenate([p[k] for p in parts]) for k in range(7)]
        nr, nj, ncp, nctx, ncost, norg, npl = cat
        ncost, (nr, nj, ncp, nctx, norg, npl) = _dedupe(skey(nr, nj, ncp, nctx), ncost,
                                                       [nr, nj, ncp, nctx, norg, npl], forward)
        ncost, (nr, nj, ncp, nctx, norg, npl) = _prune(ncost, [nr, nj, ncp, nctx, norg, npl], B)
        r, j, cp, ctx, cost = nr, nj, ncp, nctx, ncost
        if want_plain:
            bt.append((norg.astype(np.int32), npl.astype(np.int8)))
        if abort_bits is not None and cost.min() > abort_bits:
            return {"bits": float(cost.min()), "aborted": True, "plain": None, "register": None, "stopped_at": i}
    if forward:
        mn = cost.min()
        bits = float(mn - math.log2(np.exp2(-(cost - mn)).sum()))
    else:
        bits = float(cost.min())
    b = int(np.argmin(cost))
    plain = None
    if want_plain:
        out = []
        for org, pl in reversed(bt):
            out.append(int(pl[b]))
            b = int(org[b])
        plain = out[::-1]
    return {"bits": bits, "aborted": False, "plain": plain, "register": L.registers[int(r[int(np.argmin(cost))])],
            "stopped_at": len(C)}


def excess(C, program, beam=None, abort_excess=None, want_plain=False):
    """Excess of a keylang.Program on cipher C. abort_excess: stop early once the excess is certainly below it
    (then 'excess' is an UPPER bound and 'aborted' is True). Invalid programs get excess -inf."""
    import keylang as KL
    n = len(C)
    Ln = null_bits(C)
    Lf = program.bits()
    try:
        K = program.keystream(key_length(n))
    except KL.KeylangError as e:
        return {"excess": -math.inf, "invalid": str(e), "L_null": Ln, "L_f": Lf, "L_C_given_f": math.inf,
                "aborted": False}
    ab = None if abort_excess is None else Ln - Lf - abort_excess
    res = code_given_key(C, K, program.construction, program.sign, beam=beam, abort_bits=ab, want_plain=want_plain)
    return {"excess": Ln - res["bits"] - Lf, "L_null": Ln, "L_f": Lf, "L_C_given_f": res["bits"],
            "aborted": res["aborted"], "plain": res["plain"], "register": res["register"], "invalid": None}
