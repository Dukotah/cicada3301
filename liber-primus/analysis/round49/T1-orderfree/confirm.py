"""R49-T1 stage 2 (PREREG.md): re-decode every family's top-40 stage-1 rows at L=480 from the same start, for the
real families AND the null families (same code path), and flag IoC*29 >= 1.30.

    python confirm.py sweep_numeric.json [sweep_words.json ...]   -> confirm.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import r49lib as L          # noqa: E402
import t1lib as T           # noqa: E402
import importlib.util       # noqa: E402


def _load(name):
    """Load a sibling module by path: r49lib puts round44/R1-key-resets (which has its own run_sweep.py) on sys.path."""
    sp = importlib.util.spec_from_file_location("t1_" + name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


RS = _load("run_sweep")

N = 29
L2 = 480
BAR = 1.30


def family_keys(tag):
    if tag == "numeric":
        return T.numeric_streams(RS.OFFMAX + 600)
    if tag == "null":
        rng = np.random.default_rng(49202)
        return {f"rand{i:02d}": rng.integers(0, N, RS.OFFMAX + 600) for i in range(17)}
    if tag == "words":
        return RS.word_families()
    if tag == "texts":
        RT = _load("run_texts")

        class Lazy(dict):
            def __missing__(self, name):
                p = name if name in ("LP1_PLAIN", "LP_ALL_CIPHER") else os.path.join(L.LP, name)
                v = RT.text_key(p)
                self[name] = v
                return v
        return Lazy()
    raise ValueError(tag)


def decode_full(ct, key, j0, s, Lx, logf, W=8):
    """Return the decoded runes (best beam) by re-running the beam and tracing choices greedily."""
    # replay: at each position take the branch the beam would rank best (W=1 greedy after beam pick of j path)
    out = []
    j = j0
    for i in range(Lx):
        c = ct[i]
        cp = ct[i - 1] if i > 0 else -1
        cands = []
        for m in range(3):
            if j + m >= len(key):
                break
            p = (c - s * key[j + m]) % N
            ok = m == 0 or (cp >= 0 and all((cp - s * key[j + t]) % N == p for t in range(m)))
            if ok:
                cands.append((logf[p], m, p))
        if not cands:
            break
        _, m, p = max(cands)
        out.append(p)
        j += m + 1
    return np.array(out, dtype=np.int64)


def main():
    logf, ct, _ = RS.setup()
    sys.path.insert(0, os.path.join(L.LP, "analysis", "round19", "I2"))
    import adjudicate as A
    PAN = A.Panel(os.path.join(L.LP, "data", "panels", "panel-r36.npz"))
    from lp import gematria as gp
    res = {"L": L2, "bar": BAR, "rows": []}
    for path in sys.argv[1:]:
        d = json.load(open(os.path.join(HERE, path)))
        tag = os.path.basename(path)[6:-5]
        base, adv, intr = tag, 1, 0
        if "_a" in tag:
            base, v = tag.split("_a")
            adv, intr = int(v[0]), int(v[2])
        if tag.startswith("bash"):
            continue
        keys = family_keys(base)
        for row in d["rows"]:
            key = np.ascontiguousarray(keys[row["family"]].astype(np.int64))
            for (ioc1, st, s, off) in row["top"]:
                c = np.ascontiguousarray(ct[st:st + L2])
                ioc2 = T.decode_ioc_v(c, key, off, s, len(c), 8, logf, adv, intr)
                rec = dict(tag=tag, family=row["family"], start=st, sign=s, offset=off, ioc120=ioc1,
                           ioc480=float(ioc2), flag=bool(ioc2 >= BAR))
                if ioc2 >= 1.2:
                    dec = decode_full(c, key, off, s, len(c), logf)
                    a = A.adjudicate(dec, pan=PAN)
                    rec["panel_pmax"] = float(a["pmax"])
                    rec["translit"] = gp.indices_to_translit(dec[:160].tolist())
                res["rows"].append(rec)
        best = max((r for r in res["rows"] if r["tag"] == tag), key=lambda r: r["ioc480"])
        print(tag, "rows", sum(r["tag"] == tag for r in res["rows"]), "best L480", round(best["ioc480"], 3),
              best["family"], best["start"], best["sign"], best["offset"], "flags",
              sum(r["flag"] for r in res["rows"] if r["tag"] == tag), flush=True)
    name = "confirm_" + "+".join(os.path.basename(p)[6:-5] for p in sys.argv[1:]) + ".json"
    json.dump(res, open(os.path.join(HERE, name), "w"), indent=1)


if __name__ == "__main__":
    main()
