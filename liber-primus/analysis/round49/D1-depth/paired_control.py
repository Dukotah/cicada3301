"""R49-D1 paired real-data control: every page pair (A, B) scored against (A, reversed B) - identical lengths and
compositions, LP2's own statistics, no shared-key alignment possible. If depth exists, real > reversed in the tail.
Writes paired_control.json."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import r49lib as L, run_real as RR
T = RR.tables(); S = L.lp2_structure(); ct = S["ct"]; b = S["page_starts"] + [len(ct)]
segs = [ct[b[k]:b[k + 1]] for k in range(len(b) - 1)]
real, rev = {}, {}
for i in range(len(segs)):
    for j in range(i + 1, len(segs)):
        A, B = segs[i], segs[j]
        r1 = RR.score_all(A, B, T); r2 = RR.score_all(A, np.ascontiguousarray(B[::-1]), T)
        for k in r1:
            real.setdefault(k, []).append(r1[k]); rev.setdefault(k, []).append(r2[k])
out = {}
for k in real:
    a, c = np.array(real[k]), np.array(rev[k]); d = a - c
    out[k] = dict(mean_diff=float(d.mean()), sd_diff=float(d.std()), z_mean_diff=float(d.mean() / (d.std() / np.sqrt(len(d)))),
                  real_q=[float(x) for x in np.quantile(a, [.5, .99, 1])], rev_q=[float(x) for x in np.quantile(c, [.5, .99, 1])],
                  real_top10_mean=float(np.sort(a)[-10:].mean()), rev_top10_mean=float(np.sort(c)[-10:].mean()))
    print(k, json.dumps(out[k]), flush=True)
json.dump(out, open(os.path.join(HERE, "paired_control.json"), "w"), indent=1)
