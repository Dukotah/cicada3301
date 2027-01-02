#!/usr/bin/env python3
"""Rank C24 Tier 2 GPU exact_hits by English unigram score and verify against COMMITMENTS.json block hashes."""
import argparse
import json
import sys
import time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "challenges" / "c24"))
sys.path.insert(0, str(REPO / "challenges"))
import tierlib as T  # noqa: E402
import generators as G  # noqa: E402
import _heavy as H  # noqa: E402

MASK48 = (1 << 48) - 1
A_INV = pow(G.J_MULT, -1, 1 << 48)


def next_k(st):
    st = (st * G.J_MULT + G.J_ADD) & MASK48
    h = st >> 17
    while (h - (h % 29) + 28) & 0xFFFFFFFF > 0x7FFFFFFF:
        st = (st * G.J_MULT + G.J_ADD) & MASK48
        h = st >> 17
    return st, h % 29


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hits", required=True)
    ap.add_argument("--out", default="c24_tier2_state.json")
    ap.add_argument("--top-check", type=int, default=0, help="0 = check all ranked hits")
    a = ap.parse_args()

    t0 = time.time()
    eng = H.english_stream()
    cnt = np.bincount(eng, minlength=29) + 1.0
    lp1 = np.log(cnt / cnt.sum())

    com = json.loads((REPO / "challenges" / "c24" / "COMMITMENTS.json").read_text(encoding="utf-8"))["tiers"]["2"]
    C = T.runes_of((REPO / "challenges" / "c24" / "tier2.txt").read_text(encoding="utf-8"))
    hashes = com["block_hashes"]
    hits = json.loads(Path(a.hits).read_text(encoding="utf-8"))["exact_hits"]

    scored = []
    for pos, cidx, X in hits:
        st = X
        for _ in range(11):
            st, _ = next_k(st)
        pts = []
        for t in range(pos + 12, min(len(C), pos + 44)):
            st, k = next_k(st)
            pts.append((C[t] - k) % 29)
        best_sc = float(lp1[pts].mean()) if pts else -5.0
        if pts:
            st2 = X
            for _ in range(12):
                st2, _ = next_k(st2)
            p2 = []
            for t in range(pos + 12, min(len(C), pos + 44)):
                st2, k = next_k(st2)
                p2.append((C[t] - k) % 29)
            best_sc = max(best_sc, float(lp1[p2].mean()))
        if pos >= 20:
            cur = G.java_step_back(X, 17)
            pb = []
            for t in range(pos - 16, pos):
                cur, k = next_k(cur)
                pb.append((C[t] - k) % 29)
            best_sc = max(best_sc, float(lp1[pb].mean()))
        scored.append((best_sc, pos, cidx, X))

    scored.sort(reverse=True)
    limit = a.top_check if a.top_check > 0 else len(scored)
    for rank, (sc, pos, cidx, X) in enumerate(scored[:limit], 1):
        cur = G.java_step_back(X, pos + 1)
        for s in range(pos // 2 + 100):
            st_obj = {"generator": "java.util.Random", "state48": cur, "discard": 0}
            K = T.keystream(st_obj, 200)
            _, nb, _ = T.exact_decipher(C[:100], K, hashes[:1])
            if nb == 1:
                Kf = T.keystream(st_obj, T.key_budget(len(C)))
                _, nbf, _ = T.exact_decipher(C, Kf, hashes)
                if nbf == len(hashes):
                    Path(a.out).write_text(json.dumps(st_obj, indent=2) + "\n", encoding="utf-8")
                    print(f"MATCH at rank={rank}/{len(scored)} score={sc:.3f} pos={pos} cidx={cidx} s={s} state48={cur} ({time.time()-t0:.2f}s)")
                    return
            cur = ((cur - G.J_ADD) * A_INV) & MASK48
    print(f"No match in {limit} hits ({time.time()-t0:.2f}s)")
    sys.exit(1)


if __name__ == "__main__":
    main()
