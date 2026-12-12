"""Adjudicate the three hash-expansion families against their own matched nulls."""
import json
from math import erfc, log, sqrt

import numpy as np

FAM = {"chain": "analysis/lane_226_hash.json",
       "counter": "analysis/lane_226_hash_counter.json",
       "digest29": "analysis/lane_226_hash_digest29.json"}
MN = {"chain": "analysis/_mn_chain.json",
      "counter": "analysis/_matched_probe.json",
      "digest29": "analysis/_mn_digest29.json"}

print("%-9s %6s %8s %8s %8s %8s %8s %8s" % ("mode", "n", "best", "expected", "null mu",
                                            "null sd", "z", "fam p"))
for mode in FAM:
    fam = json.load(open(FAM[mode], encoding="utf-8"))
    mn = json.load(open(MN[mode], encoding="utf-8"))
    n = np.array(mn["null"]["draws"])
    mu, sd = n.mean(), n.std(ddof=1)
    scores = [r["score"] for r in fam["hash"]]
    best = max(scores)
    emax = mu + sd * sqrt(2 * log(len(scores)))
    z = (best - mu) / sd
    p = min(1.0, 0.5 * erfc(z / sqrt(2)) * len(scores))
    print("%-9s %6d %8.3f %8.3f %8.3f %8.3f %+8.2f %8.3f"
          % (mode, len(scores), best, emax, mu, sd, z, p))

print("\nreadable -4.24, project candidate bar about -5.5, noise about -7.3")
