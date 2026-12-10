"""Lane 50 — the C17 denominator on one instrument: four constructions, one statistic, one protocol.

Lanes 42, 43, 45, 47 and 48 each measured one construction, but not on one ruler: the corpus nulls were
scored with an order-2 difference chain fitted on 200 000 runes in one lane and on 80 000 in another, the
V-SILENT null used the 30-symbol clamp, and V-TWOLAYER has no corpus test at all.  C17 asks for *one*
number per construction — how much of a plant the committed decoders read — and C16 asks whether a
negative survives more than one transition model.  Neither question can be answered by numbers that were
taken with different rulers at different lengths.

This lane re-measures all four on a single instrument:

    statistic   ord2 = order-2 Markov chain on the difference stream, fitted once on 200 000 runes of
                English with seed 7 (lane_diffchain.fit_chain), scored per rune.
    protocol    for each construction: (1) a plant of ``n`` runes with a random key, decoded by that
                construction's committed decoder, positionally scored against the plaintext (that is the
                readability denominator); (2) a null of ``nnull`` random keys through the same decoder on
                LP2's own stream, same length; (3) LP2's stream under the same decoder, also at risk from
                the ten key ladders used in the earlier lanes.

The three conditions the brief now carries are all visible in one row: the key space (column ``keys``),
the transition model (the row), and the adjudicator (the statistic).  Nothing here is a decode attempt
in the sense of "a hit"; the deliverable is the table.

Lengths differ per construction because the state spaces differ (V-TWOLAYER's block is 29x29 per drift);
the length is reported in every row and the null is matched to it, so the z column is comparable while
the power column is not, and says so.

Usage: py -3 lane_c17_denominator.py keyskip|delete|silent|twolayer [n] [nnull]
"""
import json
import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_diffchain as DC            # noqa: E402
import lane_keyskip_markov as KS       # noqa: E402
import lane_vdelete_markov as VD       # noqa: E402
import lane_vsilent_markov as VS       # noqa: E402
import lane_silent_dp as L40           # noqa: E402
import lane_twolayer_markov as TL      # noqa: E402

N = 29
M = 36
TRAIN_N = 200000
TRAIN_SEED = 7


def corpus_seq():
    return [r for pg in lc.pages_unsolved() for r in pg]


def scorer():
    """The one statistic.  Fitted once per process, reused by every construction."""
    return DC.fit_chain(VD.english_plain(TRAIN_N, random.Random(TRAIN_SEED)), 2)


def anon(rec):
    if rec is None:
        return None
    return round(rec, 3)


def report(name, keys, n, plant_rec, plant_sc, nulls, extra=None):
    mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
    if len(nulls) < 2 or sd == 0:
        print(json.dumps(dict(construction=name, error="sd undefined, need at least two nulls")))
        return None
    zp = (plant_sc - mu) / sd
    row = dict(construction=name, keys=keys, n=n, plant_rec=anon(plant_rec),
               plant_sc=round(plant_sc, 3), null_mu=round(mu, 3), null_sd=round(sd, 3),
               null_n=len(nulls), power_sep=round(zp, 1))
    if extra:
        row.update(extra)
    print(json.dumps(row))
    return row


# ------------------------------------------------------------------ constructions
def run_keyskip(n, nnull):
    tri, bibi = KS._model()
    smax = int(0.06 * n) + 60
    rng = random.Random("lane50|keyskip")
    seq = corpus_seq()[:n]

    P = VD.english_plain(n, rng)
    Kp = [rng.randrange(N) for _ in range(4 * n)]
    Cp, used = KS.encipher_keyskip(P, Kp, seed=rng.getrandbits(32))
    outp, pathp = KS.decode(Cp, Kp, tri, bibi, smax=smax)
    prec = KS.recovery(outp, P) if outp else None
    # the plant is scored with the same ord2, so it must be built there too
    return dict(P=P, Kp=Kp, Cp=Cp, used=used, outp=outp, prec=prec, smax=smax, seq=seq,
                dec=lambda C, K: KS.decode(C, K, tri, bibi, smax=smax)[0],
                keys="Lanaki ladders mod 29, drift 0..%d" % smax)


def run_delete(n, nnull):
    train, logT = VD._train()
    rng = random.Random("lane50|delete")
    seq = corpus_seq()[:n]

    P = VD.english_plain(n, rng)
    Kp = [rng.randrange(N) for _ in range(6 * n)]
    Cp, Ptrue, _keep = VD.enc_delete(P, Kp, rng)
    st, _s1, _p = VD.decode(Cp, Kp, logT)
    prec = VD.recovery(st, Ptrue) if st else None
    return dict(P=P, Kp=Kp, Cp=Cp, used=None, outp=st, prec=prec, smax=VD.MAXDRIFT, seq=seq,
                dec=lambda C, K: VD.decode(C, K, logT)[0],
                keys="ten ladders mod 29, delta=0.187")


def run_silent(n, nnull):
    train, logT, qk = VS._models()
    rng = random.Random("lane50|silent")
    seq = corpus_seq()[:n]

    P = L40.plaintext(n, rng)
    Kp = [rng.randrange(M) for _ in range(8 * n)]
    Cp, jpath, ptrue = L40.encipher(P, Kp)
    st, _s1, _p = VS.decode(Cp, Kp, logT, qK=qk)
    prec = VS.recovery(st, ptrue) if st else None
    return dict(P=P, Kp=Kp, Cp=Cp, used=jpath, outp=st, prec=prec, smax=None, seq=seq,
                dec=lambda C, K: VS.decode(C, K, logT, qK=qk)[0],
                keys="ten SW ladders mod 36, 7 silent symbols")


def run_twolayer(n, nnull):
    rng = random.Random("lane50|twolayer")
    logP = TL.bigram(VD.english_plain(400000, random.Random(7)))
    seq = corpus_seq()[:n]
    smax = 64

    P = VD.english_plain(n, rng)
    Kp = [rng.randrange(N) for _ in range(8 * n)]
    Cp, used, trues = TL.enc_twolayer(P, Kp, seed=rng.getrandbits(32))
    out, path, shf = TL.decode(Cp, Kp, logP, smax=smax)
    prec = TL.recovery(out, P) if out else None
    return dict(P=P, Kp=Kp, Cp=Cp, used=used, outp=out, prec=prec, smax=smax, seq=seq,
                dec=lambda C, K: TL.decode(C, K, logP, smax=smax)[0],
                keys="no key given; shift trajectory is the unknown")


RUNNERS = dict(keyskip=run_keyskip, delete=run_delete, silent=run_silent, twolayer=run_twolayer)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "keyskip"
    if mode not in RUNNERS:
        print(f"modes: {', '.join(RUNNERS)}")
        return 2
    n = int(sys.argv[2]) if len(sys.argv) > 2 else (800 if mode == "twolayer" else 1200)
    nnull = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    sc = scorer()

    def score(st):
        return sc([int(x) % N for x in st])

    env = RUNNERS[mode](n, nnull)
    rng = random.Random("lane50|null|" + mode)
    kal = M if mode == "silent" else N

    plant_sc = score(env["outp"]) if env["outp"] else float("nan")

    nulls = []
    for t in range(nnull):
        W = [rng.randrange(kal) for _ in range(8 * n)]
        st = env["dec"](env["seq"], W)
        if st is not None:
            nulls.append(score(st))
    if not nulls:
        print(json.dumps(dict(construction=mode, error="no feasible null alignment")))
        return 1
    mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
    if len(nulls) < 2 or sd == 0:
        print(json.dumps(dict(construction=mode, error="sd undefined, need at least two nulls")))
        return 1

    st0 = env["dec"](env["seq"], [0] * (8 * n))
    z0 = round((score(st0) - mu) / sd, 2) if st0 is not None else None
    report(mode, env["keys"], n, env["prec"], plant_sc, nulls,
           extra=dict(statistic="ord2 difference chain, 200k English seed 7",
                      zero_key_z=z0,
                      plant_rec=anon(env["prec"])))

    # The ten key ladders the earlier lanes used, at this length, as a second corpus probe.
    if mode in ("keyskip", "delete", "silent"):
        from lane_twolayer_sweep import ladders
        best = (-1e9, None, None)
        for name, K in ladders(8 * n):
            st = env["dec"](env["seq"], [k % kal for k in K])
            if st is None:
                continue
            z = (score(st) - mu) / sd
            if z > best[0]:
                best = (z, name, round(score(st), 3))
        print(json.dumps(dict(construction=mode, ladder_best_z=round(best[0], 2),
                              ladder_best=best[1], ladder_best_score=best[2])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
