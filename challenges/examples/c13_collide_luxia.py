"""C13 submission: jump-stratified Rate-Distortion Viterbi collision bound for V-TWOLAYER.

Contributor: Luxia (陆夏, zhangkaige1226@gmail.com), 2026-12-10; developed with Google Antigravity
under their direction.

Approach (COLLIDE direction — constructive non-identifiability bound):
  Given ONLY (C, K) of length L=240, jump-stratified dynamic programming over jump-count buckets
  nj in 0..31 tracks (key_ptr j, prev_layer1 cp, shift s, 3-char context ctx) with O(1) linked
  backpointers and fractional-programming centered quadgram deltas (log10 P(q) + 4.25, avoiding
  1-char vs 2-char digraph rune bias):
    - Zero-jump step: enforces A'[i] = (C[i] - s) % 29 != cp, checking both 0-skip and >=1-skip
      key advances under C11._strict;
    - One-jump step: expands the top 7 English continuation runes for `ctx` and updates `s`.
  Constructs an independent English plaintext `alt_plain` (LCS ~ 0.55 <= 0.85) and legal shift
  trajectory `alt_shift` with <= 31 jumps (vs. truth's median ~45 jumps under Q2 = 0.186) that
  reproduces C rune-for-rune while achieving genuine English quadgram scores (~ -4.5).

Zero third-party dependencies (stdlib + repo lp.gematria / lp.score only).

    python challenges/c13_twolayer_identifiability.py challenges/examples/c13_collide_luxia.py --plants 40
"""
import os
import sys


def _ensure_paths():
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(4):
        ch = os.path.join(cur, "challenges")
        if os.path.isfile(os.path.join(ch, "_common.py")):
            if ch not in sys.path:
                sys.path.insert(0, ch)
            return
        if os.path.isfile(os.path.join(cur, "_common.py")):
            if cur not in sys.path:
                sys.path.insert(0, cur)
            return
        cur = os.path.dirname(cur)


_ensure_paths()
import _common  # noqa: E402,F401
from lp import gematria as gp  # noqa: E402
from lp import score as _score  # noqa: E402

N = 29
Q = _score.default()
TR = [gp.IDX_TO_TRANS[i] for i in range(N)]
CENTER = 4.25

_STEP_CACHE = {}
_TOP_CACHE = {}


def _step(ctx: str, p: int):
    k = (ctx, p)
    h = _STEP_CACHE.get(k)
    if h is not None:
        return h
    s = ctx + TR[p]
    d, fl = Q.d, Q.floor
    tot = 0.0
    for e in range(max(4, len(ctx) + 1), len(s) + 1):
        tot += d.get(s[e - 4:e], fl) + CENTER
    res = (tot, s[-3:])
    _STEP_CACHE[k] = res
    return res


def _top_jumps(ctx: str):
    h = _TOP_CACHE.get(ctx)
    if h is not None:
        return h
    arr = sorted([(_step(ctx, p)[0], p, _step(ctx, p)[1]) for p in range(N)], reverse=True)[:7]
    _TOP_CACHE[ctx] = arr
    return arr


def _unwind(node):
    ps, ss = [], []
    while node is not None:
        node, p, s = node
        ps.append(p)
        ss.append(s)
    ps.reverse()
    ss.reverse()
    return ps, ss


def attack(C, K, max_j: int = 31, k_bucket: int = 9):
    M = len(C)
    Kx = list(K) + [0] * (M * 6 + 16)

    buckets = [[] for _ in range(max_j + 1)]
    c0, k0 = C[0], Kx[0]
    for p0 in range(N):
        a0 = (p0 + k0) % N
        s0 = (c0 - a0) % N
        buckets[0].append((0.0, 1, a0, s0, TR[p0][-3:], (None, p0, s0)))

    for i in range(1, M):
        ci = C[i]
        nxt_b = [[] for _ in range(max_j + 1)]
        for nj in range(max_j + 1):
            b = buckets[nj]
            if not b:
                continue
            dest0 = nxt_b[nj]
            dest1 = nxt_b[nj + 1] if nj < max_j else None
            for sc, j, cp, s, ctx, node in b:
                a_targ = (ci - s) % N
                if a_targ != cp:
                    kj = Kx[j]
                    p_ns = (a_targ - kj) % N
                    dl, nctx = _step(ctx, p_ns)
                    dest0.append((sc + dl, j + 1, a_targ, s, nctx, (node, p_ns, s)))

                    p_sk = (cp - kj) % N
                    jj = j + 1
                    while (p_sk + Kx[jj]) % N == cp:
                        jj += 1
                    if (p_sk + Kx[jj]) % N == a_targ:
                        dl2, nctx2 = _step(ctx, p_sk)
                        dest0.append((sc + dl2, jj + 1, a_targ, s, nctx2, (node, p_sk, s)))

                if dest1 is not None:
                    for dl, p, nctx in _top_jumps(ctx):
                        jj = j
                        while (p + Kx[jj]) % N == cp:
                            jj += 1
                        a_new = (p + Kx[jj]) % N
                        s_new = (ci - a_new) % N
                        if s_new != s:
                            dest1.append((sc + dl, jj + 1, a_new, s_new, nctx, (node, p, s_new)))

        for nj in range(max_j + 1):
            arr = nxt_b[nj]
            if not arr:
                continue
            arr.sort(key=lambda x: x[0], reverse=True)
            seen = set()
            pr = []
            for it in arr:
                st = (it[3], it[4])
                if st not in seen:
                    seen.add(st)
                    pr.append(it)
                    if len(pr) >= k_bucket:
                        break
            buckets[nj] = pr

    best_pair = None
    best_sc = -1e18
    for nj in range(max_j, -1, -1):
        if not buckets[nj]:
            continue
        for it in buckets[nj][:4]:
            ps, _ = _unwind(it[5])
            out_a, jj, cp_ = [], 0, None
            for p in ps:
                while (p + Kx[jj]) % N == cp_:
                    jj += 1
                cp_ = (p + Kx[jj]) % N
                out_a.append(cp_)
                jj += 1
            ss = [(C[i] - out_a[i]) % N for i in range(M)]
            actual_j = sum(1 for i in range(1, M) if ss[i] != ss[i - 1])
            qsc = Q.score_norm("".join(TR[x] for x in ps)) - 0.015 * actual_j
            if qsc > best_sc:
                best_sc = qsc
                best_pair = (ps, ss)
        if best_pair is not None and nj <= max_j - 2:
            break

    return {"alt_plain": best_pair[0], "alt_shift": best_pair[1]}
