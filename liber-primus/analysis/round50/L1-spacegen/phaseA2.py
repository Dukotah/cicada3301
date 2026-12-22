"""Phase A calibration: do prose windows show the order/drift that LP2's lengths lack, with the SAME statistics?
Run each phaseA order statistic on 2,896-word windows of EN_MODERN, EN_KJV, DE (W1 loader), page layout = LP2's
page sizes in words. Writes phaseA2.json.   python -X utf8 phaseA2.py
"""
import json
import os
import sys

import numpy as np

import common as C

sys.path.insert(0, os.path.join(C.LP, "analysis", "round49", "W1-lenorder"))
import run as W1  # noqa: E402

rng = np.random.default_rng(77)
W = C.parse()
L = np.array([w["L"] for w in W])
pages = np.array([w["page"] for w in W])
n = len(L)


def stats(x):
    cls = np.minimum(x, 8)
    tab = np.zeros((pages.max() + 1, 9))
    np.add.at(tab, (pages, cls), 1)
    tab = tab[:, 1:]
    tab = tab[tab.sum(1) > 0]
    e = tab.sum(1, keepdims=True) * tab.sum(0, keepdims=True) / tab.sum()
    chi = float(((tab - e) ** 2 / np.maximum(e, 1e-9)).sum())
    return dict(acf1=float(np.corrcoef(x[:-1], x[1:])[0, 1]), eq_adj=float(np.mean(x[1:] == x[:-1])),
                block50=float(np.var(x[:n // 50 * 50].reshape(-1, 50).mean(1))), page_chi2=chi)


def zs(x, nsh=300):
    o = stats(x)
    nul = [stats(rng.permutation(x)) for _ in range(nsh)]
    return {k: round((o[k] - np.mean([d[k] for d in nul])) / (np.std([d[k] for d in nul]) + 1e-12), 2) for k in o}


out = {"LP2": zs(L)}
CW = W1.corpora_words()
for reg in ("EN_MODERN", "EN_KJV", "DE"):
    a = np.array(CW[reg])
    rows = []
    for st in np.linspace(0, len(a) - n - 1, 6).astype(int):
        rows.append(zs(a[st:st + n]))
    out[reg] = rows
json.dump(out, open(os.path.join(C.HERE, "phaseA2.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v)
