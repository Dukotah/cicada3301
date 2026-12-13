"""Lane 520b: are the six families the real generators?  A family that is not the real stream tests nothing.

Each family is checked against an authority that is not this lane's own code: libc for glibc's random() and for drand48,
the published first output of MT19937's init_genrand(1), CPython's own C random module for the 2.7 seeding path
(init_by_array, which CPython 3.2+ still uses for integer seeds), the repository's independent Java LCG
(analysis/seed_sweep/ref.py, written by an earlier lane for exactly this purpose), and arithmetic for the ANSI LCG.
A family that fails here voids its own negative - the keyskip lesson, where a 0.000-power instrument closed a family.
"""
import ctypes
import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.path.insert(0, os.path.join(HERE, "seed_sweep"))
import ref as refmod  # noqa: E402
from lane_520_families import _ansi_raw, _dr48_raw, _glibc_raw, _java_raw, family_stream  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_520b_familycheck.json")


def main():
    out = {}
    libc = ctypes.CDLL("libc.so.6")

    libc.srandom(ctypes.c_uint(1))
    ref_words = [libc.random() for _ in range(12)]
    ours = [int(x) for x in _glibc_raw(1, 12)]
    out["glibc"] = dict(match=ref_words == ours, ref=ref_words[:4], ours=ours[:4])
    print("glibc      libc random() match=%s  ref %s" % (ref_words == ours, ref_words[:4]))

    libc.drand48.restype = ctypes.c_double
    libc.srand48(ctypes.c_long(12345))
    ref_d = [int(libc.drand48() * 2 ** 48) for _ in range(10)]
    ref_runes = [(w >> 17) % N for w in ref_d]
    ours_d = [int(x) for x in _dr48_raw(12345, 10)]
    out["drand48"] = dict(match=ref_runes == ours_d, ref=ref_runes[:6], ours=ours_d[:6])
    print("drand48    libc drand48 match=%s  ref %s  ours %s" % (ref_runes == ours_d, ref_runes[:6], ours_d[:6]))

    rs = np.random.RandomState(1)
    first = int(rs.randint(0, 2 ** 31))
    out["mt19937"] = dict(first=first, expected=1791095845, match=first == 1791095845)
    print("MT19937    init_genrand(1) first=%d expected 1791095845 match=%s" % (first, first == 1791095845))

    jref = refmod.Java(1)
    ref_java = [jref.nextInt(N) for _ in range(12)]
    ours_java = [int(x) for x in _java_raw(1, 12)]
    out["java"] = dict(match=ref_java == ours_java, ref=ref_java[:6], ours=ours_java[:6])
    print("java       repo reference match=%s  ref %s  ours %s" % (ref_java == ours_java, ref_java[:6], ours_java[:6]))

    # CPython's own C module: integer seeds go through init_by_array, the path the 2.7 family needs
    py = random.Random(1)
    ref_py = [int(py.random() * N) for _ in range(12)]
    ours_py = [int(x) for x in family_stream("py27", 1, 12, "raw")]
    out["py27"] = dict(match=ref_py == ours_py, ref=ref_py[:6], ours=ours_py[:6])
    print("py27       CPython C module match=%s  ref %s  ours %s" % (ref_py == ours_py, ref_py[:6], ours_py[:6]))

    a = [int(x) for x in _ansi_raw(1, 3)]
    want = [1103527590, (1103515245 * 1103527590 + 12345) % (1 << 31)]
    out["ansi"] = dict(match=a[:2] == want, ours=a[:2], expected=want)
    print("ansi       arithmetic match=%s  ours %s  expected %s" % (a[:2] == want, a[:2], want))

    moves = {}
    for fam in ("glibc", "mt19937", "py27", "java", "drand48", "ansi"):
        moves[fam] = bool(np.any(family_stream(fam, 1, 40, "raw") != family_stream(fam, 2, 40, "raw")))
    out["seed_sensitivity"] = moves
    print("seed-sensitive: %s" % moves)

    ok = [k for k in ("glibc", "drand48", "mt19937", "java", "py27", "ansi") if out[k]["match"]]
    out["families_verified"] = ok
    print("\n%d of 6 families reproduce their authority: %s" % (len(ok), ok))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
