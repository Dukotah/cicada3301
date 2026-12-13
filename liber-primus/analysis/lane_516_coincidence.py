"""Lane 516: the coincidence screen - under the true key, a decoded doublet must sit on an observed ciphertext doublet.

The algebra is one line.  Where the key turns once, c_i - c_{i-1} = p_i - p_{i-1}, so a repeated plaintext rune forces a
repeated ciphertext rune: every decoded doublet has to coincide with an observed ciphertext doublet.  Where the key turns
twice (a repair) there is no constraint.  So the statistic is

    fraction of decoded doublets, on unturned-key positions, that land on a ciphertext doublet

which for a true key is 1.0 by construction and for a wrong key is the rate at which a random repeated decode happens to sit
on one of the corpus's rare ciphertext doubles - about 0.7 per cent of positions, so tiny.  It needs no language model, runs
in O(n) a candidate, and is orthogonal to every score in the map.

Calibration first, on repair plants with the key known and with random keys, then the map's stored candidates.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402
from lane_513_gate_fixture import encode_repair  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_516_coincidence.json")
NAME_TO_IDX = {name: i for i, name in enumerate(NAMES)}
IDX = l384.IDX


def coincidence(ct, key, QLOG):
    """decoded doublets on unturned-key positions, and how many of them sit on a ciphertext doublet"""
    text, sc, phi = decode_repair(ct, key, QLOG)
    ct = np.asarray(ct)
    phi = np.asarray(phi)
    hits = total = 0
    for i in range(1, len(ct)):
        if int(phi[i]) - int(phi[i - 1]) != 1:      # a repair: no constraint
            continue
        if text[i] == text[i - 1]:
            total += 1
            hits += int(ct[i] == ct[i - 1])
    return hits, total, (hits / total if total else None)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()

    cal = out.setdefault("plant", {})
    for L in (6, 8):
        if str(L) in cal:
            continue
        pt = np.asarray(l477.cleartext(240), dtype=np.int64)
        key = np.random.default_rng(5130 + L).integers(0, N, size=L)
        ct, _ = encode_repair(pt, key, reps=1.0, seed=51 + L)
        h_true, t_true, f_true = coincidence(ct, key, QLOG)
        rng = np.random.default_rng(516)
        falses = []
        for _ in range(20):
            rk = rng.integers(0, N, size=L)
            h, t, f = coincidence(ct, rk, QLOG)
            if f is not None:
                falses.append(f)
        cal[str(L)] = dict(true_key=dict(hits=int(h_true), total=int(t_true), fraction=f_true),
                           random_keys=dict(n=len(falses), median=round(float(np.median(falses)), 4) if falses else None,
                                            max=round(float(np.max(falses)), 4) if falses else None))
        print("L=%d  true key: %d/%d doublets coincide (%s)   random keys: median %s, max %s"
              % (L, h_true, t_true, f_true, cal[str(L)]["random_keys"]["median"], cal[str(L)]["random_keys"]["max"]),
              flush=True)

    cand = out.setdefault("candidates", {})
    corpus = json.load(open(os.path.join(HERE, "lane_503_corpus.json")))
    pages = l384.m277.parse_master()
    for tag, rec in sorted(corpus["rows"].items()):
        if rec.get("length") != 12 or tag in cand:
            continue
        names, i = [], 0
        s = rec["key"]
        order = sorted(range(N), key=lambda j: -len(NAMES[j]))
        ok = True
        while i < len(s):
            for j in order:
                if s.startswith(NAMES[j], i):
                    names.append(NAMES[j])
                    i += len(NAMES[j])
                    break
            else:
                ok = False
                break
        if not ok or len(names) != 12:
            continue
        key = np.asarray([NAME_TO_IDX[n] for n in names], dtype=np.int64)
        ct = np.asarray([IDX[c] for c in pages[rec["page"] - 1] if c in IDX], dtype=np.int64)
        h, t, f = coincidence(ct, key, QLOG)
        cand[tag] = dict(page=int(rec["page"]), hits=int(h), total=int(t), fraction=f)
    vals = [v["fraction"] for v in cand.values() if v["fraction"] is not None]
    if vals:
        print("candidates: %d keys, coincidence fraction median %.3f, max %.3f, total doublets %d"
              % (len(vals), float(np.median(vals)), float(np.max(vals)), sum(v["total"] for v in cand.values())),
              flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
