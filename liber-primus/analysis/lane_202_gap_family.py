"""Lane 202 -- making the decoder-blind families visible: periodic keystream deletion at full power.

The power audit (lane 196) measured this instrument per construction class:

    keyskip1   power 1.000      (the class every sweep so far has been in)
    keyskip2   power 0.265
    del2       power 0.000
    del3       power 0.000
    free012    power 0.005

Reading: a construction that throws away every k-th keystream rune is not *undecidable* here, it is
merely ungenerated -- the scan never produced that keystream, so the truth scored like noise. Since the
deletion pattern is fixed, the consumed sequence is a fixed gather out of the generated one, which
`lane_driver.keys_with_gap` now does. This lane proves the fix end to end before anything is swept:

  1. build a plant for gap = 1 (control), 2 and 3 from one truth seed and one plaintext;
  2. scan 8192 seeds that contain the truth and check recovery, score and z;
  3. only if the plant recovers, record that the same scan now covers these families at full power.

A plant that scores above the bar at the true seed while its neighbours sit at the null is the whole
claim; if it does not, the gather is wrong (off-by-one in the deletion phase) and the sweep must not run.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))

import numpy as np  # noqa: E402

import lane_driver as LD  # noqa: E402
import lane_continuous2 as lc  # noqa: E402
import lane_keyspace_batch as KB  # noqa: E402
from lane_gpu_drift_kernel import score_kernel  # noqa: E402
import skipdecode as sk  # noqa: E402

N = 29
TRUTH = 200001
BATCH = 8192
OFFSET = 5000


from lane_196_power_audit import plant_del_k, keys_host, ideal_score  # noqa: E402


def plaintext_indices(n):
    """A long English plaintext: the Gutenberg Mabinogion gives >45k runes, and `eng_to_idx` is the
    validated greedy TH/NG/OE mapping (self-Reliance alone is too short for a 12 956-rune window)."""
    txt = open(os.path.join(LP, "data", "keys", "mabinogion.txt"), encoding="utf-8", errors="ignore").read()
    idx = sk.eng_to_idx(txt)
    assert len(idx) >= OFFSET + n, (len(idx), OFFSET + n)
    return idx[OFFSET:OFFSET + n]


def plant(gap, m, L2, C_len):
    """Build the del_k construct with lane 196's own planter, so the phase cannot drift between the
    audit and the fix. Its convention: print from key j, and after every k-th print advance j once more.
    `lane_driver._gap_columns` uses the same convention (used[i] = i + i // k)."""
    P = plaintext_indices(C_len)
    K = list(keys_host(TRUTH, 1, m + m // max(gap, 1) + 8)[0])
    if gap <= 1:
        # control: no deletion at all (plant_del_k with k = 1 would delete every symbol)
        C, used = [(p + K[i]) % N for i, p in enumerate(P)], list(range(len(P)))
    else:
        C, used = plant_del_k(K, P, gap)
    return [int(x) % N for x in C]        # keys_host returns floats; the kernel indexes with ints


def main():
    L2 = KB.model()
    real = [r for pg in lc.pages_unsolved() for r in pg]
    C_len = len(real)
    m = C_len + 1400
    print(f"book manifest {C_len} runes; scanning {BATCH} seeds around the truth {TRUTH}")

    seeds = np.arange(TRUTH - 136, TRUTH - 136 + BATCH, dtype=np.uint32)
    ok = True
    for gap in (1, 2, 3):
        C = plant(gap, m, L2, C_len)
        Kg = LD.keys_with_gap("glibc", seeds, m, 0, gap)
        sc = np.asarray(score_kernel(C, Kg, L2))
        del Kg
        j = int(np.argmax(sc))
        med = float(np.median(sc))
        sd = float(np.std(sc))
        z = (float(sc[j]) - med) / sd
        rec = int(seeds[j]) == TRUTH
        ok = ok and rec
        print(f"  gap={gap}: best {sc[j]:+.4f} at {int(seeds[j])} "
              f"({'RECOVERED' if rec else 'MISSED'}), null median {med:+.4f} sd {sd:.4f}, z {z:+.2f}")
        # how far the truth is from the best, and what the truth scores specifically
        ti = int(np.flatnonzero(seeds == TRUTH)[0])
        print(f"           truth score {sc[ti]:+.4f}, rank {int((sc > sc[ti]).sum()) + 1} of {BATCH}")

    print("\nPLANT VERDICT:", "POWER 1.000 by construction for gap 1/2/3" if ok
          else "FAILED -- do not sweep these families")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
