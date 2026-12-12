"""Lane 470: the lead instrument audited end to end on fixtures built like the corpus.

The six-rune sweep is the map's lead (K-OPEN-20): its screen, its repair stage and its calibration all
rest on plants that were scored with a key search, and K-INST-53 measured what interrupters and
deletions cost in score.  What has never been checked is the whole chain - climb, then repair - on a
fixture built the way the corpus is described: a real cleartext page, a known six-rune key, a few
interrupters and a few dropped runes.  If that chain does not come back with the key, the corpus
negatives are weaker than the map says they are, and that matters more than another family.

So: take the cleartext pages, encipher them with a random six-rune key at five fixture settings, let the
climb choose the highest-scoring key stream, hand it to repair.best_repair, and ask whether the true key
comes back.  Two metrics: the fraction of key runes recovered at the rotation the repair reports (that
is what the sweep's stage four claims to deliver), and the quadgram score of the repaired reading
against the quadgram score the true key would give on the same ciphertext.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import lane_437_climb as l437  # noqa: E402
import pscreen  # noqa: E402
import repair  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_470_fixture_audit.json")
L = 6
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]
FIXTURES = [(0, 0.0), (5, 0.0), (10, 0.0), (5, 0.05), (10, 0.05),
            (0, 0.10), (0, 0.15), (0, 0.20), (0, 0.30)]


def cleartext(n=240):
    pages = l384.m277.parse_master()
    out = []
    for pi in CLEARTEXT_PAGES:
        out.extend([IDX[c] for c in pages[pi - 1] if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def hit(key, true, rot=None):
    """Fraction of key runes recovered.  `rot` given: only that shift, either sign, best of the two."""
    key = np.asarray(key, dtype=np.int64)
    true = np.asarray(true, dtype=np.int64)
    if rot is None:
        return float(max(np.mean(np.roll(key, s) == true) for s in range(len(true))))
    return float(max(np.mean(np.roll(key, s) == true) for s in (int(rot), -int(rot))))


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    fx = out.setdefault("fixtures", {})
    QLOG = pscreen.mixture()
    pt = cleartext(240)

    for k, d in FIXTURES:
        tag = "%d_%.2f" % (k, d)
        if tag in fx:
            continue
        rng = np.random.default_rng(4700 + 7 * k + int(100 * d))
        key = rng.integers(0, N, size=L)
        spots = set(int(x) for x in rng.choice(len(pt), size=k, replace=False)) if k else set()
        ct = l409.encipher(pt, key, np.random.default_rng(4800 + k), interrupters=spots, drop_rate=d)
        arr = np.asarray(ct, dtype=np.int64)
        val, guess = l437.climb(arr, L, QLOG, restarts=1024, sweeps=6, seed=3)
        guess = np.asarray(guess, dtype=np.int64)
        raw_hit = hit(guess, key)
        true_quad = repair.q_of(arr, [int(x) for x in key], 0, frozenset(), QLOG)
        rep = repair.best_repair(arr, [int(x) for x in guess], QLOG)
        rep_hit = hit(guess, key, rep["rot"])
        fx[tag] = dict(interrupters=k, drop_rate=d, len=int(len(arr)),
                       climb_score=round(float(val), 3), climb_hit=round(raw_hit, 3),
                       repair_hit=round(rep_hit, 3), repair_rot=int(rep["rot"]),
                       repair_skips=len(rep["skips"]), repair_quad=round(float(rep["quad"]), 4),
                       true_quad=round(float(true_quad), 4),
                       true_skips=len(spots),
                       repaired=rep["text"])
        print("fixture %-8s len=%3d climb z=%.2f hit %.2f -> repair hit %.2f (rot %d, skips %d/%d) "
              "quad %.3f vs true-key %.3f"
              % (tag, len(arr), val, raw_hit, rep_hit, int(rep["rot"]),
                 len(rep["skips"]), len(spots), float(rep["quad"]), float(true_quad)), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
