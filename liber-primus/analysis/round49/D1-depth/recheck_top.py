"""R49-D1 DEVIATION follow-up: the top-20 page pairs by max_z, re-scored against (a) an EXACT-length null of 1,000
uniform doublet-filtered pairs and (b) a real-data control: A against every OTHER page reversed (keeps LP2's own
local statistics, destroys any shared-key alignment). Writes recheck_top.json."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import r49lib as L        # noqa: E402
import run_real as RR     # noqa: E402

TOP = 20
ND = 1000


def main():
    T = RR.tables()
    rng = np.random.default_rng(49003)
    S = L.lp2_structure()
    ct = S["ct"]
    b = S["page_starts"] + [len(ct)]
    segs = [ct[b[k]:b[k + 1]] for k in range(len(b) - 1)]
    rows = json.load(open(os.path.join(HERE, "rows_pages.json")))
    rows.sort(key=lambda r: -r["max_z"])
    out = []
    for r in rows[:TOP]:
        i, j = r["i"], r["j"]
        A, B = segs[i], segs[j]
        k = max(r["scores"], key=lambda k: (r["scores"][k] - r["null_mean"][k]) / r["null_sd"][k])
        reg, mdl = k.split("|")
        S_ = T[reg]
        g = RR.MODELS[mdl]
        lst = -np.log(len(A) * len(B))
        f = lambda X, Y: float(RR.H.local_forward(X, Y, S_, np.log(g), np.log(1 - 2 * g), lst))
        real = f(A, B)
        nul = np.array([f(RR.rand_stream(rng, len(A)), RR.rand_stream(rng, len(B))) for _ in range(ND)])
        ctrl = np.array([f(A, segs[q][::-1]) for q in range(len(segs)) if q not in (i, j)])
        ctrl2 = np.array([f(segs[q], B) for q in range(len(segs)) if q not in (i, j)])
        rec = dict(i=i, j=j, len=[len(A), len(B)], model=k, score=real,
                   exact_null_p=float(((nul >= real).sum() + 1) / (ND + 1)),
                   exact_null_z=float((real - nul.mean()) / nul.std()),
                   rank_vs_A_x_reversed_pages=int((ctrl >= real).sum()), n_ctrl=len(ctrl),
                   rank_vs_other_pages_x_B=int((ctrl2 >= real).sum()))
        out.append(rec)
        print(json.dumps(rec), flush=True)
    json.dump(out, open(os.path.join(HERE, "recheck_top.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
