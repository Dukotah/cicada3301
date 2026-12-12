"""R49-T1c stage 2 (PREREG.md bar): each running-key text's top-40 L=120 rows (start, sign, offset) are re-decoded at
L=480 from the same start and key offset; flag at IoC*29 >= 1.30. Baseline: the uniform-random-key stage-2 best of
the T1a null (confirm_null.json, 1.144).

    python texts_confirm.py           -> texts_confirm.json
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

sp = importlib.util.spec_from_file_location("t1_run_texts", os.path.join(HERE, "run_texts.py"))
R = importlib.util.module_from_spec(sp)
sp.loader.exec_module(R)

L2 = 480
BAR = 1.30


def self_masked_top(key, ct, starts, logf, band=16, topk=40):
    """LP_ALL_CIPHER = LP1 cipher (180 runes) + LP2 cipher: at offset = start + 180 the key IS the ciphertext and the
    decode collapses to one rune (IoC 29, a free positive control). Stage 1 is re-run with that band removed so the
    family's other alignments (LP2 against itself shifted, LP1 cipher as key) are actually adjudicated."""
    shift = sum(len(p) for p in L.pages()[55:])
    best = []
    for st in starts:
        offs = np.array([o for o in range(len(key) - 4 * 120) if abs(o - st - shift) > band], np.int64)
        c = np.ascontiguousarray(ct[st:st + 120])
        v = np.zeros(len(offs))
        for s in (-1, 1):
            T.sweep(c, key, offs, s, 120, 8, logf, v)
            idx = np.argpartition(-v, topk)[:topk]
            best.extend((float(v[t]), int(st), int(s), int(offs[t])) for t in idx)
    best.sort(reverse=True)
    return best[:topk]


def main():
    C = L.corpora()
    logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
    ct = L.lp2_structure()["ct"]
    d = json.load(open(os.path.join(HERE, "sweep_texts.json")))
    fams = []
    self_control = None
    for row in d["rows"]:
        name = row["family"]
        path = name if name in ("LP1_PLAIN", "LP_ALL_CIPHER") else os.path.join(L.LP, name)
        key = R.text_key(path)
        top = row["top"]
        if name == "LP_ALL_CIPHER":
            top = self_masked_top(key, ct, d["starts"], logf)
        key = np.ascontiguousarray(np.concatenate([key, key[:4 * L2]]))   # wrap so late offsets have 4*L2 keys
        rows = []
        for i120, st, s, off in top:
            c = np.ascontiguousarray(ct[st:st + L2])
            i480 = T.decode_ioc(c, key, off, s, len(c), 8, logf)[0]
            rows.append(dict(start=st, sign=s, offset=off, ioc120=i120, ioc480=float(i480), flag=bool(i480 >= BAR)))
        best = max(rows, key=lambda r: r["ioc480"])
        if name == "LP_ALL_CIPHER":
            self_control = dict(unmasked_stage1_max=row["top"][0][0], at=row["top"][0][1:],
                                note="key = the ciphertext itself (offset = start + 180): recognizer finds it")
        fams.append(dict(family=name, n_decodes=row["n_decodes"], stage1_max=top[0][0],
                         stage2_best=best["ioc480"], flags=sum(r["flag"] for r in rows), rows=rows))
    out = dict(L=L2, bar=BAR, texts=len(fams), decodes=sum(f["n_decodes"] for f in fams),
               stage1_max=max(f["stage1_max"] for f in fams), stage2_best=max(f["stage2_best"] for f in fams),
               total_flags=sum(f["flags"] for f in fams), self_match_control=self_control, families=fams)
    json.dump(out, open(os.path.join(HERE, "texts_confirm.json"), "w"), indent=1)
    print({k: v for k, v in out.items() if k != "families"})


if __name__ == "__main__":
    main()
