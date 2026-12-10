"""Lane 59 — the usable window: how long a stream each construction can still be read from.

Lane 50 found that readability is not a constant of a construction but a function of the length, and it is
the reason C17's denominator has to be quoted as a triple (construction, length, decoder).  That matters
beyond bookkeeping: a key-space sweep works in windows, and a candidate can only be *confirmed* at a window
its decoder can still read.  If `V-DELETE` reads 0.86 at 240 runes and 0.5 at 960, then a `V-DELETE` sweep is
confined to short windows and its hits cannot be lengthened.

This lane measures the curve for all four admissible constructions on one English stream, with the committed
decoders unchanged, one plant and one random-key null per cell, and reports two things per cell:

    recovery   positional agreement of the decoded plaintext with the plant (the readability denominator)
    margin     the plant's `ord2` score minus the null's, in nats per rune — what a confirmation would use

The second column is the one that matters for a sweep: recovery can fall while the score still separates,
and in that case a hit is confirmable; if the margin goes to zero as well, the length is a hard ceiling.

Lengths are 120 .. 960 because the decoders' cost grows faster than the length (their state spaces are
proportional to it), and because a sweep's window is a choice, not a measurement.

Usage: py -3 lane_window_length.py [construction] [n ...]
"""
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_diffchain as DC            # noqa: E402
import lane_keyskip_markov as KS       # noqa: E402
import lane_twolayer_markov as TL      # noqa: E402
import lane_twolayer_trigram as L54    # noqa: E402
import lane_vdelete_markov as VD       # noqa: E402
import lane_vsilent_markov as VS       # noqa: E402

N = 29
LENGTHS = (120, 240, 480, 960)


def scorer():
    return DC.fit_chain(VD.english_plain(200000, random.Random(7)), 2)


def one(construction, n, sc, rng):
    """Plant, decode, null.  Returns (recovery, plant score, null score) or (None, ...) on failure."""
    if construction == "keyskip":
        tri, bibi = KS._model()
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(4 * n)]
        C, used = KS.encipher_keyskip(P, K, seed=rng.getrandbits(32))
        out, path = KS.decode(C, K, tri, bibi, smax=int(0.06 * n) + 60)
        rec = KS.recovery(out, P) if out else None
        pl = sc([x % N for x in out]) if out else float("nan")
        Cn = [r for pg in _corpus() for r in pg][:n]
        W = [rng.randrange(N) for _ in range(4 * n)]
        nul, _ = KS.decode(Cn, W, tri, bibi, smax=int(0.06 * n) + 60)
        nl = sc([x % N for x in nul]) if nul else float("nan")
        return rec, pl, nl

    if construction == "delete":
        _, logT = VD._train()
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(6 * n)]
        C, Ptrue, _ = VD.enc_delete(P, K, rng)
        st, _s1, _p = VD.decode(C, K, logT)
        rec = VD.recovery(st, Ptrue) if st else None
        pl = sc([x % N for x in st]) if st else float("nan")
        Cn = [r for pg in _corpus() for r in pg][:n]
        W = [rng.randrange(N) for _ in range(6 * n)]
        nul, _s2, _p2 = VD.decode(Cn, W, logT)
        nl = sc([x % N for x in nul]) if nul else float("nan")
        return rec, pl, nl

    if construction == "silent":
        _, logT, qk = VS._models()
        P = VD.english_plain(n, rng)          # a 29-symbol plant is a valid 30-symbol one
        K = [rng.randrange(36) for _ in range(8 * n)]
        import lane_silent_dp as L40
        Cp, jpath, ptrue = L40.encipher(P, K)
        st, _s1, _p = VS.decode(Cp, K, logT, qK=qk)
        rec = VS.recovery(st, ptrue) if st else None
        pl = sc([x % N for x in st]) if st else float("nan")
        Cn = [r for pg in _corpus() for r in pg][:n]
        W = [rng.randrange(36) for _ in range(8 * n)]
        nul, _s2, _p2 = VS.decode(Cn, W, logT, qK=qk)
        nl = sc([x % N for x in nul]) if nul else float("nan")
        return rec, pl, nl

    if construction == "twolayer":
        L2, L3 = L54.models()
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(8 * n)]
        C, used, trues = TL.enc_twolayer(P, K, seed=rng.getrandbits(32))
        out, path, shf = L54.decode(C, K, L2, L3, smax=max(16, int(0.10 * n) + 8))
        rec = L54.recovery(out, P) if out else None
        pl = sc([x % N for x in out]) if out else float("nan")
        Cn = [r for pg in _corpus() for r in pg][:n]
        W = [rng.randrange(N) for _ in range(8 * n)]
        nul = L54.decode(Cn, W, L2, L3, smax=max(16, int(0.10 * n) + 8))[0]
        nl = sc([x % N for x in nul]) if nul else float("nan")
        return rec, pl, nl

    raise SystemExit(f"unknown construction {construction}")


_SEQ = None


def _corpus():
    global _SEQ
    if _SEQ is None:
        import lane_continuous2 as lc
        _SEQ = lc.pages_unsolved()
    return _SEQ


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    lengths = [int(v) for v in sys.argv[2:]] or list(LENGTHS)
    sc = scorer()
    cons = ("keyskip", "delete", "silent", "twolayer") if which == "all" else (which,)
    print(f"{'construction':>12} {'n':>6} {'recovery':>9} {'plant':>8} {'null':>8} {'margin':>7}")
    for construction in cons:
        rng = random.Random(f"lane59|{construction}")
        for n in lengths:
            rec, pl, nl = one(construction, n, sc, rng)
            m = pl - nl if (pl == pl and nl == nl) else float("nan")
            print(f"{construction:>12} {n:6d} "
                  f"{(f'{rec:.3f}' if rec is not None else '  fail'):>9} {pl:8.3f} {nl:8.3f} "
                  f"{m:7.3f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
