"""R49-T1d stage 2: re-decode the hashphrase top-60 per cell at L=480 (bar 1.30, PREREG). Writes confirm_hashphrase.json."""
import json, os, sys, importlib.util
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import r49lib as L, t1lib as T
sp = importlib.util.spec_from_file_location("t1_hashphrase", os.path.join(HERE, "hashphrase.py")); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
C = L.corpora(); logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
ct = L.lp2_structure()["ct"]; d = json.load(open(os.path.join(HERE, "sweep_hashphrase.json")))
rows = []
for cell in d["cells"]:
    for (i1, st, s, ph) in cell["top"]:
        key = np.ascontiguousarray(H.reduce(H.expand(ph.encode("utf-8"), cell["hash"], cell["expander"]), cell["reduction"])[:H.NB])
        c = np.ascontiguousarray(ct[st:st + 480])
        i2 = T.decode_ioc(c, key, 0, s, len(c), 8, logf)[0]
        full = len(c) == 480          # start 12880 (page 54) has only 76 runes left: not a 480-rune test
        rows.append(dict(window=len(c), hash=cell["hash"], expander=cell["expander"], reduction=cell["reduction"], phrase=ph, start=st,
                         sign=s, ioc120=i1, ioc480=float(i2), flag=bool(full and i2 >= 1.30)))
best = max((r for r in rows if r["window"] == 480), key=lambda r: r["ioc480"])
short = [r for r in rows if r["window"] < 480]
print("short-window rows (start 12880, 76 runes; not a stage-2 test):", len(short),
      "max", round(max(r["ioc480"] for r in short), 3))
json.dump(dict(bar=1.30, rows=rows), open(os.path.join(HERE, "confirm_hashphrase.json"), "w"), indent=1)
print("rows", len(rows), "best", round(best["ioc480"], 3), best["phrase"], "flags", sum(r["flag"] for r in rows))
