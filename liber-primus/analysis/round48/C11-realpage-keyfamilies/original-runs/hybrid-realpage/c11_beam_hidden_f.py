"""C11 decoder + F-interrupter extension (V-DELETE-F, V-SILENT-F): as c11_beam_hidden.py, but a printed F may be an
unencrypted plaintext F with the key NOT advancing (the solved LP1 pages' interrupter rule).

Original docstring follows.

C11 decoder: exact hidden-step beam for V-DELETE and V-SILENT (and the keyskip control).

decode(C, K, variant) -> {"plain_idx": [...]}

Model (both scored variants share it):
  a plaintext stream p_1..p_T drawn from an interpolated 4-gram LM; a key pointer j; the previous *cipher*
  symbol cp (printed or not). Each plaintext symbol takes key symbols under the strict filter
  (skip K[j] while (p+K[j]) % M == cp), giving cipher symbol c. A step is either
    printed  : c is the next printed rune C[i]                           (p is then fixed by K and the skips)
    hidden   : V-SILENT -> c >= 29 (a silent symbol, never printed)
               V-DELETE -> the rune was deleted (prob DELTA), c unconstrained
The beam is synchronous on printed runes: before each printed rune it may insert up to E hidden steps.
Hypotheses are merged on (j, cp, LM context). Output = plaintext of printed steps (runes < 29 only), which is
exactly the checker's "recoverable plaintext". The LM is trained on repo books that are NOT the C11 dev texts.
"""
import math
import os
import pickle
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import _heavy as H  # noqa: E402
import skipdecode as sk  # noqa: E402

N = 29
DELTA = 0.187
TRAIN_DIR = "data/keys/armada19"
EXCLUDE = {os.path.basename(p) for p in H.DEV_ENGLISH}
CACHE = os.path.join(HERE, ".c11_lm_cache.pkl")
SKIP = 0.813                                  # soft filter (-F variants): a would-be doublet is skipped w.p. SKIP
RHO = 0.5                                     # prior that a plaintext F is left unencrypted
BEAM, EXTRA = 320, 3
TOPK_BY_DEPTH = (4, 3, 2)


def _train():
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    root = H.repo_path(TRAIN_DIR)
    files = sorted(f for f in os.listdir(root) if f.endswith(".txt") and f not in EXCLUDE)
    spaced, plain = [], []
    for f in files[:40]:
        for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", H.read_text(os.path.join(root, f))):
            r = sk.eng_to_idx(m.group().replace("'", ""))
            if r:
                spaced.extend(r); spaced.append(N)
                plain.extend(r)
        if len(plain) > 6_000_000:
            break
    lms = {"plain": _lm(np.array(plain), N), "spaced": _lm(np.array(spaced), N + 1)}
    pickle.dump(lms, open(CACHE, "wb"))
    return lms


def _lm(x, A):
    """Interpolated 4-gram, returned as log-prob table indexed [a*A*A + b*A + c, d] = log P(d | a b c)."""
    def counts(n):
        idx = np.zeros(len(x) - n + 1, dtype=np.int64)
        for k in range(n):
            idx = idx * A + x[k:len(x) - n + 1 + k]
        return np.bincount(idx, minlength=A ** n).astype(np.float64).reshape((A ** (n - 1), A) if n > 1 else (1, A))
    u = counts(1)[0] + 1; p1 = u / u.sum()
    c2 = counts(2); c3 = counts(3); c4 = counts(4)
    def cond(c, lower, add):
        tot = c.sum(1, keepdims=True)
        lam = tot / (tot + add)
        return lam * (c / np.maximum(tot, 1)) + (1 - lam) * lower
    p2 = cond(c2, p1[None, :], 2.0)                                      # [b, d]
    p3 = cond(c3, np.repeat(p2[None], A, 0).reshape(A * A, A), 3.0)      # [a b, d] backs off to [b, d]
    p4 = cond(c4, np.repeat(p3[None], A, 0).reshape(A ** 3, A), 4.0)
    return np.log(p4).astype(np.float32)


_LMS = None


def _ctx(ctx, A):
    a, b, c = ctx
    return (a * A + b) * A + c


def decode(C, K, variant):
    global _LMS
    if variant.startswith("KEYSKIP"):
        return {"plain_idx": list(sk.beam_decode(list(C), [k % N for k in K], sign=-1, o=0, beam_w=400, max_skip=3)["plain_idx"])}
    interrupt = variant.endswith("-F")
    variant = variant[:-2] if interrupt else variant
    if variant not in ("V-DELETE", "V-SILENT"):
        return {"plain_idx": []}
    if _LMS is None:
        _LMS = _train()
    silent = variant == "V-SILENT"
    M = 36 if silent else N
    A = N + 1 if silent else N                   # plaintext alphabet (V-SILENT: 29 runes + word space)
    LM = _LMS["spaced" if silent else "plain"]
    K = list(K) + [0] * 8
    nK = len(K) - 8
    lhid = 0.0 if silent else math.log(DELTA)    # silent steps are already priced by the key; deletion is not
    lpri = 0.0 if silent else math.log(1 - DELTA)
    P = np.arange(A)

    def hidden(j, cp, ctx, topk):
        """Top-k hidden steps from (j, cp, ctx): returns [(dlogp, j', cp', ctx', p)]."""
        if j >= nK:
            return []
        lp = LM[_ctx(ctx, A)]
        c = (P + K[j]) % M
        jj = np.full(A, j + 1)
        clash = np.nonzero(c == cp)[0]
        for p in clash:                          # strict filter: skip key symbols for this p
            t = j + 1
            while (p + K[t]) % M == cp and t < nK:
                t += 1
            c[p] = (p + K[t]) % M; jj[p] = t + 1
        ok = c >= N if silent else np.ones(A, bool)
        cand = np.nonzero(ok)[0]
        if len(cand) == 0:
            return []
        cand = cand[np.argsort(-lp[cand])[:topk]]
        return [(float(lp[p]) + lhid, int(jj[p]), int(c[p]), (ctx[1], ctx[2], int(p)), int(p)) for p in cand]

    def printed(j, cp, ctx, ci):
        """All ways the next plaintext symbol prints as cipher rune ci: [(dlogp, j', ctx', p)]."""
        out = []
        lp = LM[_ctx(ctx, A)]
        for s in range(0, 4):
            if j + s >= nK:
                break
            p = (ci - K[j + s]) % M
            if p >= A:
                continue
            if any((p + K[j + t]) % M != cp for t in range(s)):
                continue                          # skips only happen on clashes with cp
            cost = s * math.log(SKIP) if interrupt else 0.0
            if ci == cp:
                if not interrupt:
                    continue                      # strict filter: a printed rune never repeats cp
                cost += math.log(1 - SKIP)        # soft filter: the would-be doublet was kept
            out.append((float(lp[p]) + lpri + cost + (math.log(1 - RHO) if interrupt and p == 0 else 0.0),
                        j + s + 1, (ctx[1], ctx[2], int(p)), int(p)))
        if interrupt and ci == 0:                 # unencrypted plaintext F: key pointer does not move
            out.append((float(lp[0]) + lpri + math.log(RHO), j, (ctx[1], ctx[2], 0), 0))
        return out

    start = (A - 1, A - 1, A - 1) if silent else (0, 0, 0)
    beam = {(0, -1, start): (0.0, [])}
    for ci in C:
        new = {}
        for (j, cp, ctx), (sc, out) in beam.items():
            frontier = [(sc, j, cp, ctx)]
            for depth in range(EXTRA + 1):
                nxt = []
                for (s0, j0, cp0, ctx0) in frontier:
                    for dl, j1, ctx1, p in printed(j0, cp0, ctx0, ci):
                        key = (j1, ci, ctx1)
                        tot = s0 + dl
                        if key not in new or new[key][0] < tot:
                            new[key] = (tot, out + ([p] if p < N else []))
                    if depth < EXTRA:
                        for dl, j1, cp1, ctx1, p in hidden(j0, cp0, ctx0, TOPK_BY_DEPTH[depth]):
                            nxt.append((s0 + dl, j1, cp1, ctx1))
                frontier = nxt
        if not new:
            break
        beam = dict(sorted(new.items(), key=lambda kv: -kv[1][0])[:BEAM])
    best = max(beam.values(), key=lambda v: v[0]) if beam else (0, [])
    return {"plain_idx": best[1]}
