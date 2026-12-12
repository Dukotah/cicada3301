"""R49-D1 sections under the paired control (DEVIATION 2). Writes sections_paired.json."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import r49lib as L, run_real as RR
T = RR.tables(); S = L.lp2_structure(); ct = S["ct"]
b = S["sect_starts"] + [len(ct)]
segs = [np.ascontiguousarray(ct[b[k]:b[k + 1]]) for k in range(len(b) - 1)]
# page-level gap scale per model, from the paired page control (real - reversed), max over pairs
pc = json.load(open(os.path.join(HERE, "paired_control.json")))
rows = []
for i in range(len(segs)):
    for j in range(i + 1, len(segs)):
        A, B = segs[i], segs[j]
        r = RR.score_all(A, B, T); c1 = RR.score_all(A, np.ascontiguousarray(B[::-1]), T)
        c2 = RR.score_all(np.ascontiguousarray(A[::-1]), B, T)
        gap = {k: r[k] - max(c1[k], c2[k]) for k in r}
        rows.append(dict(i=i, j=j, len=[len(A), len(B)], real=r, rev_B=c1, rev_A=c2, gap=gap,
                         max_gap=max(gap.values()), argmax=max(gap, key=gap.get)))
        print(i, j, round(rows[-1]["max_gap"], 3), rows[-1]["argmax"], flush=True)
json.dump(rows, open(os.path.join(HERE, "sections_paired.json"), "w"), indent=1)
