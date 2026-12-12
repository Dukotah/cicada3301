"""repair: turn a key the sweep found into text, searching rotation and interrupters together.

Lane 417's last stage took the winner key and searched the subsets of the page's F runes at rotation zero.  That is wrong
twice over: the screen is phase-free, so the key it reports is only the key *stream* - the phase the page starts on is a
free rotation - and a decode at the wrong rotation is one key step out from the first rune, which no choice of skips can
repair.  On the full-space plant this showed up as an empty skip set and coverage 0.222 (EXP-418-PLANT).

Lane 420 measures what the objective can decide once rotation is in the search: an aligned decode beats a misaligned one by
about 2.4 quadgram units, while candidates inside one alignment's equivalence class sit within 0.01 of each other and all
read as the page's English.  So the repair recovers the *reading*, and the exact interrupter set only up to that class -
which is the best that can be hoped for on a page whose interrupters stand in for plaintext runes, and better than needed on
the real pages, where an interrupter is the plaintext F written bare (K-COR-76) and only the true set decodes cleanly.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402

N = 29
F_RUNE = 0


def quad(pl, QLOG):
    return float(QLOG[pl[:-3] * N ** 3 + pl[1:-2] * N ** 2 + pl[2:-1] * N + pl[3:]].mean())


def q_of(ct, key, rot, skip, QLOG):
    return quad(l388.decode_skip(ct, key, rot, -1, set(skip)), QLOG)


def best_repair(ct, key, QLOG, max_skip=12, beam=64, rotations=None, limit=600_000, tol=1e-9):
    """(quad, rot, skips, text) - the best reading of `ct` under `key`, over every rotation.

    Exhaustive when the page's F runes allow it (2^n times the number of rotations inside `limit`), a beam otherwise: the
    best `beam` partial answers kept at each depth, stopping at the first depth that brings no improvement.
    """
    ct = np.asarray(ct, dtype=np.int64)
    fpos = [i for i, c in enumerate(ct) if c == F_RUNE]
    L = len(key)
    rots = list(range(L)) if rotations is None else list(rotations)
    n = len(fpos)
    best = (-1e18, 0, frozenset())
    if (2 ** n) * max(1, len(rots)) <= limit:
        for rot in rots:
            for m in range(2 ** n):
                sk = frozenset(fpos[i] for i in range(n) if (m >> i) & 1)
                if len(sk) > max_skip:
                    continue
                q = q_of(ct, key, rot, sk, QLOG)
                if q > best[0] + tol:
                    best = (q, rot, sk)
    else:
        for rot in rots:
            cur, prev = [frozenset()], None
            q0 = q_of(ct, key, rot, frozenset(), QLOG)
            if q0 > best[0] + tol:
                best = (q0, rot, frozenset())
            for _depth in range(max_skip):
                cand = set()
                for s in cur:
                    for p in fpos:
                        if p not in s:
                            cand.add(s | {p})
                if not cand:
                    break
                scored = sorted(((q_of(ct, key, rot, s, QLOG), s) for s in cand), key=lambda t: -t[0])
                if scored[0][0] > best[0] + tol:
                    best = (scored[0][0], rot, scored[0][1])
                cur = [s for _, s in scored[:beam]]
                if prev is not None and scored[0][0] <= prev + tol:
                    break
                prev = scored[0][0]
    pl = l388.decode_skip(ct, key, best[1], -1, set(best[2]))
    return {"quad": best[0], "rot": best[1], "skips": sorted(best[2]), "text": l384.translit(pl),
            "runes": pl}


def main():
    import json
    import lane_409_deletions as l409
    import pscreen
    from lane_293_certificate import lexicon
    from lane_301_phrase_certificate import phrase_score

    QLOG = pscreen.mixture()
    lex = lexicon()
    pages = l384.m277.parse_master()
    IDX = l384.IDX
    src = np.array([IDX[c] for c in pages[8] if c in IDX][:240])
    ct = np.asarray(l409.encipher(src, [3, 7, 11, 17, 23, 5], np.random.default_rng(408), repair=0.02,
                                  interrupters=(3, 12, 26, 40)), dtype=np.int64)
    out = {"len": int(len(ct)), "fpos": [i for i, c in enumerate(ct) if c == F_RUNE], "cases": {}}
    for tag, key in (("planted", [3, 7, 11, 17, 23, 5]), ("sweep winner", [11, 17, 23, 5, 3, 7])):
        r = best_repair(ct, key, QLOG, max_skip=8)
        cov = float(phrase_score(r["text"], lex)["covered"])
        agree = float((np.asarray(r["runes"]) == src).mean())
        rec = {"quad": round(r["quad"], 4), "rot": r["rot"], "skips": r["skips"], "coverage": round(cov, 3),
               "agree_rune": round(agree, 3), "text": r["text"][:120]}
        out["cases"][tag] = rec
        print("%-12s rot %d skips %-24s quad %.4f agree %.3f cov %.3f  %s"
              % (tag, r["rot"], str(r["skips"]), r["quad"], agree, cov, r["text"][:70]), flush=True)
    json.dump(out, open(os.path.join(HERE, "repair_plant.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
