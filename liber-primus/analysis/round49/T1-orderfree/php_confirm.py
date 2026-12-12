"""R49-T1e stage 3 (PREREG Addendum A): every PHP screen-passer with IoC >= 1.35 at L=240 is re-decoded at L=480;
flag at IoC*29 >= 1.30. Writes php_confirm_<cell>.json.

    python php_confirm.py php_php_scale_s-1.json
"""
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

sp = importlib.util.spec_from_file_location("t1_php_of", os.path.join(HERE, "php_of.py"))
P = importlib.util.module_from_spec(sp)
sp.loader.exec_module(P)


def main():
    path = os.path.join(HERE, sys.argv[1])
    d = json.load(open(path))
    logf, ct = P.setup(480)
    cands = [c for c in d["candidates"] if c[2] >= 1.35]
    rows = []
    for seed, i120, i240 in cands:
        key = np.empty(4 * 480, np.int64)
        P.php_keys(np.uint32(seed), d["twist"] == "php", d["reduction"] == "scale", key, 4 * 480)
        i480 = T.decode_fast(ct, key, 0, d["sign"], 480, logf, 4, 0, 0.0)
        rows.append(dict(seed=int(seed), ioc120=i120, ioc240=i240, ioc480=float(i480), flag=bool(i480 >= 1.30)))
    all240 = [c[2] for c in d["candidates"]]
    out = dict(source=os.path.basename(path), chunks_done=len(d["chunks_done"]), seeds_decoded=d["seeds_decoded"],
               n_screen_passers=len(d["candidates"]), max_ioc240=max(all240) if all240 else None,
               n_ge_1_35=len(cands), rows=rows, flags=sum(r["flag"] for r in rows))
    name = "php_confirm_" + os.path.basename(path)[4:]
    json.dump(out, open(os.path.join(HERE, name), "w"), indent=1)
    print({k: v for k, v in out.items() if k != "rows"})


if __name__ == "__main__":
    main()
