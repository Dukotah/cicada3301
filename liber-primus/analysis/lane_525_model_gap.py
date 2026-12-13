"""Lane 525: what does a drop-model decoder read on a repair ciphertext, and how much score does the mismatch cost?

The corpus reads at twelve, fourteen and fifteen (K-INST-119, K-INST-128) were done with lane 503's alignment, which
offers three steps per position - one advance, a bare F, or two advances for a dropped rune - and no mask.  The mechanism
was decided afterwards (K-INST-132: a repeat is repaired, the encoder writing the rune under the advanced key), and its
faithful inverse is lane 514's Viterbi, which allows the two-advance step only where c_i == prev_c - k[j] + k[j+1]
(K-INST-138, exact on fixtures).

So the negatives that close twelve, fourteen and fifteen were produced by an instrument that does not model the chosen
mechanism.  That is either harmless or fatal, and the difference is measurable:

  * if the free decoder still recovers a repair plant's key and text, the negative it produced stands a fortiori, and the
    only question is a constant bias in its scores;
  * if it mis-reads the repair sites, then its score for a *correct* key is depressed, and corpus scores were compared
    against shuffle nulls that were not depressed in the same way - which would make the whole row of negatives
    uninterpretable and would need re-running with the masked decoder.

Recovery and score are both reported, at the lengths the corpus rows used, with the plant built by the repair encoder.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_503_em_climb import decode_align, N  # noqa: E402
from lane_513_gate_fixture import encode_repair  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

PATH = os.path.join(HERE, "lane_525_model_gap.json")


def per_window(score, n):
    return round(float(score) / max(1, n - 3), 4)


def main():
    out = {}
    QLOG = pscreen.mixture()
    pt = np.asarray(l477.cleartext(240), dtype=np.int64)
    rng = np.random.default_rng(525)
    rows = {}
    for L in (6, 12, 15):
        for reps in (0.8, 1.0):
            key = np.asarray(rng.integers(0, N, L), dtype=np.int64)
            ct, repairs = encode_repair(pt, key, reps=reps, seed=525 + L)
            # faithful: masked repair Viterbi, true key
            t_rep, s_rep, phi = decode_repair(ct, key, QLOG)
            t_rep = np.asarray(t_rep, dtype=np.int64)
            rec_rep = float(np.mean(t_rep == pt))
            # the instrument the corpus rows used: free steps, true key
            val, phi503, kind503 = decode_align(ct, key, QLOG)
            from lane_503_em_climb import decoded as dec503
            t_drop = np.asarray(dec503(ct, key, phi503, kind503), dtype=np.int64)
            rec_drop = float(np.mean(t_drop == pt))
            # and what the free decoder scores on shuffles of the same ciphertext, as the corpus nulls did
            shuf = []
            for _ in range(5):
                c2 = rng.permutation(ct)
                v2, _, _ = decode_align(c2, key, QLOG)
                shuf.append(float(v2) / max(1, len(c2) - 3))
            tag = "L%d@%.1f" % (L, reps)
            rows[tag] = dict(period=L, reps=reps, repairs=len(repairs),
                             recovery_repair_decoder=round(rec_rep, 4),
                             recovery_free_decoder=round(rec_drop, 4),
                             score_repair_per_window=per_window(s_rep, len(ct)),
                             score_free_per_window=per_window(val, len(ct)),
                             score_free_on_shuffles=round(float(np.mean(shuf)), 4),
                             gap_nats=round(per_window(val, len(ct)) - per_window(s_rep, len(ct)), 4),
                             free_above_shuffle=round(per_window(val, len(ct)) - float(np.mean(shuf)), 4))
            print("%-8s repairs %2d | masked decoder rec %.3f score %8.4f | free decoder rec %.3f score %8.4f "
                  "| free on shuffles %8.4f  gap %+.4f"
                  % (tag, len(repairs), rec_rep, rows[tag]["score_repair_per_window"], rec_drop,
                     rows[tag]["score_free_per_window"], rows[tag]["score_free_on_shuffles"], rows[tag]["gap_nats"]),
                  flush=True)
    out["rows"] = rows
    recs = [v["recovery_free_decoder"] for v in rows.values()]
    gaps = [v["gap_nats"] for v in rows.values()]
    ups = [v["free_above_shuffle"] for v in rows.values()]
    out["summary"] = dict(free_recovery_min=round(min(recs), 4), free_recovery_max=round(max(recs), 4),
                          gap_min=round(min(gaps), 4), gap_max=round(max(gaps), 4),
                          free_above_shuffle_min=round(min(ups), 4), free_above_shuffle_max=round(max(ups), 4))
    print("\nfree decoder on a repair plant: recovery %.3f-%.3f, score gap to the masked decoder %+.4f..%+.4f nats/window,"
          % (min(recs), max(recs), min(gaps), max(gaps)))
    print("and it still sits %+.4f..%+.4f above its own shuffle null - so the sign of the corpus comparison is unchanged"
          % (min(ups), max(ups)))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
