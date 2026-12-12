"""Lane 41 — V-SILENT decoded properly: the difference alphabet is 30 symbols, not 29.

Lane 40's decoder scored the true drift path at about -3.31 nats per printed rune, which is what a
*random* path scores (log(1/29) = -3.37): the correct path was being scored as noise.  The cause is not
the DP.  Lane 40 built its objective as

    d = (p_i - p_{i-1}) mod 29

with the plaintext drawn from 0..29, because V-SILENT's plaintext alphabet needs a word space at 29.
Reducing mod 29 sends the word space to 0, where it collides with the rune that already has index 0, so
every difference that touches a word boundary is corrupted, and about 20% of positions are word
boundaries.  The English difference distribution then looks almost uniform and the model has no power.

The fix is one modulus: the plaintext alphabet here is 0..29, so differences must be taken mod 30.
That is the whole difference between this file and lane 40, and it changes the answer.

Objective, with everything fixed by the construction and nothing fitted:

    score = sum_i [ log D_{s_i + 1}( (p_i - p_{i-1}) mod 30 ) + s_i * log q ]

where `D_k(x) = P(P[t+k] - P[t] = x mod 30)` measured on an English stream and `q = 7/36` is the
probability that a position is invisible (c = (p + K) mod 36 >= 29).

Additionally the prior is not flat: at a hidden position the key symbol K[j'] is *known to the decoder*,
and the probability that the position is invisible depends strongly on it,

    q(K) = sum over plaintext p of  P_english(p) * [ (p + K) mod 36 >= 29 ],

which ranges from about 0.02 at K = 35 to about 0.9 at K = 29.  Using 7/36 for all of them is a second,
smaller mis-specification; `use_qK` switches between the flat and the per-key prior so the difference is
measured rather than assumed.

Usage: py -3 lane_silent_dp3.py plants | oracle | corpus
"""
import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_silent_dp as L40           # noqa: E402  (encipher, plaintext, masks)
import lane_continuous2 as lc          # noqa: E402
import lane_diffchain as DC            # noqa: E402
import lane_twolayer as L33            # noqa: E402

NAL = 30                    # plaintext alphabet: runes 0..28 and the word space at 29
M = 36                      # V-SILENT works mod 36
WORD = 29
MAXGAP = 6
BIG = -1e9
KMAX = MAXGAP + 1
QFLAT = 7.0 / 36.0


def marginal_diffs(train, kmax=KMAX, nal=NAL):
    """log D_k over the 30-symbol plaintext alphabet.

    Alpha 0.5 keeps an unseen difference finite; with 60k runes and 30 bins, D_1 has ~2000 counts per
    bin and D_7 still ~200, so the smoothing is a safety net rather than a modelling choice.
    """
    alpha = 0.5
    n = len(train)
    out = []
    for k in range(1, kmax + 1):
        hist = [0] * nal
        for t in range(n - k):
            hist[(train[t + k] - train[t]) % nal] += 1
        tot = sum(hist)
        out.append([math.log((c + alpha) / (tot + alpha * nal)) for c in hist])
    return np.array(out)


def unigram(train, nal=NAL):
    hist = [0] * nal
    for x in train:
        hist[x % nal] += 1
    tot = sum(hist)
    return [c / tot for c in hist]


def q_per_key(uni, m=M, nal=NAL):
    """q(K) = P(the position is invisible | its key symbol is K), marginalising over English unigram."""
    out = []
    for K in range(m):
        out.append(sum(uni[p] for p in range(nal) if (p + K) % m >= 29))
    return out


def decode(C, K, lpk, use_qK=None, maxgap=MAXGAP, nal=NAL):
    """DP over the absolute key drift with the marginalised objective.

    State sk = j - i: key symbols consumed beyond one per printed rune.  Transition sk_cur =
    sk_prev + s, where s invisible positions sit between two printed runes; the plaintext advanced
    s + 1 English steps and the term is lpk[s][diff] plus the log prior of those s invisible positions.
    The prior is `s * log q` when `use_qK` is None and `sum of log q(K[j'])` over the hidden positions
    otherwise; the latter is exact given K and costs no fitted parameter either.
    """
    n = len(C)
    smax = min(len(K) - n - maxgap - 1, int(0.45 * n) + 40)
    if smax < 8:
        return None, None, None
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    idx_all = np.arange(n)[:, None] + np.arange(smax + 1)[None, :]
    inkey = idx_all < Kln
    kk = np.where(inkey, Karr[np.minimum(idx_all, Kln - 1)], 0)
    p_all = (Ca[:, None] - kk) % M
    ok_all = (inkey & (p_all <= WORD)).astype(float)
    # log-prior of a hidden position, by that position's key symbol
    if use_qK is None:
        hid = np.full((n, smax + 1), math.log(QFLAT))
    else:
        lq = np.array([math.log(max(use_qK[int(k)], 1e-9)) for k in range(M)])
        hid = lq[kk] * inkey

    # cumulative hidden prior for a gap: log q at the s positions j = i + sk - s .. i + sk - 1
    cums = np.zeros((n, smax + 2))
    for i in range(n):
        cums[i, 1:] = np.cumsum(hid[i])

    prev = np.where(ok_all[0] > 0, 0.0, BIG)
    back = np.zeros((n, smax + 1), dtype=np.int8)
    for i in range(1, n):
        p, ok = p_all[i], ok_all[i]
        best = np.full(smax + 1, BIG)
        arg = np.zeros(smax + 1, dtype=np.int8)
        for s in range(maxgap + 1):
            if s > smax:
                break
            src = np.full(smax + 1, BIG)
            src[s:] = prev[:smax + 1 - s]
            pprev = np.zeros(smax + 1, dtype=np.int64)
            pprev[s:] = p_all[i - 1][:smax + 1 - s]
            d = (p - pprev) % nal
            # hidden positions are j' = i + sk - s .. i + sk - 1 for state sk; on the shifted vector
            # the state is at index sk, so take the window ending one below the current state
            hprior = np.zeros(smax + 1)
            if s > 0:
                idxq = np.arange(s + 1, smax + 2)
                hprior = cums[i][idxq - 1] - cums[i][np.maximum(idxq - 1 - s, 0)]
                tmp = np.zeros(smax + 1)
                tmp[s:] = hprior[:smax + 1 - s]
                hprior = tmp
            cand = src + lpk[s][d] + hprior
            m = cand > best
            best = np.where(m, cand, best)
            arg = np.where(m, s, arg)
        prev = np.where(ok > 0, best, BIG)
        back[i] = arg
    end = int(np.argmax(prev))
    if prev[end] <= BIG / 2:
        return None, None, None
    path = [0] * n
    sk = end
    for i in range(n - 1, -1, -1):
        path[i] = sk
        if i > 0:
            sk -= int(back[i][sk])
            if sk < 0:
                sk = 0
    out = [(int(C[i]) - int(Karr[i + path[i]])) % M if i + path[i] < Kln else WORD
           for i in range(n)]
    return out, float(prev[end]), path


def recovery(stream, ptrue):
    vis = [x for x in stream if x <= WORD]
    truth = ptrue[:len(vis)]
    return sum(1 for a, b in zip(vis, truth) if a == b) / max(1, len(truth))


def state_recovery(path, jpath):
    true_sk = [j - i for i, j in enumerate(jpath)]
    offs = {}
    for a, b in zip(path, true_sk):
        offs[b - a] = offs.get(b - a, 0) + 1
    c = max(offs, key=offs.get)
    return sum(1 for a, b in zip(path, true_sk) if b - a == c) / len(path), c


def score_path(C, K, path, lpk, use_qK=None, nal=NAL):
    n = len(C)
    Karr = np.array(K)
    tot = 0.0
    pm1 = (C[0] - Karr[0 + path[0]]) % M
    if pm1 > WORD:
        return -np.inf
    for i in range(1, n):
        p = (C[i] - Karr[i + path[i]]) % M
        if p > WORD:
            return -np.inf
        s = path[i] - path[i - 1]
        if s < 0 or s > MAXGAP:
            return -np.inf
        tot += lpk[s][(p - pm1) % nal]
        for t in range(1, s + 1):
            Kt = Karr[i + path[i] - t]
            tot += math.log(QFLAT) if use_qK is None else math.log(max(use_qK[int(Kt)], 1e-9))
        pm1 = p
    return tot


def _train(n=80000):
    """Training stream: English WITH word spaces, from an offset disjoint from the plants' range.

    The first version trained on `L33.english`, a stream of runes 0..28 with no spaces at all, while
    the plaintext of this construction carries a word space every ~5 runes, so about a fifth of the
    positions had a symbol the model had never seen in a difference.  On the true path the objective
    then sat at -3.87 nats per rune, *below* uniform (-3.40), which is the signature of a model that
    describes a different stream than the one being decoded.
    """
    rng = random.Random("lane41b|train")
    train = L40.plaintext(n, rng)
    return train, marginal_diffs(train), unigram(train)


def plants(nplants=3, n=600, reps=2):
    train, lpk, uni = _train()
    qk = q_per_key(uni)
    print(f"q(K) ranges {min(qk):.3f} .. {max(qk):.3f} over K = 0..35 (flat model uses {QFLAT:.3f})")
    print(f"plant {n}; chance 1/30 = 0.033")
    print(f"{'plant':>5} {'printed':>7} {'prior':>7} {'text rec':>8} {'state rec':>9} {'oracle':>8}")
    rng = random.Random("lane41b")
    for pi in range(nplants):
        P = L40.plaintext(n, rng)
        K = [rng.randrange(M) for _ in range(8 * n)]
        C, jpath, ptrue = L40.encipher(P, K)
        true_sk = [j - i for i, j in enumerate(jpath)]
        for label, q in (("flat", None), ("q(K)", qk)):
            st, sc, path = decode(C, K, lpk, use_qK=q)
            if st is None:
                print(f"{pi:5d} {len(C):7d} {label:>7} decode failed")
                continue
            trec = recovery(st, ptrue)
            srec, _ = state_recovery(path, jpath)
            tv = score_path(C, K, true_sk, lpk, use_qK=q)
            mark = "TRUE" if tv > sc else f"{(sc - tv):+.0f}"
            print(f"{pi:5d} {len(C):7d} {label:>7} {trec:8.3f} {srec:9.3f} {mark:>8}")
    return 0


def oracle(nplants=2, n=600):
    """Does the objective prefer the true path, and by how much per rune?"""
    train, lpk, uni = _train()
    qk = q_per_key(uni)
    rng = random.Random("lane41b")
    for pi in range(nplants):
        P = L40.plaintext(n, rng)
        K = [rng.randrange(M) for _ in range(8 * n)]
        C, jpath, ptrue = L40.encipher(P, K)
        true_sk = [j - i for i, j in enumerate(jpath)]
        print(f"plant {pi}: {len(C)} printed runes, true drift {true_sk[-1]}")
        for label, q in (("flat", None), ("q(K)", qk)):
            st, sc, path = decode(C, K, lpk, use_qK=q)
            tv = score_path(C, K, true_sk, lpk, use_qK=q)
            d = tv - sc
            print(f"  {label:>5}: true {tv:9.1f}  decoded {sc:9.1f}  margin {d:+8.1f} "
                  f"({d / len(C):+.3f}/rune)")
    return 0


def corpus():
    train, lpk, uni = _train()
    qk = q_per_key(uni)
    ord2 = DC.fit_chain(train, 2)
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    rng = random.Random("lane41b|lp2")
    print(f"corpus {n} printed runes")
    for label, q in (("flat", None), ("q(K)", qk)):
        nulls = []
        for _ in range(4):
            W = [rng.randrange(M) for _ in range(8 * n)]
            stw, _, _ = decode(seq, W, lpk, use_qK=q)
            nulls.append(ord2([x if x <= WORD else WORD for x in stw]) if stw else BIG)
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        rows = []
        for name, K in L40.SW_ladders(n):
            st, sc, _ = decode(seq, K, lpk, use_qK=q)
            if st is None:
                continue
            good = ord2([x if x <= WORD else WORD for x in st])
            rows.append((good, name))
            print(f"  {label:>5} {name:>14} score {good:8.3f} z {(good - mu) / sd:+.2f}")
        rows.sort(reverse=True)
        print(f"{label}: null {mu:.3f}+-{sd:.3f}, best "
              f"{rows[0][1] + ' at %.3f' % rows[0][0] if rows else '-'}")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    if mode == "plants":
        return plants()
    if mode == "oracle":
        return oracle()
    return corpus()


if __name__ == "__main__":
    sys.exit(main())
