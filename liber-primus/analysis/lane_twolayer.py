"""Lane 33 — V-TWOLAYER: the second layer is a per-segment Caesar constant, and that is the bound.

Upstream's C13 asks whether V-TWOLAYER is readable at all from 240 runes, and left it at
0/40 with a diagnostic status. c11_alt_constructions.py defines it exactly:

    A   = strict-filtered keyskip cipher of the plaintext under key K   (A_i != A_{i-1})
    s   = a shift that jumps to a new value with probability Q2 = 0.186 per rune
    C_i = (A_i + s_i) mod 29

The observation that decides the question is an algebraic one, and it is L2c of lane 31 in a
different coordinate: because the shift enters additively and the printed stream is the only
thing we see, unshifting by a wrong constant s' gives

    A'_i = (C_i - s') mod 29 = (A_i + (s_i - s')) mod 29

and since the plaintext is recovered as p_i = (A_i - K[j_i]) mod 29 with the same key index,
a wrong shift adds the SAME constant to every plaintext rune of that segment:

    p'_i = (p_i + delta) mod 29,      delta = s_i - s'

So V-TWOLAYER does not hide the plaintext behind a decoding problem, it hides it behind a
**per-segment Caesar ambiguity**. The number of ambiguities is the number of segments, i.e.
Q2 * n. At Q2 = 0.186 and n = 12 956 that is ~2 400 independent 29-way choices.

That turns C13 from a decoder question into a power question, which is measurable: how many
runes must a segment have before an English model pins its Caesar constant? This lane measures
that curve with an ORACLE that is more generous than any real decoder -- the true key index
trajectory is handed over -- so a negative result here is a bound on every decoder, not on
this one.

Usage: py -3 lane_twolayer.py            # full sweep
       py -3 lane_twolayer.py quick      # one q2 only
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc  # noqa: E402
import skipdecode as sk        # noqa: E402

N = 29
Q2 = 0.186


# ---------------------------------------------------------------- English in rune space
def english(n, off=0):
    txt = open(os.path.join(lc.LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read()
    txt = txt[off:off + 12 * n + 40000]
    idx = sk.eng_to_idx(txt)
    if len(idx) < n:
        raise SystemExit(f"english stream too short: {len(idx)} < {n}")
    return idx[:n]


def train_trigram(train, alpha=0.1):
    """Add-alpha trigram model over rune indices: (counts, context totals)."""
    counts, ctx = {}, {}
    for i in range(2, len(train)):
        k = (train[i - 2], train[i - 1])
        ctx[k] = ctx.get(k, 0) + 1
        counts[(k, train[i])] = counts.get((k, train[i]), 0) + 1
    return counts, ctx, alpha


def score_seq(model, seq):
    """Mean log-probability per rune of `seq` under the trigram model."""
    counts, ctx, alpha = model
    if len(seq) < 3:
        return -50.0
    tot = 0.0
    for i in range(2, len(seq)):
        k = (seq[i - 2], seq[i - 1])
        c = ctx.get(k, 0)
        tot += math.log((counts.get((k, seq[i]), 0) + alpha) / (c + alpha * N))
    return tot / (len(seq) - 2)


# ---------------------------------------------------------------- the construction
def strict_encode(P, K, mod=N):
    """Upstream's strict filter: skip key symbols until the cipher symbol differs."""
    out, jpath, j, cp = [], [], 0, None
    for p in P:
        while (p + K[j]) % mod == cp:
            j += 1
        cp = (p + K[j]) % mod
        out.append(cp)
        jpath.append(j)
        j += 1
    return out, jpath


def plant(P, K, q2, rng):
    A, jpath = strict_encode(P, K)
    s, shift, C = rng.randrange(N), [], []
    for a in A:
        if rng.random() < q2:
            s = (s + rng.randrange(1, N)) % N
        shift.append(s)
        C.append((a + s) % N)
    return C, shift, jpath


def segments(shift):
    out, start = [], 0
    for i in range(1, len(shift)):
        if shift[i] != shift[i - 1]:
            out.append((start, i))
            start = i
    out.append((start, len(shift)))
    return out


# ---------------------------------------------------------------- oracle power curve
def segment_lookup(P, K, C, shift, jpath, model, expect=0):
    """For each true segment, can an English model pick the right Caesar constant?

    Oracle: the true key index trajectory is given, and the candidate decodes are built as
    p + delta, which is exactly what unshifting by a wrong constant yields.  Returns, per
    segment, (length, delta_correct?).
    """
    A = [(C[i] - shift[i]) % N for i in range(len(C))]
    # sanity: A must be the strict-filtered stream, and p = A - K[j] must be the plaintext
    p = [(A[i] - K[jpath[i]]) % N for i in range(len(A))]
    if p != list(P):
        raise SystemExit("plant check failed: A - K[j] != plaintext")

    out = []
    for (a, b) in segments(shift):
        L = b - a
        scores = [score_seq(model, [(p[i] + d) % N for i in range(a, b)]) for d in range(N)]
        best = max(scores)
        winners = [d for d in range(N) if scores[d] == best]
        # a tie is not a win: on a 1- or 2-rune segment every candidate scores the same and
        # `argmax` returns 0, which used to be counted as "the true constant was found".
        # That artefact alone produced the perfect score at lengths 1 and 2 in the first run.
        ok = (len(winners) == 1 and winners[0] == expect and L >= 3)
        out.append((L, ok, winners[0], len(winners)))
    return out


# ---------------------------------------------------------------- main
def run(q2, n=240, plants=6, seed=0, plain="english", delta0=0):
    """plain: 'english' | 'uniform' | 'caesar' (English shifted by delta0 before planting).

    'uniform' is the control that matters: if the instrument reports anything above the
    1/29 chance level on a uniform plaintext, it is finding structure that is not there.
    'caesar' proves the instrument follows English rather than delta = 0: with a globally
    shifted plaintext the winning delta must be -delta0, and the recovered text must be the
    English one.
    """
    rng = random.Random(f"lane33|{q2}|{seed}|{plain}|{delta0}")
    expect = (-delta0) % N
    K_train = english(240000, off=200000)
    model = train_trigram(K_train)

    segs_total, segs_ok, rune_total, rune_ok = 0, 0, 0, 0
    len_acc = {}
    ds = []
    for t in range(plants):
        base = english(n, off=rng.randrange(0, 120000))
        if plain == "uniform":
            P = [rng.randrange(N) for _ in range(n)]
        elif plain == "caesar":
            P = [(x + delta0) % N for x in base]
        else:
            P = base
        K = [rng.randrange(N) for _ in range(6 * n)]
        C, shift, jpath = plant(P, K, q2, rng)
        res = segment_lookup(P, K, C, shift, jpath, model, expect=expect)
        for (L, ok, d, nw) in res:
            segs_total += 1
            segs_ok += 1 if ok else 0
            rune_total += L
            rune_ok += L if ok else 0
            ds.append(d)
            b = min(L, 60)
            a = len_acc.setdefault(b, [0, 0])
            a[0] += 1 if ok else 0
            a[1] += 1
    return segs_total, segs_ok, rune_total, rune_ok, len_acc, ds


def controls():
    """The two controls, at the fitted rate, next to the English arm."""
    print(f"{'arm':>22} {'segs':>5} {'segs ok':>8} {'rune acc':>9}")
    arms = (("english (truth delta 0)", dict(plain="english", delta0=0)),
            ("uniform plaintext", dict(plain="uniform", delta0=0)),
            ("english, caesar +7", dict(plain="caesar", delta0=7)),
            ("english, caesar +13", dict(plain="caesar", delta0=13)))
    for name, kw in arms:
        tot, ok, rt, rok, _, _ = run(Q2, plants=4, **kw)
        print(f"{name:>22} {tot:5d} {ok / max(1, tot):8.3f} {rok / max(1, rt):9.3f}")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    if mode == "controls":
        return controls()
    q2s = [Q2] if mode == "quick" else [0.186, 0.10, 0.05, 0.02, 0.005]
    print(f"{'q2':>7} {'segs':>6} {'segs ok':>8} {'rune acc':>9} {'mean seg len':>13}")
    for q2 in q2s:
        tot, ok, rt, rok, len_acc, ds = run(q2)
        if tot == 0:
            print(f"{q2:7.3f} {'--':>6}   no segments")
            continue
        print(f"{q2:7.3f} {tot:6d} {ok / tot:8.3f} {rok / max(1, rt):9.3f} {rt / tot:13.1f}")
    if mode != "quick":
        print("\nsegment-length detail at q2 = 0.186 (bucketed, one plant pool):")
        tot, ok, rt, rok, len_acc, ds = run(Q2)
        for L in sorted(len_acc):
            a, b = len_acc[L]
            print(f"  len {L:2d}: {a / b:.3f} of {b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
