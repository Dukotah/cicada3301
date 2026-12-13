"""Lane 513: does lane 510's gate actually invert the repair encoder, or does it test the wrong condition?

The claim to test: `decode(gate=True)` fires when the *naive* decode c_i - key[j] equals the previous output.  But the
encoder that produces a repair does not do that.  Writing it out:

    encoder, no repair:   c_i = p_i + k[j]
    encoder, repair:      the pre-repair rune c = p_i + k[j] equals the previous ciphertext,
                          so p_i = prev_c - k[j], and the rune written is c_i = p_i + k[j+1]

so a decoder that knows the key can recognise a repair exactly, without any language model:

    repair is consistent  <=>  c_i == prev_c - k[j] + k[j+1]

and lane 510's gate tests `c_i - k[j] == prev_out`, which is a different condition.  If the algebra is right, lane 510's
decoder fails on a faithful repair fixture even when it is handed the true key - which would make K-INST-131 a negative
about a broken decoder rather than about the mechanism.

This lane settles it by construction: encipher a known cleartext with the repair rule, then decode with (a) lane 510's
gate, (b) no gate at all, and (c) the trigger above.  Recovery of the cleartext is the metric; the bar is 100 per cent.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
from lane_510_gated import decode as decode_lane510  # noqa: E402

N = 29


def encode_repair(pt, key, reps=0.8, seed=0):
    """the mechanism as described: when the rune about to be written repeats the previous ciphertext rune, the key
    advances an extra step (with probability `reps`) and the rune is written under the next key rune instead"""
    rng = np.random.default_rng(seed)
    j, prev_c, out, repairs = 0, None, [], []
    L = len(key)
    for p in pt:
        c = (int(p) + int(key[j % L])) % N
        if prev_c is not None and c == prev_c and rng.random() < reps:
            j += 1
            c = (int(p) + int(key[j % L])) % N
            repairs.append(len(out))
        out.append(c)
        prev_c = c
        j += 1
    return np.asarray(out, dtype=np.int64), repairs


def decode_correct(ct, key):
    """invert the encoder above exactly: a repair is recognisable from the ciphertext and the key alone"""
    L = len(key)
    j, prev_c, out, repairs = 0, None, [], 0
    for c in ct:
        c = int(c)
        if prev_c is not None and c == (prev_c - int(key[j % L]) + int(key[(j + 1) % L])) % N:
            out.append((prev_c - int(key[j % L])) % N)
            j += 2
            repairs += 1
        else:
            out.append((c - int(key[j % L])) % N)
            j += 1
        prev_c = c
    return np.asarray(out, dtype=np.int64), repairs


def recover(got, want):
    """fraction of positions on which the decode equals the cleartext (the true key is given, so this is direct)"""
    return float(np.mean(np.asarray(got) == np.asarray(want)))


def main():
    rows = []
    for L in (6, 8, 13):
        for reps in (0.8, 1.0):
            pt = np.asarray(l477.cleartext(240), dtype=np.int64)
            key = np.random.default_rng(5130 + L).integers(0, N, size=L)
            ct, rep_positions = encode_repair(pt, key, reps=reps, seed=51 + L)
            g510, _ = decode_lane510(ct, key, gate=False)
            g510e, _ = decode_lane510(ct, key, gate=True)
            ok, nrep = decode_correct(ct, key)
            rows.append(dict(length=L, reps=reps, repairs=len(rep_positions),
                             repairs_found=int(nrep),
                             recovery_no_gate=round(recover(g510, pt), 4),
                             recovery_lane510_gate=round(recover(g510e, pt), 4),
                             recovery_correct_trigger=round(recover(ok, pt), 4)))
            print("L=%-2d reps %.1f  repairs %2d  found %2d | recovery: no gate %.3f   lane510 gate %.3f   correct %.3f"
                  % (L, reps, len(rep_positions), nrep, rows[-1]["recovery_no_gate"],
                     rows[-1]["recovery_lane510_gate"], rows[-1]["recovery_correct_trigger"]), flush=True)
    best = max(r["recovery_correct_trigger"] for r in rows)
    print("\nverdict: %s" % ("the correct trigger inverts the mechanism (100 %) - lane 510's gate does not"
                             if best == 1.0 else "even the correct trigger fails; the encoder model is wrong"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
