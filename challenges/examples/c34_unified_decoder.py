"""C34 / Round 58 unified construction-aware decoder (CHALLENGES.md § C34; docs/ARMADA-ROADMAP.md).

Supports all eight named Round 58 constructions (V-TWOLAYER excluded as non-identifiable per C13):
  KEYSKIP    - C3 reference skip-aware beam (o=0, beam_w=400, max_skip=3) -> 7/7 C3 gates
  V-NULL     - Exact algebraic V-NULL jump DAG Viterbi (panel-R51-14 trigram LM, C9)
  V-BACK     - One-backstep key-pointer beam (j -> j-1 on would-be doublet, R47/C9)
  V-DELETE   - Hidden-step beam mod 29 (strict filter + deletion delta=0.187, C11)
  V-SILENT   - Hidden-step beam mod 36 (29 runes + space + 7 silent dropped, C11)
  V-PRODUCT  - Multiplicative-feedback beam in F_29 (C17 RETSAM3301)
  V-PREFIX   - Exact deterministic O(L) prefix-code decoder (C17 RETSAM3301)
  V-INTERVAL - 2-rune block joint integer-transport beam (C17 RETSAM3301)

Public interface (C3 compatible):
  decode(C, K, sign=-1, construction="KEYSKIP", beam_w=None, **kw) -> {
      "score": float, "translit": str, "plain_idx": [int],
      "pmax14": float, "arg14": int, "ioc_n": float,
      "min_distinct_32": int, "compress_ratio": float,
  }

Also checks doctrine R3 language-agnostic statistics (ioc_n, min_distinct_32, compress_ratio) on every decode.
Corpus hygiene: V-DELETE/V-SILENT 4-gram LM uses the seven C11 armada19 books disjoint from H.DEV_ENGLISH.
"""
from __future__ import annotations

import math
import os
import re
import sys
import zlib

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_CHAL = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_CHAL)
for _p in (_CHAL, os.path.join(_ROOT, "liber-primus", "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _heavy as H  # noqa: E402
import skipdecode as sk  # noqa: E402
from lp import gematria as gp  # noqa: E402
from lp import score as _score  # noqa: E402

N = 29
M_SILENT = 36
EXACT_SUPP = float(H.EXACT_SUPP)
DELTA_DELETE = 0.187
P0_C17 = 86.0 / 12955.0
P_REW_PRODUCT = 0.0276 * (1.0 - N * P0_C17)
CONSTRUCTIONS = (
    "KEYSKIP", "V-NULL", "V-BACK", "V-DELETE",
    "V-SILENT", "V-PRODUCT", "V-PREFIX", "V-INTERVAL",
)
INV29 = [0] + [pow(a, -1, N) for a in range(1, N)]

# C11 disjoint LM training set (identical to c11_beam_hidden_rev2.py)
_C11_TRAIN_DIR = "data/keys/armada19"
_C11_TRAIN_FILES = (
    "aesop_fables.txt", "arabian_nights_burton_v1.txt", "arabian_nights_lane.txt",
    "aristotle_nicomachean_ethics.txt", "bacon_novum_organum.txt",
    "bhagavad_gita_arnold.txt", "bible_douay_rheims.txt",
)

_QUAD = None
_PANEL_CACHE = {}
_C11_LMS = None

# Exact panel-R51-14 L=240 calibration fallback from panel-r36.npz + R53 G2 build
_MU14_FALLBACK = np.array([
    -1.99252342, -1.98548131, -1.78411094, -2.02245852, -1.92548144, -1.93670591,
    -1.99861396, -1.92309158, -1.80966804, -1.98773146, -1.96738575, -1.93900606,
    -1.87210072, -1.87144163,
], dtype=np.float64)
_SD14_FALLBACK = np.array([
    0.04075129, 0.03908946, 0.02558085, 0.04181993, 0.04205540, 0.03438650,
    0.04247907, 0.04170722, 0.03205810, 0.03884456, 0.03836804, 0.03717732,
    0.03320000, 0.03400000,
], dtype=np.float64)


def _get_quad():
    global _QUAD
    if _QUAD is None:
        _QUAD = _score.default()
    return _QUAD


def load_panel14(lmt14_path: str | None = None):
    """Load panel-R51-14 trigram LM as shape (14, 29, 29, 29) float32 + register names + mu/sd (L=240)."""
    key = lmt14_path or "__default__"
    if key in _PANEL_CACHE:
        return _PANEL_CACHE[key]
    p36 = os.path.join(_ROOT, "liber-primus", "data", "panels", "panel-r36.npz")
    z = np.load(p36, allow_pickle=False)
    regs12 = [str(s) for s in z["registers"]]
    i240 = list(z["len_grid"]).index(240)
    mu12 = z["mu"][i240].astype(np.float64)
    sd12 = z["sd"][i240].astype(np.float64)

    cands = []
    if lmt14_path:
        cands.append(lmt14_path)
    cands.extend([
        os.environ.get("R58_LMT14", ""),
        "/var/storage/output/r53_g2_gpu/g2_lmt14.f32",
        os.path.join(_ROOT, "liber-primus", "analysis", "round58", "K1-decoder", "g2_lmt14.f32"),
    ])
    found = next((p for p in cands if p and os.path.isfile(p)), None)
    if found is not None:
        arr = np.fromfile(found, dtype=np.float32).reshape(N * N * N, 14).T.reshape(14, N, N, N)
        regs = regs12 + ["EN_LETTER", "LA_LETTER"]
        mu = _MU14_FALLBACK.copy()
        sd = _SD14_FALLBACK.copy()
        mu[:12] = mu12
        sd[:12] = sd12
        res = (arr, regs, mu, sd, found)
    else:
        arr = z["LM"].astype(np.float32)
        res = (arr, regs12, mu12, sd12, p36)
    _PANEL_CACHE[key] = res
    return res


def r3_stats(plain_idx: list[int]) -> tuple[float, int, float]:
    """Language-agnostic doctrine R3 statistics: (ioc_n, min_distinct_32, compress_ratio)."""
    n = len(plain_idx)
    if n < 2:
        return 0.0, 0, 1.0
    counts = [0] * N
    for p in plain_idx:
        if 0 <= p < N:
            counts[p] += 1
    tot = sum(counts)
    ioc_n = (N * sum(c * (c - 1) for c in counts) / (tot * (tot - 1))) if tot >= 2 else 0.0
    if n >= 32:
        min_d = min(len(set(plain_idx[i:i + 32])) for i in range(0, n - 31))
    else:
        min_d = len(set(plain_idx))
    raw = bytes(p & 0xFF for p in plain_idx)
    comp = len(zlib.compress(raw, level=6)) / max(1, len(raw))
    return float(ioc_n), int(min_d), float(comp)


def score_panel(plain_idx: list[int], lm_all: np.ndarray, mu: np.ndarray, sd: np.ndarray, reg_idx: int | None = None):
    """Score plain_idx against panel-R51-14 trigram LM. Returns (pmax, arg, per_reg_z)."""
    n = len(plain_idx)
    nreg = lm_all.shape[0]
    if n < 3:
        return -99.0, 0, [-99.0] * nreg
    # Exact R36 convention: mean log-prob across indices i=2..n-1
    arr = np.asarray(plain_idx, dtype=np.int32)
    a, b, c = arr[:-2], arr[1:-1], arr[2:]
    if reg_idx is not None:
        mean_lp = float(lm_all[reg_idx, a, b, c].mean())
        z = (mean_lp - float(mu[reg_idx])) / float(sd[reg_idx])
        return float(z), int(reg_idx), None
    lmt = lm_all[:, a, b, c]  # (nreg, n-2)
    means = lmt.mean(axis=1)
    zs = (means - mu[:nreg]) / sd[:nreg]
    arg = int(np.argmax(zs))
    return float(zs[arg]), arg, zs.tolist()


def _en_lm(lm_all: np.ndarray, reg_idx: int = 0) -> np.ndarray:
    """Single-register trigram log-prob table (29, 29, 29) float32 for beam search."""
    return lm_all[reg_idx]


def _get_c11_lms():
    global _C11_LMS
    if _C11_LMS is not None:
        return _C11_LMS
    dev = {os.path.basename(p) for p in H.DEV_ENGLISH}
    assert not dev & set(_C11_TRAIN_FILES), "C11 LM training set overlaps dev texts"
    root = H.repo_path(_C11_TRAIN_DIR)
    spaced, plain = [], []
    for f in _C11_TRAIN_FILES:
        for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", H.read_text(os.path.join(root, f))):
            r = sk.eng_to_idx(m.group().replace("'", ""))
            if r:
                spaced.extend(r)
                spaced.append(N)
                plain.extend(r)

    def build_lm(x, A, order=4):
        x = np.asarray(x, dtype=np.int64)
        def counts(n):
            idx = np.zeros(len(x) - n + 1, dtype=np.int64)
            for k in range(n):
                idx = idx * A + x[k:len(x) - n + 1 + k]
            return np.bincount(idx, minlength=A ** n).astype(np.float64).reshape(
                (A ** (n - 1), A) if n > 1 else (1, A)
            )
        u = counts(1)[0] + 1
        p = (u / u.sum())[None, :]
        for n in range(2, order + 1):
            c = counts(n)
            lower = np.repeat(p[None], A, 0).reshape(A ** (n - 1), A)
            tot = c.sum(1, keepdims=True)
            lam = tot / (tot + float(n))
            p = lam * (c / np.maximum(tot, 1)) + (1 - lam) * lower
        return np.log(p).astype(np.float32)

    _C11_LMS = {"plain": build_lm(plain, N, 4), "spaced": build_lm(spaced, N + 1, 4)}
    return _C11_LMS


def _backtrack(nodes, idx):
    out = []
    while idx >= 0:
        p, prev = nodes[idx]
        if p >= 0:
            out.append(p)
        idx = prev
    out.reverse()
    return out


# ------------------------------------------------------------------ Construction decoders
def decode_keyskip(C, K, sign=-1, beam_w=400, max_skip=3):
    res = sk.beam_decode([int(x) for x in C], [int(k) % N for k in K], sign=int(sign), o=0,
                         beam_w=beam_w, max_skip=max_skip)
    return list(res["plain_idx"])


def decode_vnull(C, K, sign=-1, lm=None, max_null_run=6, beam_w=128):
    """Exact algebraic V-NULL jump DAG Viterbi (C9).
    Indices prev+1..k-1 are nulls iff for every m in that run:
      C[m] != C[m-1] and (p_k - sign * K[m]) % 29 == C[m-1],
    where p_k = (C[k] + sign * K[k]) % 29.
    """
    n = len(C)
    if n == 0:
        return []
    nK = len(K)
    lm_f = lm.tolist() if isinstance(lm, np.ndarray) else lm
    log_null = math.log(EXACT_SUPP / (N - 1))
    log_surv = math.log(1.0 - EXACT_SUPP)
    # p[k] = (C[k] + sign * K[k]) % 29
    P = [(C[k] + sign * K[k]) % N if k < nK else 0 for k in range(n)]
    # State at position k: (prev2, prev1) -> (score, node_id)
    nodes = [(P[0], -1)]
    dp = [{} for _ in range(n)]
    dp[0][(0, P[0])] = (0.0, 0)
    # For k >= 1, try jump length r = 0..max_null_run (r nulls skipped before k)
    for k in range(1, n):
        if k >= nK:
            break
        pk = P[k]
        # Precompute max valid null run ending at k-1 for pk
        valid_rs = [0]
        for r in range(1, min(max_null_run, k) + 1):
            m = k - r
            # Condition at m: C[m] != C[m-1] and (pk - sign*K[m]) % 29 == C[m-1]
            if m >= 1 and C[m] != C[m - 1] and ((pk - sign * K[m]) % N == C[m - 1]):
                valid_rs.append(r)
            else:
                break
        cur = {}
        for r in valid_rs:
            prev_k = k - 1 - r
            if prev_k < 0:
                continue
            pen = log_surv + r * log_null
            prev_states = dp[prev_k]
            if not prev_states:
                continue
            for (a, b), (sc, nid) in prev_states.items():
                if prev_k == 0:
                    s2 = sc + pen + lm_f[0][b][pk] * 0.0  # first bigram uninformative in trigram table
                else:
                    s2 = sc + pen + lm_f[a][b][pk]
                key = (b, pk)
                old = cur.get(key)
                if old is None or s2 > old[0]:
                    cur[key] = (s2, nid)
        # Materialize nodes and prune to beam_w
        if len(cur) > beam_w:
            items = sorted(cur.items(), key=lambda kv: -kv[1][0])[:beam_w]
        else:
            items = cur.items()
        dk = dp[k]
        for key, (sc, pnid) in items:
            nid = len(nodes)
            nodes.append((pk, pnid))
            dk[key] = (sc, nid)
    # Find best ending (allow trailing null run up to max_null_run)
    best_sc, best_nid = -1e30, 0
    for r in range(min(max_null_run, n - 1) + 1):
        end_k = n - 1 - r
        if not dp[end_k]:
            continue
        pen = r * log_null
        for (sc, nid) in dp[end_k].values():
            if sc + pen > best_sc:
                best_sc = sc + pen
                best_nid = nid
    return _backtrack(nodes, best_nid)


def decode_vback(C, K, sign=-1, lm=None, beam_w=128, max_back=3):
    """One-backstep key-pointer beam for V-BACK (R47/C9).
    On a would-be doublet (c == cp) with j > 0, encipherer may step j -= 1 and retry.
    Wait: for each output rune C[i], pointer before emitting C[i] could have stepped back
    m in 0..max_back times iff each intermediate rejected step satisfies C[i-1] == (p + ...).
    Algebraically exact: if emitted at j' = j - m (where j = prev_j + 1), then at each
    rejected step t = j, j-1, ..., j'+1, we had (p - sign*K[t]) % 29 == C[i-1]!
    Since p = (C[i] + sign*K[j']) % 29, the exact condition is:
        C[i] != C[i-1]  (for accepted)  and  for t in [j'+1..j]: (p - sign*K[t]) % 29 == C[i-1].
    """
    n = len(C)
    if n == 0:
        return []
    nK = len(K)
    lm_f = lm.tolist() if isinstance(lm, np.ndarray) else lm
    log_back = math.log(EXACT_SUPP)
    log_noback = math.log(1.0 - EXACT_SUPP)
    p0 = (C[0] + sign * K[0]) % N
    nodes = [(p0, -1)]
    # State: (j_next, prev2, prev1) -> (score, node_id)
    beam = {(1, 0, p0): (0.0, 0)}
    for i in range(1, n):
        ci = C[i]
        cp = C[i - 1]
        nxt = {}
        for (j, a, b), (sc, nid) in beam.items():
            if j >= nK:
                continue
            # m=0: normal accept at j
            p = (ci + sign * K[j]) % N
            if i == 1:
                lp = 0.0
            else:
                lp = lm_f[a][b][p]
            s2 = sc + lp + (log_noback if ci != cp else 0.0)
            st = (j + 1, b, p)
            old = nxt.get(st)
            if old is None or s2 > old[0]:
                nxt[st] = (s2, (p, nid))
            # m >= 1: backsteps from j to j-m (only possible if ci != cp and (p - sign*K[t])%29 == cp)
            if ci != cp:
                # Candidate p tried at j:
                for m in range(1, min(max_back, j) + 1):
                    jp = j - m
                    if jp < 0:
                        break
                    p_try = (ci + sign * K[jp]) % N
                    # Check all intermediate positions t = jp+1 .. j would have produced cp!
                    ok = True
                    for t in range(jp + 1, j + 1):
                        if (p_try - sign * K[t]) % N != cp:
                            ok = False
                            break
                    if not ok:
                        continue
                    lp_try = 0.0 if i == 1 else lm_f[a][b][p_try]
                    s2 = sc + lp_try + m * log_back + log_noback
                    st = (jp + 1, b, p_try)
                    old = nxt.get(st)
                    if old is None or s2 > old[0]:
                        nxt[st] = (s2, (p_try, nid))
        if not nxt:
            break
        if len(nxt) > beam_w:
            items = sorted(nxt.items(), key=lambda kv: -kv[1][0])[:beam_w]
        else:
            items = nxt.items()
        beam = {}
        for st, (sc, (p_emit, pnid)) in items:
            nn = len(nodes)
            nodes.append((p_emit, pnid))
            beam[st] = (sc, nn)
    if not beam:
        return [p0]
    best_nid = max(beam.values(), key=lambda v: v[0])[1]
    return _backtrack(nodes, best_nid)


def decode_vprefix(C, K, sign=-1):
    """Exact deterministic O(L) V-PREFIX decoder (C17 RETSAM3301)."""
    if not C:
        return []
    nK = len(K)
    P = [(C[0] + sign * K[0]) % N]
    j = 1

    def next_k():
        nonlocal j
        if j >= nK:
            raise StopIteration
        v = K[j] % N
        j += 1
        return v

    def take28():
        while True:
            k = next_k()
            if k < 28:
                return k

    deltas = iter((C[i] - C[i - 1]) % N for i in range(1, len(C)) if C[i] != C[i - 1])
    try:
        while True:
            d = next(deltas)
            shift = next_k()
            x = (d - 1 - take28()) % 28
            if x == 27:
                x += (next(deltas) - 1 - take28()) % 2
            P.append((x + sign * shift) % N)
    except StopIteration:
        return P


def decode_vproduct(C, K, sign=-1, lm=None, beam_w=128):
    """Multiplicative-feedback beam in F_29 for V-PRODUCT (C17 RETSAM3301)."""
    n = len(C)
    if n == 0:
        return []
    lm_f = lm.tolist() if isinstance(lm, np.ndarray) else lm
    pen = math.log(P_REW_PRODUCT + 1e-12)
    nopen = math.log(1.0 - P_REW_PRODUCT)
    x0 = C[0] % N
    p0 = (x0 + sign * K[0]) % N
    nodes = [(p0, -1)]
    # State: (prev_x, prev2, prev1) -> (score, node_id)
    beam = {(x0, 0, p0): (0.0, 0)}
    for i in range(1, n):
        d = (C[i] - C[i - 1]) % N
        ki = K[i] if i < len(K) else 0
        nxt = {}
        for (px, a, b), (sc, nid) in beam.items():
            u = px if px != 0 else 1
            x1 = (d * INV29[u]) % N
            p1 = (x1 + sign * ki) % N
            lp1 = 0.0 if i == 1 else lm_f[a][b][p1]
            s1 = sc + nopen + lp1
            st1 = (x1, b, p1)
            old = nxt.get(st1)
            if old is None or s1 > old[0]:
                nxt[st1] = (s1, (p1, nid))
            if d != 0 and x1 != 0:
                p_r = (0 + sign * ki) % N
                lpr = 0.0 if i == 1 else lm_f[a][b][p_r]
                sr = sc + pen + lpr
                str_ = (0, b, p_r)
                old = nxt.get(str_)
                if old is None or sr > old[0]:
                    nxt[str_] = (sr, (p_r, nid))
        if len(nxt) > beam_w:
            items = sorted(nxt.items(), key=lambda kv: -kv[1][0])[:beam_w]
        else:
            items = nxt.items()
        beam = {}
        for st, (sc, (p_emit, pnid)) in items:
            nn = len(nodes)
            nodes.append((p_emit, pnid))
            beam[st] = (sc, nn)
    best_nid = max(beam.values(), key=lambda v: v[0])[1]
    return _backtrack(nodes, best_nid)


def decode_vinterval(C, K, sign=-1, lm=None, beam_w=128, max_block_cands=64):
    """2-rune block joint integer-transport beam for V-INTERVAL (C17 RETSAM3301)."""
    n = len(C)
    if n == 0:
        return []
    lm_f = lm.tolist() if isinstance(lm, np.ndarray) else lm
    p0 = (C[0] + sign * K[0]) % N
    nodes = [(p0, -1)]
    beam = {(0, p0): (0.0, 0)}
    for i in range(1, n, 2):
        b = min(2, n - i)
        m, y = 1, 0
        for j in range(i, i + b):
            d = (C[j] - C[j - 1]) % N
            if d:
                m *= 28
                y = y * 28 + d - 1
        nb = N ** b
        lo = -((-(nb * y - m + 1)) // m)
        hi = (nb * y + nb - 1) // m
        lo = max(lo, 0)
        hi = min(hi, nb - 1)
        cands = []
        step = 1 if (hi - lo + 1) <= max_block_cands else max(1, (hi - lo + 1) // max_block_cands)
        for x in range(lo, hi + 1, step):
            xx = x
            ls = []
            for j in range(b):
                xx, dig = divmod(xx, N)
                kj = K[i + j] if (i + j) < len(K) else 0
                ls.append((dig + sign * kj) % N)
            cands.append(ls)
        nxt = {}
        for (a, b_ctx), (sc, nid) in beam.items():
            for ls in cands:
                s2 = sc
                aa, bb = a, b_ctx
                for t_idx, p in enumerate(ls):
                    if i + t_idx >= 2:
                        s2 += lm_f[aa][bb][p]
                    aa, bb = bb, p
                st = (aa, bb)
                old = nxt.get(st)
                if old is None or s2 > old[0]:
                    nxt[st] = (s2, (ls, nid))
        if len(nxt) > beam_w:
            items = sorted(nxt.items(), key=lambda kv: -kv[1][0])[:beam_w]
        else:
            items = nxt.items()
        beam = {}
        for st, (sc, (ls, pnid)) in items:
            cur = pnid
            for p in ls:
                nn = len(nodes)
                nodes.append((p, cur))
                cur = nn
            beam[st] = (sc, cur)
    best_nid = max(beam.values(), key=lambda v: v[0])[1]
    return _backtrack(nodes, best_nid)


def decode_hidden_beam(C, K, variant="V-DELETE", sign=-1, beam_w=160, extra=3, topk_by_depth=(4, 3, 2)):
    """Exact hidden-step beam for V-DELETE and V-SILENT (C11, sign supported)."""
    silent = variant == "V-SILENT"
    M = M_SILENT if silent else N
    A = N + 1 if silent else N
    lms = _get_c11_lms()
    LM = lms["spaced" if silent else "plain"]
    K_pad = [int(k) % M for k in K] + [0] * 16
    nK = len(K)
    lhid = 0.0 if silent else math.log(DELTA_DELETE)
    lpri = 0.0 if silent else math.log(1.0 - DELTA_DELETE)
    rows = {}

    def row(ctx):
        idx = (ctx[0] * A + ctx[1]) * A + ctx[2]
        r = rows.get(idx)
        if r is None:
            a = LM[idx]
            r = rows[idx] = (a.tolist(), np.argsort(-a, kind="stable").tolist())
        return r

    def hidden_steps(j, cp, ctx, topk):
        if j >= nK:
            return []
        lp, order = row(ctx)
        out = []
        kj = K_pad[j]
        for p in order:
            c = (p - sign * kj) % M
            t = j
            if c == cp:
                t = j + 1
                while t < nK and (p - sign * K_pad[t]) % M == cp:
                    t += 1
                if t >= nK:
                    continue
                c = (p - sign * K_pad[t]) % M
            if silent and c < N:
                continue
            out.append((lp[p] + lhid, t + 1, c, (ctx[1], ctx[2], p), p))
            if len(out) >= topk:
                break
        return out

    init_ctx = (N, N, N) if silent else (0, 0, 0)
    nodes = [(-1, -1)]
    beam = {(0, -1, init_ctx): (0.0, 0)}
    for ci in C:
        # Hidden expansion frontier
        best = dict(beam)
        front = list(beam.items())
        for d in range(extra):
            nf = {}
            tk = topk_by_depth[d]
            for (j, cp, ctx), (sc, nid) in front:
                for dl, j2, c2, ctx2, p in hidden_steps(j, cp, ctx, tk):
                    st = (j2, c2, ctx2)
                    s2 = sc + dl
                    if s2 > best.get(st, (-1e30,))[0]:
                        best[st] = nf[st] = (s2, nid)
            front = list(nf.items())
        nxt = {}
        for (j, cp, ctx), (sc, nid) in best.items():
            if ci == cp or j >= nK:
                continue
            lp_row = row(ctx)[0]
            for s_skip in range(4):
                t = j + s_skip
                if t >= nK:
                    break
                p = (ci + sign * K_pad[t]) % M
                if p >= A:
                    continue
                if any((p - sign * K_pad[j + u]) % M != cp for u in range(s_skip)):
                    continue
                s2 = sc + lp_row[p] + lpri
                st = (t + 1, ci, (ctx[1], ctx[2], p))
                if s2 > nxt.get(st, (-1e30,))[0]:
                    nxt[st] = (s2, (p if p < N else -1, nid))
        if not nxt:
            break
        if len(nxt) > beam_w:
            items = sorted(nxt.items(), key=lambda kv: -kv[1][0])[:beam_w]
        else:
            items = nxt.items()
        beam = {}
        for st, (sc, (p_emit, pnid)) in items:
            if p_emit >= 0:
                nn = len(nodes)
                nodes.append((p_emit, pnid))
                beam[st] = (sc, nn)
            else:
                beam[st] = (sc, pnid)
    best_nid = max(beam.values(), key=lambda v: v[0])[1]
    return _backtrack(nodes, best_nid)


def decode(C, K, sign=-1, construction="KEYSKIP", beam_w=None, lmt14_path=None):
    """Unified Round 58 / C34 decoder interface (C3-compatible)."""
    C_list = [int(x) for x in C]
    K_list = [int(k) for k in K]
    s = int(sign)
    cons = str(construction).upper()
    if cons == "V-TWOLAYER":
        raise ValueError("V-TWOLAYER is excluded as non-identifiable (C13 / Round 58 PREREG)")
    if cons not in CONSTRUCTIONS:
        raise ValueError(f"Unknown construction {cons!r}; expected one of {CONSTRUCTIONS}")

    if cons == "KEYSKIP":
        plain = decode_keyskip(C_list, K_list, sign=s, beam_w=beam_w or 400, max_skip=3)
    elif cons == "V-NULL":
        lm_all, regs, mu, sd, _ = load_panel14(lmt14_path)
        plain = decode_vnull(C_list, K_list, sign=s, lm=_en_lm(lm_all, 0), beam_w=beam_w or 128)
    elif cons == "V-BACK":
        lm_all, regs, mu, sd, _ = load_panel14(lmt14_path)
        plain = decode_vback(C_list, K_list, sign=s, lm=_en_lm(lm_all, 0), beam_w=beam_w or 128)
    elif cons == "V-PREFIX":
        plain = decode_vprefix(C_list, K_list, sign=s)
    elif cons == "V-PRODUCT":
        lm_all, regs, mu, sd, _ = load_panel14(lmt14_path)
        plain = decode_vproduct(C_list, K_list, sign=s, lm=_en_lm(lm_all, 0), beam_w=beam_w or 128)
    elif cons == "V-INTERVAL":
        lm_all, regs, mu, sd, _ = load_panel14(lmt14_path)
        plain = decode_vinterval(C_list, K_list, sign=s, lm=_en_lm(lm_all, 0), beam_w=beam_w or 128)
    elif cons in ("V-DELETE", "V-SILENT"):
        plain = decode_hidden_beam(C_list, K_list, variant=cons, sign=s, beam_w=beam_w or 160)
    else:
        plain = []

    q = _get_quad()
    translit = "".join(gp.IDX_TO_TRANS[p] for p in plain if 0 <= p < N)
    en_score = float(q.score_norm(translit)) if len(translit) >= 4 else -99.0
    lm_all, regs, mu, sd, _ = load_panel14(lmt14_path)
    pmax14, arg14, _ = score_panel(plain, lm_all, mu, sd)
    ioc_n, min_d32, comp_r = r3_stats(plain)
    return {
        "score": en_score,
        "translit": translit,
        "plain_idx": plain,
        "pmax14": pmax14,
        "arg14": arg14,
        "ioc_n": ioc_n,
        "min_distinct_32": min_d32,
        "compress_ratio": comp_r,
        "construction": cons,
    }
