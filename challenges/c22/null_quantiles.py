"""Descriptive power note for C22 (null-side only; no evaluation of the real placement).
For each type: the null mean of S and the S that a placement would need for Holm-worst-case raw
p <= 0.01/8 = 0.00125 (the bar the family must clear if only one type is truly aligned)."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import c22_t7_location as K  # noqa: E402

m = K.load_map()
out = {}
for t in K.BASE_TYPES:
    s = K.shift_stats(m["boundaries"][t])
    q = float(np.quantile(s, 0.00125))
    out[t] = {"null_mean": round(float(s.mean()), 2), "S_needed_p00125": round(q, 2),
              "ratio_needed_over_mean": round(q / float(s.mean()), 3)}
    print(t, out[t])
json.dump(out, open(os.path.join(HERE, "null_quantiles.json"), "w"), indent=1)
