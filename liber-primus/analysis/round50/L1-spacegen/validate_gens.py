"""Validate every sg.c generator against an independent reference. Writes validate_gens.json.
  py27  -> CPython random.Random(s).random()      (int seeds: init_by_array, identical in 2.7 and 3.x)
  mtg53 -> numpy RandomState(s).random_sample()   (init_genrand + res53)
  mt32  -> numpy MT19937 legacy seeding random_raw
  php5  -> round32/B2-php-mtrand/php_mt.stream31(seed, 'php')  (validated there against PHP)
  glibc -> real glibc srandom()/random()   (refgen.c in WSL)
  d48   -> real glibc srand48()/drand48()  (refgen.c in WSL); also perl -e 'srand(s); rand()' (perl's drand48)
  bash42/bash50 -> round19/G1/gen_bash.raws (validated there against compiled bash sources); bash50 also real bash 5
  msvc  -> textbook formula in Python
    python -X utf8 validate_gens.py
"""
import json
import os
import random
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(AN, "round32", "B2-php-mtrand"))
sys.path.insert(0, os.path.join(AN, "round19", "G1"))
WD = "/mnt/c/Users/dukot/projects/cicada3301/liber-primus/analysis/round50/L1-spacegen"
ENV = dict(os.environ, MSYS_NO_PATHCONV="1")


def wsl(cmd):
    return subprocess.run(["wsl", "-d", "Ubuntu", "--", "bash", "-c", f"cd {WD} && {cmd}"], capture_output=True,
                          text=True, env=ENV).stdout.split()


def sg(gen, seed, n):
    return [int(x) for x in wsl(f"./sg dump {gen} {seed} {n}")]


SEEDS = [0, 1, 3301, 1357924680, 1389571200, 4294967295]
NDR = 1400   # > 624 MT outputs, exercises the block boundary
res = {}
for s in SEEDS:
    r = random.Random(s)
    ref = [int(r.random() * 2 ** 53) for _ in range(NDR)]
    res[f"py27_{s}"] = sg("py27", s, NDR) == ref
    rs = np.random.RandomState(s)
    ref = [int(x * 2 ** 53) for x in rs.random_sample(NDR)]
    res[f"mtg53_{s}"] = sg("mtg53", s, NDR) == ref
    bg = np.random.MT19937(); bg._legacy_seeding(s)
    ref = [int(bg.random_raw()) for _ in range(NDR)]
    res[f"mt32_{s}"] = sg("mt32", s, NDR) == ref
    import php_mt
    res[f"php5_{s}"] = sg("php5", s, NDR) == php_mt.stream31(s, "php", NDR)
    res[f"glibc_{s}"] = sg("glibc", s, 400) == [int(x) for x in wsl(f"./refgen g {s} 400")]
    res[f"d48_{s}"] = sg("d48", s, 400) == [int(x) for x in wsl(f"./refgen d {s} 400")]
    import gen_bash as GB
    res[f"bash42_{s}"] = sg("bash42", s, 400) == GB.raws(s, 400, "bash4.2")
    res[f"bash50_{s}"] = sg("bash50", s, 400) == GB.raws(s, 400, "bash5.0")
    x = s & 0xFFFFFFFF
    ref = []
    for _ in range(400):
        x = (x * 214013 + 2531011) & 0xFFFFFFFF
        ref.append((x >> 16) & 0x7FFF)
    res[f"msvc_{s}"] = sg("msvc", s, 400) == ref
# perl (its own drand48 since 5.20; Linux system drand48 before) -> same 48-bit LCG
pl = wsl("perl -e 'srand(3301); printf(\"%.0f\\n\", rand()*281474976710656) for 1..50'")
res["d48_vs_perl_3301"] = [int(x) for x in pl] == sg("d48", 3301, 50)
bv = wsl("bash realbash.sh")
res["bash_real_version"] = bv[0]
if bv[0].startswith("5.0"):
    res["bash50_vs_real_3301"] = [int(x) for x in bv[1:]] == sg("bash50", 3301, 50)
else:
    res["bash51plus_real_note"] = "local bash is 5.1+ (folded output); bash50/42 validated via gen_bash.py only"
res["ALL_OK"] = all(v for k, v in res.items() if isinstance(v, bool))
json.dump(res, open(os.path.join(HERE, "validate_gens.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
