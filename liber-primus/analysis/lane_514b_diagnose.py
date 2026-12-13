"""Where does the hidden-transition decoder go wrong: after repairs, at F runes, or at the start?

Recovery is 0.54 to 0.80 instead of 1.0, and the shape of the error says which mechanical fix matters: errors clustered
right after each repair mean the phase walk is losing sync there; errors spread evenly mean the text step is wrong (the
bare-F rule is applied after the alignment instead of inside it); errors only at the start mean the first three phases.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_513_gate_fixture import encode_repair  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

N = 29
F_RUNE = 0


def encode_with_phase(pt, key, reps=1.0, seed=0):
    rng = np.random.default_rng(seed)
    j, prev_c, out, phases, repairs = 0, None, [], [], []
    L = len(key)
    for p in pt:
        c = (int(p) + int(key[j % L])) % N
        phase_used = j % L
        if prev_c is not None and c == prev_c and rng.random() < reps:
            j += 1
            phase_used = j % L
            c = (int(p) + int(key[j % L])) % N
            repairs.append(len(out))
        out.append(c)
        phases.append(phase_used)
        prev_c = c
        j += 1
    return np.asarray(out, dtype=np.int64), np.asarray(phases), repairs


def main():
    QLOG = pscreen.mixture()
    for L in (6, 13):
        pt = np.asarray(l477.cleartext(240), dtype=np.int64)
        key = np.random.default_rng(5130 + L).integers(0, N, size=L)
        ct, phases, repairs = encode_with_phase(pt, key, reps=1.0, seed=51 + L)
        text, sc, phi = decode_repair(ct, key, QLOG)
        phi = np.asarray(phi)
        ok_phase = (phi == phases)
        ok_text = (text == pt)
        # is the fitted phase off by one consistently (a repair missed) or scattered?
        off = (phi - phases) % L
        print("L=%d  repairs at %s" % (L, repairs[:8]))
        print("   phase agreement %.3f   text agreement %.3f   first bad phase at %d"
              % (ok_phase.mean(), ok_text.mean(),
                 int(np.argmax(~ok_phase)) if (~ok_phase).any() else -1))
        print("   phase error values: %s" % sorted(set(int(x) for x in off[~ok_phase]))[:8])
        bad = np.nonzero(~ok_text)[0]
        if len(bad):
            gaps = np.diff(bad)
            print("   text mismatches %d, median gap %.1f, clustered after repairs: %s"
                  % (len(bad), float(np.median(gaps)),
                     bool(any(min(abs(b - r) for r in repairs) <= 3 for b in bad[:20]))))
        print("   ct runes equal to F: %d" % int((ct == F_RUNE).sum()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
