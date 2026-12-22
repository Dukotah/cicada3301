"""R51 I1 harness: reuse round41/I1-null-refit/i1lib (the real chunk path) without writing into it; add panel-14 and
pf_v4_14.  Panel switch: use_panel(12|14)."""
import os, sys, json, math, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lw
R41 = os.path.join(lw.AN, "round41", "I1-null-refit")
sys.path.insert(0, R41)
import i1lib as I              # noqa: E402  (loads panel-R36, beam_v3, pf_v4_12, bash/php generators)
import numpy as np             # noqa: E402

V, AD, PF, C1, B2 = I.V, I.AD, I.PF, I.C1, I.B2
PAN12 = I.PAN
PAN14 = AD.Panel(lw.P14)
assert PAN14.registers[:12] == PAN12.registers and len(PAN14.registers) == 14
LMT14 = np.ascontiguousarray(PAN14.LMT.astype(np.float32))
U = list(C1.U)
FR = PF.FROZEN
_pf14 = os.path.join(HERE, "frozen_op14.json")
FR14 = json.load(open(_pf14)) if os.path.exists(_pf14) else None
BARS12 = {"keyskip1": {120: 10.464491252173689, 240: 10.05290147776906},
          "keyskip2": {120: 10.4856122597349, 240: 10.353893948134585}}   # R41 bar of record, N=1e6 (control.json)
BARS12_N131786 = {"keyskip1": {120: 9.6325}, "keyskip2": {120: 9.6549}}


def use_panel(n):
    p = PAN12 if n == 12 else PAN14
    V._PAN = p; AD._PANEL = p; V._WCACHE.clear()
    V.PANEL_PATH = p.path; V.CLUSTERS = V.derive_clusters(p.registers)
    return p


def lse_heads(Chead, K, nreg, a, m=24, k=2):
    """pf_v4 statistic for many keys on one ciphertext head; nreg 12 (frozen panel-R36 LMT) or 14."""
    LMT = PF.LMT if nreg == 12 else LMT14
    R = PF.pf_v4.dp_regs(np.asarray(Chead[:m], dtype=np.int32), K[:m + a * k], LMT, k, a, 2, ms=(m,))
    return PF.lse_from_regs(R[m], m)


def lse_cols(Cc, K, nreg, a, m=24, k=2):
    """per-column ciphertext heads (plants): Cc (m,B), K (>=m+a*k,B)."""
    if nreg == 12:
        return PF.dp_cols(Cc, K, k, a, 2, m)
    pl = 2 / PF.LN10
    LMT = LMT14
    st = [(b, c) for b in range(k + 1) for c in range(b, k + 1)]
    D = [[((Cc[t].astype(np.int32) - K[t + a * s].astype(np.int32)) % 29) for s in range(k + 1)] for t in range(m)]
    Vd = {(b, c): LMT[D[0][0] * 841 + D[1][b] * 29 + D[2][c]] - np.float32(pl * c) for (b, c) in st}
    for t in range(1, m - 2):
        Vn = {}
        for (b, c) in st:
            best = None
            for a_ in range(b + 1):
                x = Vd[(a_, b)] + LMT[D[t][a_] * 841 + D[t + 1][b] * 29 + D[t + 2][c]]
                best = x if best is None else np.maximum(best, x)
            Vn[(b, c)] = best - np.float32(pl * (c - b))
        Vd = Vn
    f = None
    for v in Vd.values(): f = v if f is None else np.maximum(f, v)
    return PF.lse_from_regs(f.astype(np.float64), m)


def thr(nreg, a):
    return (FR if nreg == 12 else FR14)["thr"]["a%d" % a]


def screen_mask(seeds, fam, Chead, nreg):
    K = I.heads_K(seeds, fam, 24 + 4)
    mask = np.zeros(len(seeds), bool)
    for a in (1, 2):
        mask |= lse_heads(Chead, K, nreg, a) > thr(nreg, a)
    return mask


def v3dec(C, K, rel):
    d = V.beam_decode_v3(list(C), K, I.ADV[rel], "panel_max", tau=0.0, lam_u=4.0)
    return d, AD.adjudicate(d["plain_idx"])


def wilson(k, n, z=1.96):
    if n == 0: return [0, 1]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def plant_sources():
    """name -> (runes int64, word-start bool mask) for held-out halves; EN_DIGRAPH is the digraph twin of EN_LETTER."""
    T = np.load(lw.T14)
    out = {}
    for r in ("EN_LETTER", "KJV_LETTER", "LA_LETTER"):
        ru = T[r].astype(np.int64); ln = T[r + "_lens"].astype(np.int64)
        out[r] = (ru, lw.wstarts(ln, len(ru)))
    # EN_DIGRAPH: same held-out words, digraph-transliterated per word with the panel's own text_to_runes
    D = lw.load_mod("detectors_b6", os.path.join(lw.AN, "round10b", "B6-non-english-plaintext", "detectors.py"))
    C = lw.corpora_lw()
    import re
    f_self = os.path.join(lw.LP, "data", "keys", "self_reliance.txt"); f_mab = os.path.join(lw.LP, "data", "keys", "mabinogion.txt")
    txt = lw._mid(lw._read(f_self)) + " " + lw._mid(lw._read(f_mab))
    words = lw.tokens(txt, "EN")
    h = len(words) // 2
    rr, ll = [], []
    for w in words[h:]:
        x = D.text_to_runes(w, "EN").tolist()
        if x: rr += x; ll.append(len(x))
    ru = np.array(rr, dtype=np.int64)
    out["EN_DIGRAPH"] = (ru, lw.wstarts(np.array(ll), len(ru)))
    return out
