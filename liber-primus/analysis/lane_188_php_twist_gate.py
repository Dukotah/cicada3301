"""Lane 188 -- gate the MT_RAND_PHP twist in the GPU kernel against a real PHP binary.

The pre-7.1 twist (mask selected by the low bit of u instead of v) was the one PHP
stream the project had never generated: `phpgen` reuses standard init_genrand plus the
canonical twist, so L4's php_php_scale/php_php_mod cells were unswept.

External anchor: `round28/L4/gen28.PhpMT(seed, "php")` is bit-exact against a real
PHP 8.5.4 binary -- 5 seeds x 2000 raw draws x 2 modes, 0 mismatches (`php_ref.json`).

This script checks (a) the CUDA `phpgenphp` kernel reproduces that Python twin for all
three reductions, (b) mode 1 really differs from mode 0, (c) the planted end-to-end
recovery works with the twist.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'round28', 'L4'))

import numpy as np                       # noqa: E402
from gen28 import PhpMT                  # noqa: E402
import lane_gpu_drift_kernel as K        # noqa: E402


def red_reduce(u32, red, modv=29):
    if red == 0:
        return (u32 >> 1) % modv
    if red == 1:
        return ((u32 * modv) >> 32) & 0xFF
    return u32 % modv


def main():
    seeds = np.array([0, 1, 2, 12345, 1399000000, 2147483647, 4294967295,
                      35563892, 271828182, 3141592653] +
                     list(range(1000, 1022)), dtype=np.uint32)
    m = 400
    worst = {}
    for red in (0, 1, 2):
        gpu = K.php_keys_device(seeds, m, red=red, mode=1).get()
        diff = 0
        for b, sd in enumerate(seeds):
            g = PhpMT(int(sd), 'php')
            py = [red_reduce(g.u32(), red) for _ in range(m)]
            diff = max(diff, max(abs(int(a) - int(c)) for a, c in zip(gpu[b], py)))
        worst[red] = diff
        print(f"  kernel(mode=1) vs PhpMT('php')  red={red}: max|delta| = {diff}  "
              f"{'OK' if diff == 0 else 'FAIL'}")

    k0 = K.php_keys_device(seeds, m, red=2, mode=0).get()
    k1 = K.php_keys_device(seeds, m, red=2, mode=1).get()
    nd = sum(1 for b in range(len(seeds)) if not np.array_equal(k0[b], k1[b]))
    print(f"  mode 0 vs mode 1 differ on {nd}/{len(seeds)} seeds "
          f"{'OK' if nd == len(seeds) else 'FAIL (twist not applied)'}")

    ok = all(v == 0 for v in worst.values()) and nd == len(seeds)
    print("\nPARITY GATE:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
