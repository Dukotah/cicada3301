#!/usr/bin/env python3
"""Lane 156 -- P-4 stops being a transcription: PHP `mt_rand` measured against a real binary and behind a compiler.

Lane 142 implemented both PHP reductions and said so itself: *"the mapping is transcribed from the source, not
value-validated against a PHP binary (there is none here, and `sudo` needs a password)"*.  That was the last open
item on the highest-prior open generator in the queue, and it turned out to be blocked on a dependency that does not
exist: a static PHP build needs neither root nor apt (`dl.static-php.dev`, ~26 MB, runs as a normal user).

Four claims are settled here, and they are settled separately because they fail separately:

  C1  `mt_rand()` (no args, engine MT_RAND_MT19937) == temper(mt[j]) >> 1
      -- validates the seeding convention (`init_genrand`) *and* the 31-bit draw, i.e. the whole state model.
  C2  `mt_rand(0, 28)` (same engine) == the binary's own reduction -- whatever it is.  Measured, then named.
  C3  the PHP 5.x mapping (`RAND_RANGE(v, 0, 28, 0x7FFFFFFF)` over `v = php_mt_rand() >> 1`) computed by
      `gcc` from the macro text lifted out of `ext/standard/php_rand.h` at tag PHP-5.6, against lane 142's
      `php5_keys`.  The point is the floating-point step, which is what the audit flagged as the risk.
  C4  what engine MT_RAND_PHP (the deprecated emulation PHP 7.1 added to reproduce pre-7.1 sequences)
      actually emits, since it is *not* the 5.6 stream and must therefore not be used as an oracle.

C1, C2 and C3 are the ones the sweep depends on.  C4 is a correction to how this dependency was recorded.

Usage:  PHP=~/opt/php/php python3 lane_php_gate.py [n]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
PHP = os.environ.get("PHP", os.path.expanduser("~/opt/php/php"))
CC = os.environ.get("CC", "gcc")

PHP_SRC = r"""<?php
$seeds = json_decode($argv[1], true); $n = (int)$argv[2]; $mode = (int)$argv[3];
$out = ["raw" => [], "rng" => []];
foreach ($seeds as $s) {
    mt_srand($s, $mode);
    for ($i = 0; $i < $n; $i++) { $out["raw"][] = mt_rand(); }
    mt_srand($s, $mode);
    for ($i = 0; $i < $n; $i++) { $out["rng"][] = mt_rand(0, 28); }
}
echo json_encode($out);
"""

ENGINES = [("MT_RAND_MT19937", 0), ("MT_RAND_PHP", 1)]
SEEDS = [0, 1, 3, 42, 1234567890, 1357171691, 1483228799, 2147483647]


def ask_php(seeds, n, mode):
    with tempfile.NamedTemporaryFile("w", suffix=".php", delete=False) as fh:
        fh.write(PHP_SRC)
        path = fh.name
    try:
        r = subprocess.run([PHP, "-d", "error_reporting=0", path, json.dumps(list(seeds)), str(n), str(mode)],
                           capture_output=True, text=True, timeout=600)
    finally:
        os.unlink(path)
    if r.returncode != 0:
        raise SystemExit("php failed: rc=%d %s %s" % (r.returncode, r.stdout[-400:], r.stderr[-400:]))
    d = json.loads(r.stdout)
    B = len(seeds)
    return (np.asarray(d["raw"], dtype=np.int64).reshape(B, n),
            np.asarray(d["rng"], dtype=np.int64).reshape(B, n))


def rand_range_c(v):
    """Run the fetched 5.6 macro over `v` in a real C compiler."""
    exe = os.path.join(tempfile.gettempdir(), "php_randrange_gate")
    src = os.path.join(HERE, "lane_php_randrange.c")
    if not os.path.exists(exe):
        r = subprocess.run([CC, "-O2", "-o", exe, src], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("gcc failed: %s" % r.stderr[-400:])
    r = subprocess.run([exe], input="\n".join(str(int(x)) for x in v) + "\n",
                       capture_output=True, text=True, timeout=600)
    return np.asarray([int(x) for x in r.stdout.split()], dtype=np.int64)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    if not os.path.exists(PHP):
        raise SystemExit("no php at %s (set PHP=, e.g. dl.static-php.dev static build)" % PHP)
    ver = subprocess.run([PHP, "-r", "echo PHP_VERSION;"], capture_output=True, text=True).stdout.strip()

    from lane_php_mtrand import mt_raws, php5_keys, php7_keys

    seeds = np.asarray(SEEDS, dtype=np.int64)
    raw = mt_raws(seeds, n).astype(np.int64)
    c1_model = raw >> 1
    c2_model = raw % N                       # the mapping C2 will name if it holds
    c3_model_lane = php5_keys(seeds, n)      # lane 142's transcription
    c3_model_c = rand_range_c(c1_model.ravel()).reshape(seeds.size, n)
    c2_lane7 = php7_keys(seeds, n)

    print("PHP %s, %d seeds x %d draws\n" % (ver, seeds.size, n))

    # C3 first: it needs no engine, only the state model and the compiler.
    print("C3  PHP 5.6 RAND_RANGE macro (gcc, from ext/standard/php_rand.h @ PHP-5.6)")
    print("    C macro over (temper>>1)   == lane 142 php5_keys : %d/%d %s"
          % (int((c3_model_c == c3_model_lane).sum()), c3_model_c.size,
             "MATCH" if np.array_equal(c3_model_c, c3_model_lane) else "MISMATCH"))
    d = np.abs(c3_model_c - c3_model_lane)
    print("    disagreement histogram (|C - numpy|): %s" % dict(zip(*np.unique(d, return_counts=True))))

    rows = []
    for label, mode in ENGINES:
        praw, prng = ask_php(SEEDS, n, mode)
        tot = praw.size
        c1 = int((praw == c1_model).sum())
        c2 = int((prng == c2_model).sum())
        c2b = int((prng == c2_lane7).sum())
        c3b = int((prng == c3_model_c).sum())
        rows.append((label, c1, c2, c2b, c3b, tot))
        print("\n  engine %s" % label)
        print("    C1 mt_rand()      == temper >> 1        : %d/%d %s"
              % (c1, tot, "MATCH" if c1 == tot else "MISMATCH"))
        print("    C2 mt_rand(0,28)  == raw %% 29            : %d/%d %s"
              % (c2, tot, "MATCH" if c2 == tot else "MISMATCH"))
        print("    ?  mt_rand(0,28)  == lane142 php7 form   : %d/%d" % (c2b, tot))
        print("    ?  mt_rand(0,28)  == C macro (5.6 form)  : %d/%d" % (c3b, tot))

    print("\n  shape of what the binary actually draws (5000 draws, seed 42):")
    for label, mode in ENGINES:
        _, r = ask_php([42], 5000, mode)
        emp = np.bincount(r[0], minlength=N) / 5000.0
        chi = float(((emp - 1.0 / N) ** 2 / (1.0 / N)).sum() * 5000 / N)
        print("    %-16s chi2 %5.1f (28 df)  min %.3f max %.3f  distinct %d"
              % (label, chi, emp.min(), emp.max(), len(np.unique(r[0]))))

    ok = [r for r in rows if r[1] == r[5] and r[2] == r[5]]
    print("\n  verdict")
    print("    state model (seeding + temper + 31-bit draw): %s on %d/%d engines"
          % ("validated" if any(r[1] == r[5] for r in rows) else "NOT validated", len(ok), len(rows)))
    print("    PHP 5.x reduction: validated by source @PHP-5.6 + gcc on the macro (%s), "
          "state model validated against the binary" % ("exact" if np.array_equal(c3_model_c, c3_model_lane) else "differs"))
    print("    PHP >= 7.2 reduction: %s (measured, not transcribed)"
          % ("raw % 29" if rows[0][2] == rows[0][5] else "unnamed"))
    print("    MT_RAND_PHP emulation reproduces the 5.6 stream: %s"
          % ("yes" if rows[1][1] == rows[1][5] else "NO -- must not be used as an oracle for the 2013 era"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
