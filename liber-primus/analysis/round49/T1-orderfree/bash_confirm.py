"""R49-T1b stage 2 (PREREG.md bar): the top-200 L=120 seeds of every bash cell are re-decoded at L=480 from LP2
offset 0 with the same relation (sign, keyskip adv); flag at IoC*29 >= 1.30. A matched null re-decodes 200 uniform
random keystreams per cell at L=480 so the stage-2 best has a baseline.

    python bash_confirm.py            -> bash_confirm.json
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import r49lib as L          # noqa: E402
import t1lib as T           # noqa: E402
import importlib.util       # noqa: E402

sp = importlib.util.spec_from_file_location("t1_bash_of", os.path.join(HERE, "bash_of.py"))
B = importlib.util.module_from_spec(sp)
sp.loader.exec_module(B)

L2 = 480
BAR = 1.30


def main():
    C = L.corpora()
    logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
    ct = np.ascontiguousarray(L.lp2_structure()["ct"][:L2])
    rng = np.random.default_rng(49480)
    cells = []
    for f in sorted(glob.glob(os.path.join(HERE, "bash_*_s*_a*.json"))):
        d = json.load(open(f))
        if d["prefixes_done"] != d["prefixes_total"]:
            continue
        il = d["abi"] == "ILP32"
        rows = []
        for i120, seed in d["top"]:
            key = np.empty(4 * L2, np.int64)
            B.bash42_keys(seed, 4 * L2, il, key)
            i480 = T.decode_ioc_adv(ct, key, 0, d["sign"], L2, 8, logf, d["adv"])
            rows.append(dict(seed=int(seed), ioc120=i120, ioc480=float(i480), flag=bool(i480 >= BAR)))
        null = [float(T.decode_ioc_adv(ct, rng.integers(0, 29, 4 * L2), 0, d["sign"], L2, 8, logf, d["adv"]))
                for _ in range(len(rows))]
        best = max(rows, key=lambda r: r["ioc480"])
        cells.append(dict(cell=os.path.basename(f), seeds_decoded=d["seeds_decoded"], stage1_max=d["top"][0][0],
                          stage2_best=best["ioc480"], stage2_best_seed=best["seed"], null_stage2_max=max(null),
                          flags=sum(r["flag"] for r in rows), rows=rows))
        print(cells[-1]["cell"], "stage1", round(d["top"][0][0], 3), "stage2 best", round(best["ioc480"], 3),
              "null", round(max(null), 3), "flags", cells[-1]["flags"], flush=True)
    json.dump(dict(L=L2, bar=BAR, cells=cells, total_flags=sum(c["flags"] for c in cells)),
              open(os.path.join(HERE, "bash_confirm.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
