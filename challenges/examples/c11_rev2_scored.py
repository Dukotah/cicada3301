"""(Scored copy for the derived-key re-decode: identical to c11_beam_hidden_rev2 except decode() also returns "score".)

C11 decoder: exact hidden-step beam for V-DELETE and V-SILENT (and the keyskip control).

decode(C, K, variant) -> {"plain_idx": [...]}

Model (both scored variants share it):
  a plaintext stream p_1..p_T drawn from an interpolated 4-gram LM; a key pointer j; the previous *cipher*
  symbol cp (printed or not). Each plaintext symbol takes key symbols under the strict filter
  (skip K[j] while (p+K[j]) % M == cp), giving cipher symbol c. A step is either
    printed  : c is the next printed rune C[i]                           (p is then fixed by K and the skips)
    hidden   : V-SILENT -> c >= 29 (a silent symbol, never printed)
               V-DELETE -> the rune was deleted (prob DELTA), c unconstrained
The beam is synchronous on printed runes: before each printed rune it may insert up to EXTRA hidden steps.
Hypotheses are merged on (j, cp, LM context). Output = plaintext of printed steps (runes < 29 only), which is
exactly the checker's "recoverable plaintext".

LM training data: the seven books in TRAIN_FILES (liber-primus/data/keys/armada19, about 6.8 M runes). None of
them is a C11 dev text (asserted at load). If the held-out text is one of them, the score is inflated: retrain on
a disjoint list. The LM is rebuilt in memory on the first call (about 4 s); nothing is written to disk.

Revision 2 (hardening, same model): explicit training list, no pickle cache, memoised hidden steps, de-duplicated
hidden-step frontier, linked-list output paths (no per-candidate list copies).
"""
import math
import os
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
TRAIN_FILES = ("aesop_fables.txt", "arabian_nights_burton_v1.txt", "arabian_nights_lane.txt",
               "aristotle_nicomachean_ethics.txt", "bacon_novum_organum.txt", "bhagavad_gita_arnold.txt",
               "bible_douay_rheims.txt")
ORDER = 4                                     # LM order (context = ORDER - 1 symbols)
BEAM, EXTRA = 320, 3
TOPK_BY_DEPTH = (4, 3, 2)


def _train():
    dev = {os.path.basename(p) for p in H.DEV_ENGLISH}
    assert not dev & set(TRAIN_FILES), "LM training set overlaps the C11 dev texts"
    root = H.repo_path(TRAIN_DIR)
    spaced, plain = [], []
    for f in TRAIN_FILES:
        for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", H.read_text(os.path.join(root, f))):
            r = sk.eng_to_idx(m.group().replace("'", ""))
            if r:
                spaced.extend(r); spaced.append(N)
                plain.extend(r)
    return {"plain": _lm(np.array(plain), N, ORDER), "spaced": _lm(np.array(spaced), N + 1, ORDER)}


def _lm(x, A, order):
    """Interpolated n-gram, returned as a log-prob table indexed [context as base-A number, d] = log P(d | context).
    Order 4 is the table the submitted decoder used (identical arithmetic)."""
    def counts(n):
        idx = np.zeros(len(x) - n + 1, dtype=np.int64)
        for k in range(n):
            idx = idx * A + x[k:len(x) - n + 1 + k]
        return np.bincount(idx, minlength=A ** n).astype(np.float64).reshape((A ** (n - 1), A) if n > 1 else (1, A))
    u = counts(1)[0] + 1
    p = (u / u.sum())[None, :]
    for n in range(2, order + 1):
        c = counts(n)
        lower = np.repeat(p[None], A, 0).reshape(A ** (n - 1), A)          # [a rest, d] backs off to [rest, d]
        tot = c.sum(1, keepdims=True)
        lam = tot / (tot + float(n))
        p = lam * (c / np.maximum(tot, 1)) + (1 - lam) * lower
    return np.log(p).astype(np.float32)


_LMS = None


def decode(C, K, variant):
    global _LMS
    if variant.startswith("KEYSKIP"):
        return {"plain_idx": list(sk.beam_decode(list(C), [k % N for k in K], sign=-1, o=0, beam_w=400, max_skip=3)["plain_idx"])}
    if variant not in ("V-DELETE", "V-SILENT"):
        return {"plain_idx": []}
    if _LMS is None:
        _LMS = _train()
    silent = variant == "V-SILENT"
    M = 36 if silent else N
    A = N + 1 if silent else N                   # plaintext alphabet (V-SILENT: 29 runes + word space)
    LM = _LMS["spaced" if silent else "plain"]
    K = [int(k) for k in K] + [0] * 8
    nK = len(K) - 8
    lhid = 0.0 if silent else math.log(DELTA)    # silent steps are already priced by the key; deletion is not
    lpri = 0.0 if silent else math.log(1 - DELTA)
    rows = {}

    def row(ctx):
        """(log-probs as a list, symbols in descending log-prob order) for an LM context, cached."""
        i = 0
        for s in ctx:
            i = i * A + s
        r = rows.get(i)
        if r is None:
            a = LM[i]
            r = rows[i] = (a.tolist(), np.argsort(-a, kind="stable").tolist())
        return r

    def hidden(j, cp, ctx, topk):
        """Top-k (by LM) hidden steps from (j, cp, ctx): [(dlogp, j', cp', ctx', p)]."""
        if j >= nK:
            return []
        lp, order = row(ctx)
        out, kj = [], K[j]
        for p in order:
            c, t = (p + kj) % M, j
            if c == cp:                          # strict filter: skip key symbols for this p
                t = j + 1
                while (p + K[t]) % M == cp and t < nK:
                    t += 1
                c = (p + K[t]) % M
            if silent and c < N:
                continue
            out.append((lp[p] + lhid, t + 1, c, ctx[1:] + (p,), p))
            if len(out) == topk:
                break
        return out

    def printed(j, cp, ctx, ci):
        """All ways the next plaintext symbol prints as cipher rune ci: [(dlogp, j', ctx', p)]."""
        if ci == cp:                             # strict filter: a printed rune never repeats cp
            return []
        lp = row(ctx)[0]
        out = []
        for s in range(4):
            if j + s >= nK:
                break
            p = (ci - K[j + s]) % M
            if p >= A:
                continue
            if any((p + K[j + t]) % M != cp for t in range(s)):
                continue                          # skips only happen on clashes with cp
            out.append((lp[p] + lpri, j + s + 1, ctx[1:] + (p,), p))
        return out

    start = ((A - 1) if silent else 0,) * (ORDER - 1)
    beam = {(0, -1, start): (0.0, None)}          # path = linked list (p, parent) of printed runes < N
    dead = False
    for ci in C:
        new, hmemo = {}, {}
        for (j, cp, ctx), (sc, path) in beam.items():
            frontier = {(j, cp, ctx): sc}
            for depth in range(EXTRA + 1):
                nxt = {}
                for (j0, cp0, ctx0), s0 in frontier.items():
                    for dl, j1, ctx1, p in printed(j0, cp0, ctx0, ci):
                        key = (j1, ci, ctx1)
                        tot = s0 + dl
                        cur = new.get(key)
                        if cur is None or cur[0] < tot:
                            new[key] = (tot, (p, path) if p < N else path)
                    if depth < EXTRA:
                        hk = (j0, cp0, ctx0, depth)
                        hs = hmemo.get(hk)
                        if hs is None:
                            hs = hmemo[hk] = hidden(j0, cp0, ctx0, TOPK_BY_DEPTH[depth])
                        for dl, j1, cp1, ctx1, p in hs:
                            k2, v = (j1, cp1, ctx1), s0 + dl
                            if v > nxt.get(k2, -math.inf):
                                nxt[k2] = v
                frontier = nxt
        if not new:
            dead = True                          # no beam path explains this cipher rune under this key
            break
        beam = dict(sorted(new.items(), key=lambda kv: -kv[1][0])[:BEAM])
    best = max(beam.values(), key=lambda v: v[0]) if beam else (-99.0 * max(1, len(C)), None)
    path = best[1]
    out = []
    while path is not None:
        out.append(path[0]); path = path[1]
    # Fix 2026-12-01: a dead beam used to score its partial path over the full len(C) (exactly 0.0 when it died on
    # the first rune), i.e. better than any full decode. A key that cannot explain C now gets the no-beam floor.
    score = -99.0 if dead else best[0] / max(1, len(C))                     # scored copy: per-rune log-likelihood
    return {"plain_idx": out[::-1], "score": score, "dead": dead}
